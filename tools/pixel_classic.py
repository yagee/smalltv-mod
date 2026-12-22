"""Pixel Classic by yagee (glyphs under CC BY-NC 4.0, see themes/LICENSE.md). One hex digit pair per row, low 5 bits, left to right.
Only the characters needed by SmallTV's seven short date tables.
"""
ROWS = """
0 0e11131519110e
1 040c040404040e
2 1e01010e10101f
3 1e01010e01011e
4 02060a121f0202
5 1f10101e01011e
6 0e10101e11110e
7 1f010204080808
8 0e11110e11110e
9 0e11110f01010e
- 0000000e000000
. 00000000000606
: 00000400040000
A 0e11111f111111
D 1c12111111121c
E 1f10101e10101f
F 1f10101e101010
G 0f10101711110f
H 1111111f111111
J 0702020202120c
L 1010101010101f
M 111b1515111111
N 11191515131111
O 0e11111111110e
Q 0e11111115120d
S 0f10100e01011e
T 1f040404040404
V 111111110a0a04
W 1111111515150a
a 00000e010f110f
b 10101e1111111e
c 00000f1010100f
d 01010f1111110f
e 00000e111f100f
g 000f11110f010e
h 10101e11111111
i 04000c0404040e
k 10101214181412
l 0c040404040402
m 00001a15151515
n 00001e11111111
o 00000e1111110e
p 00001c121c1010
r 00001619101010
s 00000f100e011e
t 08081e08080906
u 0000111111110f
v 00001111110a04
x 0000110a040a11
y 001111110f010e
z 00001f0204081f
В 1e11111e11111e
Д 0e0a0a0a121f11
И 11111315191111
П 1f111111111111
С 0f10101010100f
Ф 040e1515150e04
Ч 1111110f010101
Я 0f11110f050911
б 030c101e11110e
в 00001e111e111e
г 00001f10101010
к 000011121c1211
й 0a041113151911
л 00000f09090911
н 000011111f1111
т 00001f04040404
ю 000012151d1512
я 00000f110f0509
"""
def columns():
    result={' ':[0]*5}
    for line in ROWS.strip().splitlines():
        ch, encoded=line.split()
        rows=bytes.fromhex(encoded)
        assert len(rows)==7 and max(rows)<32 and ch not in result, ch
        result[ch]=[sum(((v>>(4-x))&1)<<y for y,v in enumerate(rows)) for x in range(5)]
    for letter,twin in zip('АМНОаеорс','AMHOaeopc'):
        result[letter]=result[twin]
    result['п']=[124,4,4,4,124]
    return result


def stf(size, alphabet):
    """Compile a cropped STF1 subset, using STF2 for Cyrillic dates."""
    from struct import pack
    glyphs = columns()
    cell = (size*6+7)//8
    ink = bytearray()

    def entry(ch):
        if ch not in alphabet:
            return bytes(8)
        if ch == ' ':
            return pack('<H6B', 0, cell, 0, 0, 0, 0, 0)
        cols = glyphs[ch] + [0]
        pixels = [(x,y) for y in range(size) for x in range(cell)
                  if cols[x*6//cell] & (1 << (y*8//size))]
        left, top = map(min, zip(*pixels))
        right, bottom = map(max, zip(*pixels))
        width, height = right-left+1, bottom-top+1
        stride = (width+1)//2
        bitmap = bytearray(stride*height)
        for x,y in pixels:
            bitmap[(y-top)*stride+(x-left)//2] |= 15 if (x-left)%2 else 240
        # Full trim only for HH:MM. Dates and separate digit windows stay fixed.
        trim = size//8 if ':' in alphabet and ch in '1:' else 0
        result = pack('<H6B', len(ink), cell-2*trim, left-trim, top, width, height, 0)
        ink.extend(bitmap)
        return result

    extra = sorted(ch for ch in alphabet if ord(ch)>126)
    first, end = (32, 127) if extra else (ord(min(alphabet)), ord(max(alphabet))+1)
    header = (b'STF2' if extra else b'STF1') + bytes(
        [size, size-2, first, end-first, ord('-'), len(extra), 0, 0])
    dense = b''.join(entry(chr(i)) for i in range(first, end))
    sparse = b''.join(pack('<H',ord(ch))+entry(ch) for ch in extra)
    return header+dense+sparse+ink
