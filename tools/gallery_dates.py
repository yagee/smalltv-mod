"""Build localized downloads without changing the editable Studio originals."""
import json
import runpy
import re
from pixel_classic import columns, stf
from theme_native import validate_package
from struct import pack, unpack_from

skill = runpy.run_path('skills/smalltv-theme-clock/scripts/stheme.py')
dates = {lang: [days, months] for lang, days, months in zip(
    'en pt es fr de it'.split(), skill['DAYS_SHORT'], skill['MONTHS_SHORT'])}
dates['ru'] = ['Вс Пн Вт Ср Чт Пт Сб'.split(),
               'Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек'.split()]


glyphs = columns()


def embed(raw, russian=False):
    """Add only the glyphs used at each size, keeping image entries intact."""
    count, reserved, length, size = unpack_from('<HHHI', raw, 4)
    start = 14+length
    assert raw[:4] == b'STH1' and raw[14:start] == b'theme.json' and not reserved
    manifest = json.loads(raw[start:start+size])
    if manifest['spec'] == 1:
        return raw
    subsets = {}
    localized = False
    for layer in manifest['layers']:
        value = layer.get('value', '')
        if layer['type'] != 'text' or '{' not in value:
            continue
        height = layer.pop('size')
        layer['font'] = f'pixel{height}'
        chars = subsets.setdefault(height, {'-'})
        chars.update(re.sub(r'{[A-Z]+}', '', value))
        for token in re.findall(r'{([A-Z]+)}', value):
            if token in ('WD', 'MON'):
                localized = True
                for lang, names in dates.items():
                    if russian or lang != 'ru':
                        chars.update(''.join(names[0 if token == 'WD' else 1]))
            else:
                chars.update('0123456789')
    if russian and not localized:
        return None
    body = json.dumps(manifest, separators=(',', ':')).encode()
    fonts = bytearray()
    for height, chars in sorted(subsets.items()):
        name = f'fonts/pixel{height}.stf'.encode()
        data = stf(height, chars)
        fonts.extend(pack('<HI', len(name), len(data))+name+data)
    return (b'STH1'+pack('<HHHI', count+len(subsets), 0, length, len(body))
            +b'theme.json'+body+raw[start+size:]+fonts)


def russian(site, package, raw):
    data = embed(raw, russian=True)
    if data is None:
        return None
    dest = site/'ru'/package.name
    dest.parent.mkdir(exist_ok=True)
    dest.write_bytes(data)
    validate_package(dest)
    return len(data)
