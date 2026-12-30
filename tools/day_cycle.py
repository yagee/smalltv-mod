"""Generate time-of-day packages from the gallery artwork, without touching originals."""
from copy import deepcopy
import json
from pathlib import Path
from random import Random
import shutil

from PIL import Image, ImageChops, ImageDraw

DESIGNS = {'amber-bay', 'midnight-express', 'snow-shell', 'rainy-loft', 'duck-pond',
           'santa-flight', 'panel-house', 'moomin-house', 'living-city'}
PHASES = {'dawn': 390, 'day': 720, 'dusk': 1110, 'night': 1350}
HOURS = [(0, 0), (5, 1), (8, 2), (17, 3), (21, 0)]
# Each row maps the same parts of the painting in Night, Dawn, Day, Dusk order.
# These keys refer to the unquantized source PNGs, before RGB565 conversion.
PALETTES = {
    'amber-bay': [
        '513764 995074 de6875 ff9569 ffbf74 ffe19b ffd199 fff3b1',
        '0b1033 172055 233478 414987 73538b 9181ba 56598e fff2cc',
        '7767ae b084be ec9eaa fdb699 ffd7a6 ffe7cd fff2d9 fffff0',
        '2266af 248abd 37add4 79d7ed a8ebf3 d6fff6 fffbf1 ffffcd',
        '513764 995074 de6875 ff9569 ffbf74 ffe19b ffd199 fff3b1'],
    'midnight-express': [
        '1c1240 382063 683080 ad418b ffdfaa e86891 663573 372052 160f30',
        '070b28 0e1747 242962 454584 fff3c4 6867ae 342e68 1b1949 100e30',
        '715597 b279bc e28daa f9b39a fff7ce ffa278 985883 573562 302046',
        '1760ae 227fc7 44b9e8 a0e2f5 fffed3 ffe793 639cc1 325783 20375d',
        '1c1240 382063 683080 ad418b ffdfaa e86891 663573 372052 160f30'],
    'duck-pond': [
        'e48b87 ffa77c ffcc87 fff6bd bc7872 5e716b 215356 5ca796 348c89 226e79 14505e 337986 77b969 89a65c 408969',
        '10143a 25295a 624780 fff6c3 42365e 28294b 15243c 2a456c 1a3759 152a49 0f233e 31516e 438f78 479074 246566',
        'b379ad f1a4ae ffd4b5 fffce3 b97f87 847782 3f6271 81a899 589e9f 347b8d 21556f 468d9d 82ae72 b9c972 54856a',
        '3894cd 72cae8 b6f1f3 ffffc4 6ba8b5 3c8992 196863 6edccc 3fbeaf 1697a3 097585 55c0c6 84d755 b7df53 32955a',
        'e17485 ff9270 ffc16e fff6bd b2646c 716070 334855 8c9a83 5d878a 366776 22465a 497988 7baa55 9a9e51 398467'],
    'rainy-loft': [
        '192045 293066 4e4c87 956b91 1b2445 36446b 302039 39243e 905065 ffc586',
        '192045 293066 4e4c87 956b91 1b2445 36446b 302039 39243e 905065 ffc586',
        '715d93 977cae d997a1 f7bd9e 48426a 7973a1 513555 65415c b36d72 ffd699',
        '44709a 6489ac 84aecb bad9e0 334c6a 76a3b9 3a475c 49566a ab7261 ffddac',
        '632f6b 96457a de7578 ffac77 3d2856 74456b 49203c 5d2947 a74d57 ffa958'],
    'snow-shell': [
        '0e1840 152759 233d77 4062a0 223973 38599a 1c3061 251d36 31223a 73404a 805052 aacbf1 adcdf1',
        '0e1840 152759 233d77 4062a0 223973 38599a 1c3061 251d36 31223a 73404a 805052 aacbf1 adcdf1',
        '726ba8 b287b5 eca3ae ffcba8 f5abab ffc69d e68da3 513750 513448 a85e58 de9777 ffe7e0 d6cae6',
        '2677ba 469fd6 7fcfe8 b7eef4 7ccae8 a7dff0 519acb 45475c 535169 af6950 eb9f6b f3ffff d9f5ff',
        '602c73 9f477f d96678 ff9567 f97763 ff9159 d95972 44213a 542641 853c42 b15444 ffd8bd e5b3c1']
}
# For the three winter scenes the original sky has a separate tone on every
# scanline. Use fewer long runs so the four skies stay small on LittleFS.
SKIES = ['101332 1e2050 373367 554276 805789', '625594 8974b4 c189b3 f4a8ae ffd59c',
         '1c6cb9 298ccd 45ace0 79cdee bceaf6', '35215f 723476 b0477a ed6965 ffa15b']


