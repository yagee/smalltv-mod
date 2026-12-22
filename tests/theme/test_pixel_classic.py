"""Check the gallery font subsets without relying on generated docs."""
import json
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'tools'))
from gallery_dates import dates, embed, glyphs
from theme_pack import font_glyphs


class PixelClassicTests(unittest.TestCase):
    def package(self, spec, text):
        layers = [dict(type='text', size=height, value=value) for height, value in text]
        body = json.dumps(dict(spec=spec, layers=layers)).encode()
        return b'STH1'+struct.pack('<HHHI', 1, 0, 10, len(body))+b'theme.json'+body

    def test_studio_and_numeric_only(self):
        studio = self.package(1, [(16, '{WD}')])
        self.assertEqual(embed(studio), studio)
        numeric = self.package(2, [(64, '{HH}:{MM}')])
        self.assertIsNone(embed(numeric, russian=True))
        data = embed(numeric)
        self.assertEqual(font_glyphs(data[data.index(b'STF1'):]), set('0123456789:-'))

    def test_full_trim(self):
        for size in (32, 48, 56):
            unit = size//8
            for value in ('{HH}:{MM}', '{HH}', '{DD}'):
                data = embed(self.package(2, [(size, value)]))
                font = data[data.index(b'STF1'):]
                for ch in font_glyphs(font):
                    offset = 12 + 8*(ord(ch)-font[6])
                    narrow = ':' in value and ch in '1:'
                    self.assertEqual(font[offset+2], (4 if narrow else 6)*unit)
                    if narrow:
                        self.assertEqual(font[offset+3], unit if ch == ':' else 0)

    def test_date_subsets(self):
        source = self.package(2, [(16, '{WD}'), (16, '{DD} {MON}'), (64, '{HH}:{MM}')])
        standard, russian = embed(source), embed(source, russian=True)
        self.assertEqual(standard.count(b'STF1'), 2)
        self.assertNotIn(b'STF2', standard)
        self.assertIn(b'STF1', russian)
        font = russian[russian.index(b'STF2'):]
        sparse = {chr(struct.unpack_from('<H', font, 12+95*8+10*i)[0]) for i in range(font[9])}
        self.assertEqual(sparse, set(''.join(sum(dates['ru'], []))))
        self.assertEqual(glyphs['p'], glyphs['р'])
        self.assertEqual(glyphs[':'], [0, 0, 20, 0, 0])
