"""Lossless packing for clocks with fixed, opaque animation windows."""
from copy import deepcopy
import json
from PIL import Image, ImageChops


def area(rect):
    x, y, right, bottom = rect
    return (right-x)*(bottom-y)


def split_motion(frames, limit):
    """Keep only moving pixels. Penalize narrow columns that create extra row writes."""
    first = frames[0]
    mask = Image.new('L', first.size)
    for frame in frames[1:]:
        for channel in ImageChops.difference(first, frame).split():
            mask = ImageChops.lighter(mask, channel)
    full = (0, 0, *first.size)
    boxes = [mask.getbbox() or full]

    def cost(box):
        return area(box) + 32*(box[3]-box[1])

    while len(boxes) < limit:
        best = None
        gain = 450
        for box in boxes:
            x, y, r, b = box
            for axis in (0, 1):
                # Search one axis at a time using row/column bounding boxes.
                spans = []
                for i in range(box[axis], box[axis+2]):
                    strip = (i, y, i+1, b) if axis == 0 else (x, i, r, i+1)
                    bounds = mask.crop(strip).getbbox()
                    if bounds:
                        spans.append(tuple(v+strip[k%2] for k, v in enumerate(bounds)))
                if len(spans) < 2:
                    continue

                def unions(items):
                    left, top, right, bottom = first.width, first.height, 0, 0
                    for a, c, e, f in items:
                        left, top = min(left,a), min(top,c)
                        right, bottom = max(right,e), max(bottom,f)
                        yield left, top, right, bottom

                prefix = list(unions(spans))
                suffix = list(unions(reversed(spans)))[::-1]
                for a, c in zip(prefix, suffix[1:]):
                    if a[3]-a[1]+c[3]-c[1] > box[3]-box[1]:
                        continue
                    saved = cost(box)-cost(a)-cost(c)
                    if saved > gain:
                        gain, best = saved, (box, a, c)
        if not best:
            break
        boxes.remove(best[0])
        boxes.extend(best[1:])
    if sum(area(b) for b in boxes) > area(full)*0.90:
        return [full]
    return boxes


def cut(rect, hole):
    """Return non-overlapping rectangles covering rect minus hole."""
    x,y,r,b = rect
    a,c,e,f = hole
    a,c,e,f = max(a,x),max(c,y),min(e,r),min(f,b)
    if a >= e or c >= f:
        return [rect]
    return [box for box in [(x,y,r,c),(x,f,r,b),(x,c,a,f),(e,c,r,f)] if area(box)]


def optimize(source, target, manifest, split=True):
    """Write a derived source tree. Return None for layouts outside this model."""
    m = deepcopy(manifest)
    layers = m['layers']
    images = [l for l in layers if l['type']=='image']
    motion = [l for l in layers if l['type']=='animation']
    if (m['spec'] != 1 or len(images) != 1 or layers[0] != images[0] or not motion
            or images[0]['x'] or images[0]['y'] or any(l.get('bind') for l in layers)
            or any(l.get('pause') or not l['loop'] for l in motion)):
        return None
    bg = Image.open(source/images[0]['source']).convert('RGBA')
    if bg.getextrema()[3][0] != 255:
        return None
    bg = bg.convert('RGB')
    remaining = [(0,0,*bg.size)]
    windows = []
    output = []
    # Keep entry counts and layer RAM modest on ESP8266.
    max_parts = min(6, 160//sum(l['frames'] for l in motion))
    for layer in layers[1:]:
        if layer['type'] != 'animation':
            output.append(layer)
            continue
        x, y = layer['x'], layer['y']
        w, h = layer['width'], layer['height']
        rect = (x,y,x+w,y+h)
        if (min(x,y)<0 or x+w>bg.width or y+h>bg.height or
                any(cut(rect,old) != [rect] for old in windows)):
            return None
        windows.append(rect)
        frames = []
        for i in range(layer['frames']):
            frame = Image.open(source/layer['source']/f'{i:03}.png').convert('RGBA')
            if frame.getextrema()[3][0] != 255 or frame.size != (w,h):
                return None
            frames.append(frame.convert('RGB'))
        # If text is sandwiched between the backdrop and the animation,
        # retain the full animation rectangle so it still covers that text.
        can_split = split and all(l['type']=='animation' for l in output)
        boxes = split_motion(frames,max_parts) if can_split else [(0,0,w,h)]
        bg.paste(frames[0],(x,y))
        for a,b,r,d in boxes:
            hole = (x+a,y+b,x+r,y+d)
            remaining = [part for old in remaining for part in cut(old,hole)]
            key = 'window'+str(len(output))
            folder = target/'animations'/key
            folder.mkdir(parents=True, exist_ok=True)
            for i, frame in enumerate(frames):
                frame.crop((a,b,r,d)).save(folder/f'{i:03}.png')
            output.append(dict(layer, id=key, source='animations/'+key,
                               x=x+a, y=y+b, width=r-a, height=d-b))
    # Horizontal LED bands can share the same two vertical side panels.
    if len(remaining)+len(output)>24:
        holes = [(l['x'],l['y'],l['x']+l['width'],l['y']+l['height'])
                 for l in output if l['type']=='animation']
        if len({(a,r) for a,b,r,d in holes}) == 1:
            left, right = holes[0][0], holes[0][2]
            remaining = [(left,0,right,bg.height)]
            for hole in holes:
                remaining = [part for old in remaining for part in cut(old,hole)]
            if left:
                remaining.append((0,0,left,bg.height))
            if right < bg.width:
                remaining.append((right,0,bg.width,bg.height))
    if len(remaining)+len(output)>26 or sum(map(area,windows))<256:
        return None
    backdrop = []
    for i, box in enumerate(remaining):
        piece = bg.crop(box)
        # Uniform pieces identical to the display background need no asset.
        if not ImageChops.difference(piece,Image.new('RGB',piece.size,m['display']['background'])).getbbox():
            continue
        key = 'panel'+str(i)
        path = 'images/'+key+'.png'
        (target/'images').mkdir(parents=True,exist_ok=True)
        piece.save(target/path)
        backdrop.append(dict(type='image',id=key,source=path,x=box[0],y=box[1]))
    m['layers'] = backdrop+output
    (target/'theme.json').write_text(json.dumps(m,indent=2)+'\n')
    return m