def rgb(code):
    return tuple(bytes.fromhex(code))


def colors(row):
    return list(map(rgb, row.split()))


def palette(rows, phase):
    source, target = colors(rows[0]), colors(rows[phase+1])
    assert len(source) == len(target)
    return dict(zip(source, target))


def recolor(image, mapping):
    out = Image.new('RGB', image.size)
    out.putdata([mapping.get(c, c) for c in image.getdata()])
    return out


def circle(draw, x, y, radius, color):
    draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=color)


def sparkle(image, region, inks, count, seed):
    rng = Random(seed)
    x, y, w, h = region
    for _ in range(count):
        u, v = rng.randrange(x, x+w), rng.randrange(y, y+h)
        if image.getpixel((u, v)) in inks:
            image.putpixel((u, v), rgb(rng.choice(['fff1bb', 'a4d5ff', 'd4cfff'])))


def landscape(scene, slug, phase):
    rows = PALETTES[slug]
    mapping = palette(rows, phase)
    if slug == 'amber-bay':
        mapping.update(palette([
            '11354b 1c5069 317686 3d8793 16263d 513859',
            '101d3c 192c50 354577 45628b 0b1130 242a54',
            '193e58 316579 64919c 84b7b9 282249 765076',
            '0c496b 116e91 279ebb 6fcddb 155265 477d89',
            '11354b 1c5069 317686 3d8793 16263d 513859'], phase))
    result = recolor(scene, mapping)
    draw = ImageDraw.Draw(result)
    if slug == 'amber-bay':
        if phase == 0:
            sparkle(result, (0, 0, 240, 56), colors(rows[1])[:4], 64, 13)
            draw.polygon([(49,30),(109,25),(109,34)], '#706391')
            draw.rectangle((38,28,47,32), '#fff4af')
        elif phase == 2:
            for x,y,w in [(64,15,32),(74,12,12),(147,24,38),(156,21,24),(193,23,9)]:
                draw.rectangle((x,y,x+w,y+1), '#effbff')
    elif slug == 'duck-pond':
        if phase == 0:
            sparkle(result,(0,0,240,30),colors(rows[1])[:3],43,9)
            for x,y in [(10,69),(21,54),(35,80),(196,56),(210,77),(226,49)]:
                circle(draw,x,y,2,'#809349')
                circle(draw,x,y,1,'#fcffa3')
        elif phase == 1:
            for x,y,w in [(4,46,54),(41,47,82),(137,49,71),(173,45,63),(57,52,32)]:
                draw.line((x,y,x+w,y),'#e7d0cd')
    elif slug == 'midnight-express' and phase==2:
        for x,y,w in [(99,12,53),(116,9,23),(17,26,21),(176,10,37)]:
            draw.rectangle((x,y,x+w,y+1),'#d9faff')
    return result


def loft(scene, phase):
    """Rebuild the window behind the cat, which was baked into the original."""
    im = recolor(scene, palette(PALETTES['rainy-loft'], phase))
    d = ImageDraw.Draw(im)
    sky = colors(PALETTES['rainy-loft'][phase+1])
    if phase:
        for x,y,w in [(45,33,23),(57,41,33),(40,49,19),(117,31,34),(142,34,11)]:
            d.line((x,y,x+w,y),sky[2])
    if phase == 2:
        for y in range(40,100):
            d.line((116,y,175,y),sky[1 if y<45 else 2 if y<61 else 3])
        for x,h in [(117,31),(130,40),(143,34),(156,28),(168,26)]:
            d.rectangle((x,100-h,x+10,99),sky[4])
            for yy in range(103-h,98,6):
                for xx in (x+2,x+7):
                    d.rectangle((xx,yy,xx+2,yy+2),sky[5])
        for y in range(92,109):
            d.line((176,y,183,y),im.getpixel((185,y)))
        for y in range(100,109):
            d.line((113,y,178,y),im.getpixel((110,y)))
    return im


