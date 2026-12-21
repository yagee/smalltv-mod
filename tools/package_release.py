"""Assemble the static lab and release assets after tools/release.sh builds smalltv."""
import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

from PIL import Image

import gallery_dates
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


def pack_clock(source, manifest, package, scratch):
    """Compare native renders before accepting any lossless changes."""
    scratch.mkdir(parents=True)
    original = scratch/'source.stheme'
    original.write_bytes(build(source))
    before = profile(original)
    for split in (True, False):
        target = scratch/('split' if split else 'cut')
        candidate = optimize(source, target, manifest, split=split)
        if not candidate:
            continue
        package.write_bytes(build(target))
        after = profile(package, original)
        if (all(after[k] <= before[k] for k in ('rows','reads','pixels','peak','kib','size'))
                and after['kib'] < before['kib']):
            return target, candidate, after, before
    shutil.copyfile(original, package)
    return source, manifest, before, before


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
    path.write_bytes(build(dest))
    return dict(fps=rate, profile=profile(path), url=path.relative_to(site).as_posix())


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
        studio = m['spec'] == 1
        source = manifest.parent
        if studio:
            (site/'studio').mkdir(exist_ok=True)
            (site/'studio'/package.name).write_bytes(build(source))
            source = shutil.copytree(source, scratch/('localized-'+slug))
            m['spec'] = 2
            (source/'theme.json').write_text(json.dumps(m))
        folder, m, stats, before = pack_clock(source, m, package, scratch/slug)
        results[slug] = stats
        eco = make_eco(folder, m, stats, site, scratch/slug)
        if eco:
            eco['ruSize'] = gallery_dates.russian(site, site/eco['url'])
            results[slug+'-eco'] = eco['profile']
        subprocess.run([sys.executable, SKILL, 'validate', package], check=True)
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
        subprocess.run([sys.executable, SKILL, 'preview', package, packages / slug,
                        '--time', preview_time, '--seconds', str(seconds),
                        '--fps', str(fps), '--scale', '1'], check=True)
        sprites = clock_sheet(folder, m['layers'], site/'sprites'/(slug+'.png'))
        catalog.append(dict(id=slug, name=theme['name'], version=theme['version'],
                            profile=stats, eco=eco, studio=studio, ruSize=gallery_dates.russian(site, package), before={k:before[k] for k in ('pixels','kib','size')},
                            spec=m['spec'], size=package.stat().st_size, animated=bool(animations) or hands,
                            background=m['display']['background'], layers=m['layers'], sprites=sprites))
    if not catalog:
        raise ValueError('No themes found')
    (site / 'catalog.js').write_text('// Generated by tools/package_release.py\nconst catalog = ' +
                                     json.dumps(catalog, separators=(',', ':')) + ';\n')
    with (site/'catalog.js').open('a') as js:
        print('const clockDates =', json.dumps(gallery_dates.dates), ';', file=js)
        print('const dateGlyphs =', json.dumps(gallery_dates.glyphs), ';', file=js)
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
        archive(stage / 'themes.zip', (site / 'themes').glob('*.stheme'), site / 'themes')
        downloads = site/'downloads'
        downloads.mkdir()
        shutil.copyfile(stage/'themes.zip', downloads/'themes.zip')
        license_file = SKILL.with_name('FONT-LICENSE.txt')
        shutil.copyfile(license_file, site/license_file.name)
        russian = stage/'russian'
        russian.mkdir()
        for package in (site/'themes').glob('*.stheme'):
            variant = site/'ru'/package.name
            shutil.copyfile(variant if variant.exists() else package, russian/package.name)
        archive(downloads/'themes-ru.zip', russian.glob('*.stheme'), russian, extra=[license_file])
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
            archive(Path('dist/preview-eco.zip'), (site/'eco').glob('*.stheme'), site/'eco')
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
