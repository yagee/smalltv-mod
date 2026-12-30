"""Check Studio downloads in the generated online and offline galleries."""
import json
from pathlib import Path
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / 'docs'
sys.path.insert(0, str(ROOT / 'tools'))
import theme_native


class StudioDownloads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = (DOCS / 'catalog.js').read_text().split('const catalog = ', 1)[1]
        catalog, _ = json.JSONDecoder().raw_decode(data)
        cls.variants = {}
        for clock in catalog:
            slug = clock['id']
            cls.variants[slug] = clock
            if clock['eco']:
                cls.variants[slug + '-eco'] = clock['eco']
            for scene in clock.get('cycle', {}).values():
                cls.variants[scene['id']] = scene

    def test_selected_version(self):
        for name in ('warp-drive', 'warp-drive-eco', 'astro-unit', 'cocoa-poodle',
                     'moss-lantern', 'pulse-trace', 'twin-dusk', 'rainy-loft-day',
                     'living-city-dawn', 'living-city-day', 'living-city-dusk'):
            self.assertEqual(self.variants[name]['studio'], f'studio/{name}.stheme')
        for name in ('living-city', 'living-city-night', 'rainy-loft', 'amber-bay-day',
                     'midnight-express-night', 'nixie-tube', 'rive-gauche'):
            self.assertFalse(self.variants[name]['studio'])

    def test_editor_packages(self):
        linked = set()
        with zipfile.ZipFile(DOCS / 'downloads/smalltv-lab.zip') as archive:
            for slug, variant in self.variants.items():
                url = variant['studio']
                if not url:
                    continue
                with self.subTest(slug=slug):
                    self.assertEqual(url, f'studio/{slug}.stheme')
                    linked.add(url)
                    path = DOCS / url
                    self.assertEqual(theme_native.validate_package(path)['id'], slug)
                    raw = path.read_bytes()
                    self.assertTrue(archive.read(url) == raw)
                    length = int.from_bytes(raw[10:14], 'little')
                    manifest = json.loads(raw[24:24 + length])
                    self.assertFalse(any('font' in layer for layer in manifest['layers']))
                    if slug.endswith('-eco'):
                        rates = {l['fps'] for l in manifest['layers'] if l['type'] == 'animation'}
                        self.assertEqual(rates, {variant['fps']})
            self.assertEqual(linked, {n for n in archive.namelist() if n.startswith('studio/')})
            self.assertEqual(linked, {f'studio/{p.name}' for p in (DOCS / 'studio').glob('*.stheme')})


if __name__ == '__main__':
    unittest.main()