def sleeping_cat():
    # Opaque silhouette is in front of the rain. The curled tail meets the paws.
    im = Image.new('RGBA',(72,40))
    d = ImageDraw.Draw(im)
    ink, fur, rim = '#100f23','#242039','#ffcc92'
    d.ellipse((10,6,64,35),rim)
    d.ellipse((10,8,64,36),fur)
    d.ellipse((12,13,63,36),ink)
    d.ellipse((16,18,59,32),fur)
    d.ellipse((19,21,57,33),ink)
    d.polygon([(3,7),(14,14),(22,13),(31,6),(30,24),(7,25)],rim)
    d.polygon([(4,9),(14,16),(22,15),(30,8),(29,24),(7,25)],ink)
    d.ellipse((4,14,31,33),ink)
    for x in (9,21):
        d.line([(x,23),(x+1,24),(x+4,24),(x+5,23)],'#efbe93')
    d.rectangle((16,26,18,26),'#e19489')
    d.ellipse((1,31,13,35),fur)
    d.ellipse((14,32,24,35),fur)
    d.line([(60,24),(57,30),(51,33),(26,33)],fur,5)
    d.line([(60,24),(57,30),(51,33),(26,33)],'#423452',1)
    return im


def winter(scene, slug, phase):
    """Keep the original stars, snow and roofs distinct from the scanline sky."""
    is_house = slug=='moomin-house'
    is_panel = slug=='panel-house'
    height = 204 if is_house else 110
    tones = colors(SKIES[phase])
    mapping = {}
    if is_house:
        # Keep the right half legible behind the vertical clock.
        mapping.update(palette([
            '123464 173a66 13254c 859bd1 ffad49 ffdf79',
            '123464 173a66 13254c 859bd1 ffad49 ffdf79',
            '485389 29497b 342951 987db1 ffc36b fff3ae',
            '1074a2 258abe 165372 93c9ed 80d5f3 bff3fe',
            '384274 343e6a 242147 ad7c9f ff9847 ffd875'],phase))
    elif is_panel:
        mapping.update(palette([
            '32304a 797086 776777 272439 0d1127 151830 484a64 7f7790 252547 111932',
            '32304a 797086 776777 272439 0d1127 151830 484a64 7f7790 252547 111932',
            '725b71 b59898 c09891 584659 392940 33253c 967382 dbb3a5 534262 303152',
            '8796aa d7d2c4 c2baa7 606e80 374b63 27405b b5b4ac fff2d5 455672 193956',
            '644358 af757a b47872 4a364b 2b1d3c 32213a 885570 e39e88 503256 281e43'],phase))
    else:
        mapping.update(palette([
            '515497 8e91c6 fff1c9 f2ddba 2a3567 251e47 34214c 0a183a 9db4e1 b5cdee',
            '515497 8e91c6 fff1c9 f2ddba 2a3567 251e47 34214c 0a183a 9db4e1 b5cdee',
            'db8f9e ffb399 fff1b6 ffe8b3 966684 5e3753 7f475d 312447 b687a4 c9afd3',
            '83d1ed ffe99f fffbc2 fffbc2 4b86ae 3e527b 9f4145 174364 97d2f3 c5e8ff',
            'd65957 ff8c55 ffda75 ffda75 883450 572440 812e46 301735 916794 b589b7'],phase))
    if phase:
        # Identify each sky gradient by its RGB ramp, avoiding roofs and trees.
        start, slope = ((17,20,53),(.26,.20,.32)) if is_house else (
            ((13,17,50),(.665,.45,.49)) if is_panel else ((8,15,51),(.63,.55,.75)))
        for y in range(0,height,2):
            for _, c in scene.crop((0,y,240,y+1)).getcolors():
                if all(abs(c[i]-start[i]-y*slope[i])<2 for i in range(3)):
                    mapping[c]=tones[min(4,y*5//height)]
    im=recolor(scene,mapping)
    if is_house:
        # Shade just the sky behind the numerals.
        shade=colors(['101332 1e2050 373367 554276 805789',
                      '382852 4c3665 644572 80566f 86576a',
                      '13467b 155588 1a6296 19618f 235e81',
                      '2c1b51 48245d 622952 7c3753 873e4f'][phase])
        if phase:
            for y in range(height):
                band=min(4,y*5//height)
                for x in range(102,240):
                    if im.getpixel((x,y)) in tones:
                        t=min(6,(x-102)//6)
                        im.putpixel((x,y),tuple((a*(6-t)+b*t)//6 for a,b in zip(tones[band],shade[band])))
    return im


def exposure(slug, scene, phase):
    if slug == 'rainy-loft':
        return loft(scene, phase)
    if slug in PALETTES:
        return landscape(scene, slug, phase)
    return winter(scene, slug, phase)


def frame_switch(name, x, y, w, h):
    stops = [dict(at=hour, frame=index) for hour, index in HOURS]
    return dict(type='animation', id=name, source='animations/'+name, x=x, y=y,
                width=w, height=h, fps=1, frames=4, loop=True,
                bind=dict(frame=dict(source='time.hour', stops=stops)))


def keep_colors(im, inks):
    out = Image.new('RGBA', im.size)
    out.putdata([(*c,255) if c in inks else (0,0,0,0) for c in im.getdata()])
    return out


def rain(folder, scene):
    """Keep the original rain, extending it behind the cat, and paint the cat last."""
    cat = scene.crop((112,39,184,109))
    colors_cat = colors('110f21 ffb778')
    sitting = keep_colors(cat,colors_cat)
    mask = sitting.getchannel('A')
    for f in folder.glob('*.png'):
        drops = Image.open(f).convert('RGBA')
        # Copy a second strip of rain from the left pane into the old silhouette.
        strip = drops.crop((2,37,62,98))
        drops.paste(strip,(80,37),mask.crop((2,0,62,61)))
        drops.save(f)
    for i in range(4):
        foreground = Image.new('RGBA',cat.size)
        if i == 2:
            foreground.paste(sleeping_cat(),(0,30))
        else:
            foreground = sitting
        path = folder.parent/'cat'/f'{i:03}.png'
        path.parent.mkdir(exist_ok=True)
        foreground.save(path)
    # A pair of tiny drifting sleep marks above the closed eyes.
    sleep = folder.parent/'sleep'
    sleep.mkdir()
    for i in range(4):
        marks=Image.new('RGBA',(18,19))
        d=ImageDraw.Draw(marks)
        for j in range(min(i,2)):
            x,y=2+7*j,12-7*j-i
            d.line([(x,y),(x+4,y),(x,y+4),(x+4,y+4)],'#fff7cf')
        marks.save(sleep/f'{i:03}.png')
    return [frame_switch('cat',112,39,72,70),
            dict(type='animation',id='sleep',source='animations/sleep',x=118,y=55,
                 width=18,height=19,frames=4,fps=1,loop=True,
                 show=[{'source':'time.hour','in':[[8,16]]}])]


def separate_motion(scene, slug, layers, root):
    """Store moving pixels once, never a copy of the old sky in each frame."""
    for layer in layers:
        if layer['type']!='animation':
            continue
        x,y,w,h = (layer[k] for k in ('x','y','width','height'))
        backing = scene.crop((x,y,x+w,y+h))
        folder = root/layer['source']
        for f in sorted(folder.glob('*.png')):
            frame = Image.open(f).convert('RGB')
            if slug == 'santa-flight':
                # The source background itself contains the sleigh at frame zero.
                # Select the moving sprite's inks even where it crosses the sun.
                sprite = keep_colors(frame,colors(
                    'b70e31 cf7033 bb602b 903f27 fff3dd ffe790 ffcd54 ffb550 f4942c cf1332 '
                    'ffffff a14a26 ffdb69 b73526 f21538 ef2536 e89653 fe343d 653331 ffa171 31162c '
                    '32162c 53243c 939bce 9c3d21 ac542c e8922e f8ad5a ff293f ffdf34 ffe281 '
                    'fff0bd fff264 fff8ce'))
            elif slug == 'moomin-house':
                inks = '29365b 66769c 35416c 495882 8395b8' if layer['id']=='smoke' else ''
                sprite = keep_colors(frame,colors(inks+' f1ffff ffffff'))
            else:
                diff = ImageChops.difference(frame,backing)
                channels = diff.split()
                mask = ImageChops.lighter(ImageChops.lighter(*channels[:2]),channels[2])
                sprite = frame.convert('RGBA')
                sprite.putalpha(mask.point([0]+[255]*255))
            sprite.save(f)
    if slug == 'santa-flight':
        # Restore the sky under the cover artwork from unobstructed pixels in
        # the loop. Where it is always covered, the sprite is always opaque.
        layer = next(l for l in layers if l['id']=='sleigh')
        for f in sorted((root/layer['source']).glob('*.png')):
            original = Image.open(Path('themes')/slug/layer['source']/f.name).convert('RGB')
            mask = Image.open(f).getchannel('A')
            scene.paste(original,(layer['x'],layer['y']),ImageChops.invert(mask))
    if slug == 'moomin-house':
        # The snow and smoke on the source cover are also part of frame zero.
        for layer in layers:
            if layer['type']!='animation':
                continue
            x,y,w,h = (layer[k] for k in ('x','y','width','height'))
            frames = [Image.open(f).convert('RGB') for f in sorted((Path('themes')/slug/layer['source']).glob('*.png'))]
            for j in range(h):
                for i in range(w):
                    if any(fr.getpixel((i,j))!=frames[0].getpixel((i,j)) for fr in frames[1:]):
                        inks=colors('29365b 66769c 35416c 495882 8395b8 f1ffff ffffff')
                        base=next((c for fr in frames if (c:=fr.getpixel((i,j))) not in inks),scene.getpixel((130,y+j)))
                        scene.putpixel((x+i,y+j),base)


# Centre at the horizon, highest point and opposite horizon, in screen pixels.
# Leave room for the lighthouse beam, the sitting cat and the tall house.
PATHS = {
    #                 radius  left  right  low  high
    'amber-bay':         (22,  110,  208,  68,  26),
    'midnight-express':  (18,   38,  151,  38,  20),
    'duck-pond':         (12,   42,  190,  30,  14),
    'snow-shell':        (10,   49,  191,  26,  16),
    'rainy-loft':        ( 9,   47,  163,  32,  29),
    'panel-house':       ( 9,   22,  218,  20,  10),
    'moomin-house':      (10,   11,   28,  41,  15),
    'santa-flight':      (31,   41,  197,  59,  33),
}


def clear_sky(scene, slug):
    """Remove only the baked-in disk and its halo, preserving foreground ink."""
    # The first five scenes use flat bands. The others have a unique sky
    # colour on each row, sampled away from stars, roofs and the sleigh.
    rect, inks, bands = {
        'amber-bay': ((125,32,186,82), 'fff3b1', [(0,'de6875'),(39,'ff9569'),(55,'ffbf74'),(74,'ffe19b')]),
        'midnight-express': ((53,9,105,60), 'ffdfaa e86891', [(0,'1c1240'),(18,'382063'),(33,'683080'),(45,'ad418b')]),
        'duck-pond': ((69,10,117,43), 'fff6bd', [(0,'ffa77c'),(24,'ffcc87')]),
        'snow-shell': ((46,4,87,43), 'fff6d8 223973 38599a', [(0,'0e1840'),(18,'152759'),(34,'233d77')]),
        'rainy-loft': ((49,22,81,55), 'ffe7c0', [(0,'293066'),(45,'4e4c87')]),
        'panel-house': ((184,2,220,31), '22204a ffe4b2', []),
        'moomin-house': ((6,15,48,55), '1c1b42 fff3ce', []),
        'santa-flight': ((108,2,205,96), '515497 8e91c6 fff1c9 f2ddba', []),
    }[slug]
    x0,y0,x1,y1 = rect
    old = set(colors(inks))
    for y in range(y0,y1):
        if bands:
            sky = next(rgb(code) for top,code in reversed(bands) if top <= y)
        else:
            sky = max(scene.crop((0,y,240,y+1)).getcolors())[1]
        for x in range(x0,x1):
            if scene.getpixel((x,y)) in old:
                scene.putpixel((x,y),sky)


def reflection(scene, slug, root):
    # Reuse the painting's highlights, aligned to the same horizontal track.
    box,inks = ((134,85,182,120),'f8b679') if slug=='amber-bay' else ((72,53,113,83),'ffe5a0 ffda88')
    glint = keep_colors(scene.crop(box),colors(inks))
    mask = glint.getchannel('A')
    water = Image.new('RGB', glint.size)
    for row in range(glint.height):
        y = box[1]+row
        ink = max(scene.crop((60,y,190,y+1)).getcolors())[1]
        water.paste(ink,(0,row,glint.width,row+1))
    scene.paste(water,box,mask)
    glint.save(root/'images/glint.png')
    return box[1],glint.width//2


def disk(slug, radius, night):
    r = radius
    im = Image.new('RGBA',(2*r+1,2*r+1))
    d = ImageDraw.Draw(im)
    if night:
        circle(d,r,r,r,'#fff2cf')
        if slug in ('panel-house','rainy-loft','moomin-house'):
            circle(d,r+r//2,r-r//3,r-1,(0,0,0,0))
        else:
            for x,y,size in [(5,8,2),(11,5,1),(10,12,2)]:
                circle(d,x*r//8,y*r//8,size*r//10,'#e1d5ca')
    else:
        circle(d,r,r,r,'#fff5b1')
        if slug == 'midnight-express':
            for y in range(r,2*r,4):
                d.line((0,y,2*r,y),(0,0,0,0),1+(y-r)//10)
    return im


def orbit(root, slug, glint):
    """Two linear arcs per body. Only a position change dirties the sprite."""
    bodies, lights = [], []
    for name in ('sun','moon'):
        r,x0,x1,low,high = PATHS[slug]
        if name == 'moon':
            if slug == 'rainy-loft':
                x1,low,high = 90,44,30
            if slug == 'amber-bay':
                x0 = 129
        asset = 'images/'+name+'.png'
        disk(slug,r,name=='moon').save(root/asset)
        # Midnight lies 3/8 of the way from 21:00 to 05:00.
        turn = x0 + round((x1-x0)*(3/8 if name=='moon' else 1/2))
        hours = ((21,24),(0,5)) if name=='moon' else ((5,13),(13,21))
        for index,(start,end) in enumerate(hours):
            def move(a,b):
                return dict(source='time.secondOfDay',input=[3600*start,3600*end],output=[a-r,b-r])
            x = move(x0,turn) if not index else move(turn,x1)
            y = move(low,high) if not index else move(high,low)
            cue = name+('rise','set')[index]
            show = [{'source':'time.hour','in':[[start,end-1]]}]
            bodies.append(dict(type='image',id=cue,source=asset,show=show,
                               x=x['output'][0],y=y['output'][0],bind=dict(x=x,y=y)))
            if glint:
                row,offset = glint
                track = dict(x, output=[v+r-offset for v in x['output']])
                lights.append(dict(type='image',id=cue+'-light',source='images/glint.png',show=show,
                                   x=track['output'][0],y=row,bind=dict(x=track)))
    return bodies,lights


def foreground(root,slug,scene,frames):
    """Small foreground cutouts keep the disk behind the skyline and window."""
    if slug in ('rainy-loft','snow-shell'):
        box = (102,20,108,56) if slug=='rainy-loft' else (117,3,123,37)
        frames = [scene.crop(box)]
    elif slug in ('midnight-express','duck-pond','amber-bay','panel-house'):
        box, inks = {
            'midnight-express': ((19,21,170,60),'663573 372052 160f30 180f36 f9619b b05793 64d4fa a5d6e1'),
            'duck-pond': ((30,23,203,43),'bc7872 5e716b 215356'),
            'amber-bay': ((87,67,231,91),'16263d 513859 317686 3d8793'),
            'panel-house': ((12,0,228,30),'0c1128 4c4a61'),
        }[slug]
        mask = keep_colors(scene.crop(box),colors(inks)).getchannel('A')
        # Don't store empty margins on either side of the silhouette.
        left,top,right,bottom = mask.getbbox()
        box = (box[0]+left,box[1]+top,box[0]+right,box[1]+bottom)
        mask = mask.crop(mask.getbbox())
        cutouts = []
        for frame in frames:
            cutout = Image.new('RGBA',mask.size)
            cutout.paste(frame.crop(box),(0,0),mask)
            cutouts.append(cutout)
        frames = cutouts
    else:
        return []
    x,y = box[:2]
    if all(f.tobytes()==frames[0].tobytes() for f in frames[1:]):
        frames[0].save(root/'images/rim.png')
        return [dict(type='image',id='rim',source='images/rim.png',x=x,y=y)]
    layer = frame_switch('rim',x,y,*frames[0].size)
    save_frames(root,layer,frames)
    return [layer]


def save_frames(root,layer,frames):
    assets = root/layer['source']
    assets.mkdir(parents=True)
    for i,frame in enumerate(frames):
        frame.save(assets/f'{i:03}.png')


def make_live(source, root):
    shutil.copytree(source,root)
    m=json.loads((root/'theme.json').read_text())
    slug=m['theme']['id']
    if slug=='living-city':
        return m
    m['spec']=2
    m['theme']['version']='1.1.0'
    base = m['layers'].pop(0)
    scene = Image.open(root/base['source']).convert('RGB')
    separate_motion(scene,slug,m['layers'],root)
    if slug=='rainy-loft':
        m['layers'].extend(rain(root/'animations/live',scene))
        # The original 8 FPS strip alone writes 111,328 pixels/s.
        next(l for l in m['layers'] if l['id']=='live')['fps']=4
    if slug in ('santa-flight','panel-house'):
        scene=scene.crop((0,0,240,150))
    # Limit the day-cycle layer to the art. Leave the time and date unbound.
    sky=frame_switch('scenery',0,0,*scene.size)
    clear_sky(scene,slug)
    glint = reflection(scene,slug,root) if slug in ('amber-bay','duck-pond') else None
    frames = [exposure(slug,scene,i) for i in range(4)]
    save_frames(root,sky,frames)
    bodies,lights = orbit(root,slug,glint)
    m['layers'][:0] = [sky,*bodies,*foreground(root,slug,scene,frames),*lights]
    return m


def at_minute(live,minute,variant):
    """Resolve just the lighting cues into still images. Keep real clock tokens,
    the moon phase, second bindings and all autonomous animation loops intact."""
    m=deepcopy(live)
    theme=m['theme']
    theme['id']+='-'+variant
    theme['name']+=' '+variant.title()
    theme['version']='1.0.0'
    layers=[]
    for layer in m['layers']:
        if not all(any(a<=minute//60<=b for a,b in rule['in']) for rule in layer.pop('show',[])):
            continue
        for key,binding in list(layer.get('bind',{}).items()):
            source=binding['source']
            if source not in ('time.hour','time.secondOfDay'):
                continue
            v=minute//60 if source=='time.hour' else 60*minute
            if 'stops' in binding:
                stop=next(s for s in reversed(binding['stops']) if s['at']<=v)
                value=stop.get('frame',stop.get('value'))
            else:
                a,b=binding['input']
                lo,hi=binding['output']
                value=int(lo+(v-a)*(hi-lo)/(b-a)+0.5)
            if key=='frame':
                layer['type']='image'
                layer['source']+=f'/{value:03}.png'
                for k in ('width','height','fps','frames','loop'):
                    del layer[k]
            else:
                layer[key]=value
            del layer['bind'][key]
        if not layer.get('bind'):
            layer.pop('bind',None)
        layers.append(layer)
    m['layers']=layers
    return m
