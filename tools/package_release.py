"""Assemble the static lab and release assets after tools/release.sh builds smalltv."""
import argparse
from datetime import datetime, timezone
import struct
import theme_native
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

from PIL import Image

import gallery_dates
import day_cycle
import notify_gallery
from theme_optimize import optimize
from theme_pack import build
from theme_profile import BUSY_PIXELS, profile, report

SKILL = Path('skills/smalltv-theme-clock/scripts/stheme.py')
FIRMWARE = Path('.pio/build/smalltv/firmware.bin')


def archive(path, files, root, extra=()):
    # Fixed timestamps keep hashes stable across packaging runs.
    with zipfile.ZipFile(path, 'w') as bundle:
        for f in extra:
            bundle.writestr(zipfile.ZipInfo(f.name), f.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
        for f in sorted(files):
            info = zipfile.ZipInfo(f.relative_to(root).as_posix())
            bundle.writestr(info, f.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)


def render_preview(package, raw, start, fps, seconds):
    """Render embedded fonts with the same engine as the device."""
    epoch = int(datetime.fromisoformat(start).replace(tzinfo=timezone.utc).timestamp())
    count = fps * seconds
    theme_native.run('preview', package, raw, epoch, fps, count)
    with raw.open('rb') as stream:
        if stream.read(12) != b'STP1'+struct.pack('<HHHH', 240, 240, fps, count):
            raise ValueError(f'Invalid preview for {package}')
        frames = [Image.frombytes('RGB', (240, 240), stream.read(240*240*3))
                  for _ in range(count)]
    raw.unlink()
    frames[0].save(package.with_suffix('.png'))
    delays = [10*(round((i+1)*100/fps)-round(i*100/fps)) for i in range(count)]
    frames[0].save(package.with_suffix('.gif'), save_all=True, append_images=frames[1:],
                   loop=0, duration=delays, disposal=2)


def pack_clock(source, manifest, package, scratch):
    """Compare native renders before accepting any lossless changes."""
    scratch.mkdir(parents=True)
    original = scratch/'source.stheme'
    original.write_bytes(gallery_dates.embed(build(source)))
    before = profile(original)
    for split in (True, False):
        target = scratch/('split' if split else 'cut')
        candidate = optimize(source, target, manifest, split=split)
        if not candidate:
            continue
        package.write_bytes(gallery_dates.embed(build(target)))
        after = profile(package, original)
        if (all(after[k] <= before[k] for k in ('rows','reads','pixels','peak','kib','size'))
                and after['kib'] < before['kib']):
            return target, candidate, after, before
    shutil.copyfile(original, package)
    return source, manifest, before, before


def studio_copy(site, manifest, raw):
    """Offer the unmodified artwork with the built-in font before embedding Pixel Classic."""
    # Studio bb4950e imports both specs, but not the gallery's clock-driven
    # bindings, layer visibility, hand shapes or numeric month token.
    for layer in manifest['layers']:
        if layer.get('show') or layer.get('shape') == 'hand' or 'font' in layer:
            return None
        if any(b['source'].startswith('time.') or key == 'frame'
               for key, b in layer.get('bind', {}).items()):
            return None
        value = layer.get('value', '')
        if not isinstance(value, str) or '{MO}' in value:
            return None
    path = site/'studio'/(manifest['theme']['id']+'.stheme')
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(raw)
    return path.relative_to(site).as_posix()


def make_eco(source, m, stats, site, scratch):
    # Keep every original frame and synchronized layers. Only the rate changes.
    motion = [l for l in m['layers'] if l['type']=='animation']
    if (stats['pixels'] <= BUSY_PIXELS or not motion or any(l.get('bind') or l.get('pause')
            or not l['loop'] for l in motion) or len({l['fps'] for l in motion}) != 1):
        return None
    fps = motion[0]['fps']
    if fps < 3:
        return None
    slow = deepcopy(m)
    slow['theme']['id'] += '-eco'
    slow['theme']['name'] += ' Eco'
    rate = max(2, min(fps-1, round(fps*BUSY_PIXELS/stats['pixels']), (fps+1)//2))
    for layer in slow['layers']:
        if layer['type']=='animation':
            layer['fps'] = rate
    dest = scratch/'eco'
    shutil.copytree(source, dest)
    (dest/'theme.json').write_text(json.dumps(slow,indent=2)+'\n')
    path = site/'eco'/(slow['theme']['id']+'.stheme')
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build(dest)
    path.write_bytes(gallery_dates.embed(raw))
    return dict(fps=rate, profile=profile(path), url=path.relative_to(site).as_posix(),
                studio=studio_copy(site, slow, raw), ruSize=gallery_dates.russian(site, path, raw))


def clock_sheet(source, layers, output):
    """Pack each clock into one independently cacheable, RGB565-quantized PNG."""
    tiles = {}
    for layer in layers:
        if layer['type'] not in ('image', 'animation'):
            continue
        key = layer['source']
        if key in tiles:
            continue
        path = source/key
        paths = ([path] if layer['type'] == 'image' else
                 [path/f'{i:03}.png' for i in range(layer['frames'])])
        tiles[key] = [Image.open(file).convert('RGBA') for file in paths]

    # Every sequence occupies whole rows so the browser can index it directly.
    sprites = {}
    width = height = 0
    for key, frames in tiles.items():
        w, h = frames[0].size
        columns = min(len(frames), 960//w)
        sprites[key] = dict(y=height, w=w, h=h, columns=columns)
        width = max(width, columns*w)
        height += math.ceil(len(frames)/columns)*h
    if sprites:
        sheet = Image.new('RGBA', (width, height))
        for key, frames in tiles.items():
            pos = sprites[key]
            for i, frame in enumerate(frames):
                row, column = divmod(i, pos['columns'])
                sheet.paste(frame, (column*pos['w'], pos['y']+row*pos['h']))
        rb = [(v >> 3)*255//31 for v in range(256)]
        green = [(v >> 2)*255//63 for v in range(256)]
        sheet.point(rb+green+rb+list(range(256))).save(output, optimize=True)
    return sprites


def build_cycle(root, live, site, results):
    """Freeze four scenes while sharing the main clock's sprite sheet in the gallery."""
    variants = {}
    for key, minute in day_cycle.PHASES.items():
        m = day_cycle.at_minute(live, minute, key)
        name = m['theme']['id']
        path = site/'themes'/(name+'.stheme')
        if path.exists():
            raise ValueError(f'Duplicate theme ID {name}')
        (root/'theme.json').write_text(json.dumps(m))
        raw = build(root)
        path.write_bytes(gallery_dates.embed(raw))
        theme_native.validate_package(path)
        stats = results[name] = profile(path)
        item = dict(id=name, version=m['theme']['version'], profile=stats, studio=studio_copy(site, m, raw),
                    ruSize=gallery_dates.russian(site,path,raw), layers=m['layers'])
        # The installed package has a single PNG. The preview reuses its tile
        # in the Live sprite sheet, even when opened directly from disk.
        for layer in item['layers']:
            if layer['type']=='image' and layer['source'].startswith('animations/'):
                folder, frame = layer['source'].rsplit('/', 1)
                layer.update(source=folder, still=int(Path(frame).stem))
        variants[key] = item
    return variants


def build_themes(site, scratch):
    catalog = []
    results = {}
    packages = site / 'themes'
    packages.mkdir()
    (site/'sprites').mkdir()
    for manifest in sorted(Path('themes').glob('*/theme.json')):
        m = json.loads(manifest.read_text())
        theme = m['theme']
        slug = theme['id']
        if not re.fullmatch(r'[a-z0-9_-]+', slug):
            raise ValueError(f'Invalid theme ID in {manifest}')
        package = packages / (slug + '.stheme')
        if package.exists():
            raise ValueError(f'Duplicate theme ID {slug}')
        source = manifest.parent
        if slug in day_cycle.DESIGNS:
            # Keep the published theme IDs and filenames for installs and rotation.
            source = scratch/('live-'+slug)
            m = day_cycle.make_live(manifest.parent, source)
            (source/'theme.json').write_text(json.dumps(m))
            theme = m['theme']
        # Preserve the existing Spec 1 editor files. Only the device copies
        # need a Spec 2 manifest for the embedded fonts.
        studio_source = source
        studio_manifest = m
        if m['spec'] == 1:
            m = dict(m, spec=2)
            source = shutil.copytree(source, scratch/('localized-'+slug))
            (source/'theme.json').write_text(json.dumps(m))
        folder, m, stats, before = pack_clock(source, m, package, scratch/slug)
        raw = build(folder)
        studio = studio_copy(site, studio_manifest, raw if folder == studio_source else build(studio_source))
        results[slug] = stats
        eco = make_eco(folder, m, stats, site, scratch/slug)
        if eco:
            results[slug+'-eco'] = eco['profile']
        theme_native.validate_package(package)
        animations = [l for l in m['layers'] if l['type'] == 'animation']
        seconds, fps = (60, 1) if not animations else (8, max(l['fps'] for l in animations))
        hands = any(l.get('shape') == 'hand' for l in m['layers'])
        preview_time = '2026-09-23T10:09:38' if hands else '2026-09-23T23:58:30'
        if any('group' in layer.get('bind', {}).get('frame', {}) for layer in animations):
            # Include a minute change so one-shot page flips appear in the GIF.
            preview_time = '2026-09-23T23:58:59'
            seconds = 3
        elif animations and not any(l.get('bind') for l in animations):
            # Render complete loops even when the period isn't a whole second.
            period = math.lcm(*(l['frames'] // math.gcd(l['frames'], l['fps']) for l in animations))
            seconds = period if period <= 10 else 8
        if slug == 'digital-rain':
            seconds, fps = 10, 5
        render_preview(package, scratch/slug/'frames.rgb', preview_time, fps, seconds)
        sprites = clock_sheet(folder, m['layers'], site/'sprites'/(slug+'.png'))
        catalog.append(dict(id=slug, name=theme['name'], version=theme['version'],
                            profile=stats, eco=eco, studio=studio, ruSize=gallery_dates.russian(site, package, raw), before={k:before[k] for k in ('pixels','kib','size')},
                            spec=m['spec'], size=package.stat().st_size, animated=bool(animations) or hands,
                            background=m['display']['background'], layers=m['layers'], sprites=sprites))
        if slug in day_cycle.DESIGNS:
            catalog[-1]['cycle'] = build_cycle(source, m, site, results)
    if not catalog:
        raise ValueError('No themes found')
    (site / 'catalog.js').write_text('// Generated by tools/package_release.py\nconst catalog = ' +
                                     json.dumps(catalog, separators=(',', ':')) + ';\n')
    with (site/'catalog.js').open('a') as js:
        print('const clockDates =', json.dumps(gallery_dates.dates), ';', file=js)
        print('const pixelClassic =', json.dumps(gallery_dates.glyphs), ';', file=js)
    report(results, scratch)
    return len(catalog)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab-only', action='store_true', help='Refresh local previews without replacing release archives')
    args = parser.parse_args()
    config = Path('src/config.h').read_text()
    version = re.search(r'^#define FW_VERSION\s+"([0-9]+\.[0-9]+\.[0-9]+)"', config, re.M)[1] + '-yagee'
    firmware = FIRMWARE.read_bytes()
    for marker in (version, 'https://github.com/yagee/smalltv-mod', 'firmware.bin',
                   'https://raw.githubusercontent.com/giovi321/smalltv-mod/data/quotes/'):
        if marker.encode() + b'\0' not in firmware:
            raise ValueError(f'Expected firmware marker missing: {marker}')
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        site = stage / 'site'
        site.mkdir()
        count = build_themes(site, stage)
        html = Path('lab/index.template.html').read_text().replace('@@VERSION@@', version)
        html = html.replace('@@UPSTREAM@@', version.removesuffix('-yagee'))
        html = html.replace('@@SIZE@@', f'{len(firmware):,}').replace(
            '@@SHA@@', hashlib.sha256(firmware).hexdigest())
        for name in ('lab.css', 'lab.js'):
            source = Path('lab') / name
            if not source.stat().st_size:
                raise ValueError(f'Empty lab asset: {source}')
            shutil.copyfile(source, site / name)
        (site / 'index.html').write_text(html)
        (site / '.nojekyll').touch()
        notify_gallery.generate(site / 'notifications.js')
        (stage / 'firmware.bin').write_bytes(firmware)
        license_doc = site/'THEME-LICENSE.md'
        shutil.copyfile('themes/LICENSE.md', license_doc)
        archive(stage / 'themes.zip', (site / 'themes').glob('*.stheme'), site / 'themes', extra=[license_doc])
        downloads = site/'downloads'
        downloads.mkdir()
        archive(downloads/'animations.zip', (site/'animations').glob('*.sanim'), site/'animations')
        shutil.copyfile(stage/'themes.zip', downloads/'themes.zip')
        license_file = SKILL.with_name('FONT-LICENSE.txt')
        shutil.copyfile(license_file, site/license_file.name)
        russian = stage/'russian'
        russian.mkdir()
        for package in (site/'themes').glob('*.stheme'):
            variant = site/'ru'/package.name
            shutil.copyfile(variant if variant.exists() else package, russian/package.name)
        archive(downloads/'themes-ru.zip', russian.glob('*.stheme'), russian, extra=[license_doc])
        shutil.copytree(site, 'docs', dirs_exist_ok=True)
        # Hosted pages already have the original logo in the Astro source tree.
        logo = Path('src/assets/logo.svg')
        (site / logo).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path('docs') / logo, site / logo)
        (site / 'index.html').write_text(html.replace('<body>', '<body data-offline>'))
        archive(stage / 'smalltv-lab.zip', (p for p in site.rglob('*') if p.is_file()), site,
                extra=[stage / 'firmware.bin'])
        # Keep the hosted archives outside the offline tree to avoid nesting ZIPs.
        downloads = Path('docs/downloads')
        downloads.mkdir(exist_ok=True)
        for name in ('themes.zip', 'smalltv-lab.zip'):
            shutil.copyfile(stage / name, downloads / name)
        Path('dist').mkdir(exist_ok=True)
        for name in ('clock-profile.csv','clock-profile.json'):
            shutil.copyfile(stage/name, Path('dist')/name)
        if args.lab_only:
            archive(Path('dist/preview-eco.zip'), (site/'eco').glob('*.stheme'), site/'eco', extra=[license_doc])
            shutil.copyfile(stage/'smalltv-lab.zip', 'dist/preview-lab.zip')
            shutil.copyfile(stage/'themes.zip', 'dist/preview-themes.zip')
            print(f'Local preview ready ({count} themes)')
            return
        assets = ['firmware.bin', 'themes.zip', 'smalltv-lab.zip']
        checks = ''.join(f'{hashlib.sha256((stage / f).read_bytes()).hexdigest()}  {f}\n'
                         for f in assets)
        (stage / 'SHA256SUMS').write_text(checks)
        for f in assets + ['SHA256SUMS']:
            shutil.copyfile(stage / f, Path('dist') / f)
    print(f'Ready for manual release v{version} in dist/ ({count} themes)')


if __name__ == '__main__':
    main()
