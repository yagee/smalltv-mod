"""Build localized downloads without changing the editable Studio originals."""
import json
import runpy
from pathlib import Path
from struct import pack, unpack_from

skill = runpy.run_path('skills/smalltv-theme-clock/scripts/stheme.py')
dates = {lang: [days, months] for lang, days, months in zip(
    'en pt es fr de it'.split(), skill['DAYS_SHORT'], skill['MONTHS_SHORT'])}
dates['ru'] = ['Вс Пн Вт Ср Чт Пт Сб'.split(),
               'Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек'.split()]


def latin(ch):
    start = ord(ch)*5
    return list(skill['FONT'][start:start+5])


# Five-bit rows for the extra letters in the firmware's short Russian dates.
glyphs = {ch: latin(alias) for ch, alias in zip('АВСМОНасеро', 'ABCMOHacepo')}
for ch, rows in {
    'Я':[15,17,17,15,5,9,17], 'П':[31,17,17,17,17,17,17],
    'Ч':[17,17,17,15,1,1,1], 'Ф':[4,14,21,21,21,14,4],
    'И':[17,17,19,21,25,17,17], 'Д':[7,9,9,9,9,31,17],
    'н':[0,0,17,17,31,17,17], 'в':[0,0,30,17,30,17,30],
    'т':[0,0,31,4,4,4,4], 'б':[3,12,16,30,17,17,14],
    'п':[0,0,31,17,17,17,17], 'й':[10,4,17,19,21,25,17],
    'ю':[0,0,18,21,29,21,18], 'л':[0,0,15,9,9,9,17],
    'г':[0,0,31,16,16,16,16], 'к':[0,0,17,18,28,18,17],
    'я':[0,0,15,17,15,9,17],
}.items():
    glyphs[ch] = [sum(((row >> (4-x)) & 1) << y for y, row in enumerate(rows))
                  for x in range(5)]
assert set(''.join(sum(dates['ru'], []))) <= glyphs.keys()


def font(size):
    """Match the built-in GFX cell and the browser preview at both text sizes."""
    cell = (size*6+7)//8
    ink = bytearray()

    def record(columns):
        if not any(columns):
            return pack('<H6B', 0, cell, 0, 0, 0, 0, 0)
        offset = len(ink)
        bits = [bool(x*6//cell < 5 and columns[x*6//cell] & (1 << (y*8//size)))
                for y in range(size) for x in range(cell + cell%2)]
        ink.extend(240*a + 15*b for a, b in zip(bits[::2], bits[1::2]))
        return pack('<H6B', offset, cell, 0, 0, cell, size, 0)

    header = b'STF2'+bytes([size, size-2, 32, 95, 45, len(glyphs), 0, 0])
    dense = b''.join(record(latin(chr(i))) for i in range(32, 127))
    sparse = b''.join(pack('<H', ord(ch))+record(cols) for ch, cols in sorted(glyphs.items()))
    return header+dense+sparse+ink


def russian(site, package):
    # Reuse the validated STH1 image entries byte for byte.
    raw = package.read_bytes()
    count, reserved, length, size = unpack_from('<HHHI', raw, 4)
    start = 14+length
    assert raw[:4] == b'STH1' and raw[14:start] == b'theme.json' and not reserved
    manifest = json.loads(raw[start:start+size])
    sizes = set()
    for layer in manifest['layers']:
        if any(token in layer.get('value', '') for token in ('{WD}', '{MON}')):
            sizes.add(layer.pop('size'))
            layer['font'] = 'date'
    if not sizes:
        return None
    assert len(sizes) == 1 and sizes <= {12, 16} and manifest['spec'] == 2
    data = font(sizes.pop())
    body = json.dumps(manifest, separators=(',', ':')).encode()
    name = b'fonts/date.stf'
    dest = site/'ru'/package.name
    dest.parent.mkdir(exist_ok=True)
    dest.write_bytes(b'STH1'+pack('<HHHI', count+1, 0, length, len(body))+b'theme.json'
                     +body+raw[start+size:]+pack('<HI', len(name), len(data))+name+data)
    return dest.stat().st_size
