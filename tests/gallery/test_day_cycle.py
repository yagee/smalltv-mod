"""Run after tools/package_release.py --lab-only with the gallery Python environment."""
from datetime import datetime, timezone
from pathlib import Path
import json
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import day_cycle
import theme_native


class DayCycle(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.output = Path(temp.name) / 'frames.rgb'

    def render(self, slug, minute, offset=0):
        epoch = int(datetime(2026, 12, 30, tzinfo=timezone.utc).timestamp())
        path = ROOT / 'docs/ru' / (slug + '.stheme')
        theme_native.run('preview', path, self.output, epoch + 60 * minute + offset, 4, 9, '@lang=ru')
        pixels = self.output.read_bytes()[12:]
        size = 240 * 240 * 3
        self.assertEqual(len(pixels), 9 * size)
        return [pixels[start:start + size] for start in range(0, len(pixels), size)]

    def test_live_is_the_default(self):
        docs = ROOT / 'docs'
        data = (docs / 'catalog.js').read_text().split('const catalog = ', 1)[1]
        catalog, _ = json.JSONDecoder().raw_decode(data)
        clocks = {t['id']: t for t in catalog if 'cycle' in t}
        self.assertEqual(set(clocks), day_cycle.DESIGNS)
        for slug, clock in clocks.items():
            self.assertEqual(set(clock['cycle']), set(day_cycle.PHASES))
            self.assertTrue(any('time.secondOfDay' in str(l.get('bind')) for l in clock['layers']))
            self.assertEqual({v['id'] for v in clock['cycle'].values()},
                             {slug + '-' + p for p in day_cycle.PHASES})
        for archive in ('themes.zip', 'themes-ru.zip'):
            with zipfile.ZipFile(docs / 'downloads' / archive) as bundle:
                for slug in clocks:
                    name = slug + '.stheme'
                    folder = 'ru' if archive == 'themes-ru.zip' else 'themes'
                    self.assertTrue(bundle.read(name) == (docs / folder / name).read_bytes())
                    self.assertNotIn(slug + '-live.stheme', bundle.namelist())

    def test_packages(self):
        for slug in day_cycle.DESIGNS:
            for folder in ('ru', 'themes'):
                root = ROOT / 'docs' / folder
                self.assertFalse((root / (slug + '-live.stheme')).exists())
                for name in {slug, *(slug + '-' + p for p in day_cycle.PHASES)}:
                    with self.subTest(name=name, folder=folder):
                        self.assertEqual(theme_native.validate_package(root / (name + '.stheme'))['id'], name)
            for phase, minute in day_cycle.PHASES.items():
                with self.subTest(slug=slug, phase=phase):
                    # The lighting is fixed. Time, date, and autonomous loops still run.
                    fixed = slug + '-' + phase
                    self.assertTrue(self.render(fixed, minute) == self.render(slug, minute))
                    raw = (ROOT / 'docs/themes' / (fixed + '.stheme')).read_bytes()
                    length = int.from_bytes(raw[10:14], 'little')
                    manifest = json.loads(raw[24:24 + length])
                    self.assertNotIn('time.hour', str(manifest))
                    self.assertNotIn('time.secondOfDay', str(manifest))

    def test_change_in_place(self):
        for slug in day_cycle.DESIGNS:
            # Compare a sky sample away from moving bodies and autonomous loops.
            x, y = {'rainy-loft': (49, 8), 'snow-shell': (47, 7),
                    'moomin-house': (3, 10)}.get(slug, (6, 8))
            pos = (y * 240 + x) * 3
            for hour, phase in [(5, 'dawn'), (8, 'day'), (17, 'dusk'), (21, 'night')]:
                with self.subTest(slug=slug, phase=phase):
                    frames = self.render(slug, hour * 60, -1)
                    fixed = self.render(slug + '-' + phase, hour * 60, -1)
                    self.assertNotEqual(frames[0][pos:pos+3], fixed[0][pos:pos+3])
                    self.assertEqual(frames[4][pos:pos+3], fixed[4][pos:pos+3])

    def test_motion_within_a_phase(self):
        for slug in day_cycle.DESIGNS:
            # Start the autonomous loops at the same frame and omit the time.
            # Both samples in each pair use the same palette.
            for phase, start, end in [('day', 9, 15), ('night', 1, 4)]:
                with self.subTest(slug=slug, phase=phase):
                    def sky(name, hour):
                        frame = self.render(name, hour * 60)[0]
                        # Moomin House places the digits beside the sky.
                        if slug == 'moomin-house':
                            return b''.join(frame[y*720:y*720+120] for y in range(60))
                        return frame[:240*85*3]
                    self.assertNotEqual(sky(slug, start), sky(slug, end))
                    fixed = slug + '-' + phase
                    self.assertEqual(sky(fixed, start), sky(fixed, end))

    def test_nap(self):
        # The cat's ears are above the skyline only while sitting up.
        at = (57 * 240 + 135) * 3
        def sitting(suffix, minute):
            return self.render('rainy-loft' + suffix, minute)[0][at:at+3] == bytes((16, 12, 32))
        for minute, expected in [(479, True), (480, False), (1019, False), (1020, True)]:
            self.assertEqual(sitting('', minute), expected)
        self.assertFalse(sitting('-day', 23 * 60))
        self.assertTrue(sitting('-night', 12 * 60))


if __name__ == '__main__':
    unittest.main()
