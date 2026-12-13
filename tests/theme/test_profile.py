"""Regression cases for local performance analysis and release packing."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from package_release import make_eco, pack_clock
from theme_optimize import optimize
from theme_profile import profile


class ProfileTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def pack(self, name):
        source = ROOT/'themes'/name
        m = json.loads((source/'theme.json').read_text())
        pkg = self.root/(name+'.stheme')
        return pack_clock(source, m, pkg, self.root/name)

    def test_sparse_windows(self):
        folder, theme, stats, before = self.pack('server-room')
        self.assertLess(stats['pixels'], before['pixels'])
        self.assertLess(stats['kib'], before['kib'])
        self.assertLessEqual(stats['rows'], before['rows'])
        self.assertGreater(stats['peak'], stats['regular'])
        self.assertEqual(theme['spec'], 1)
        self.assertTrue((folder/'theme.json').is_file())

    def test_eco_and_mismatch_detection(self):
        source, m, stats, before = self.pack('warp-drive')
        self.assertEqual(stats['pixels'], before['pixels'])
        self.assertLess(stats['kib'], before['kib'])
        eco = make_eco(source, m, stats, self.root/'site', self.root/'work')
        self.assertLess(eco['profile']['pixels'], stats['pixels'])
        with self.assertRaisesRegex(ValueError, 'Different RGB565 pixels'):
            profile(self.root/'site'/eco['url'], self.root/'warp-drive.stheme')

    def test_time_bound_clock(self):
        _, _, stats, before = self.pack('flip-clock')
        self.assertEqual(stats, before)
        self.assertGreater(stats['peak'], stats['regular'])
        self.assertLess(stats['pixels'], stats['peak'])

    def test_never_cut_a_paused_animation(self):
        src = ROOT/'themes'/'autumn-drive'
        m = json.loads((src/'theme.json').read_text())
        next(l for l in m['layers'] if l['type']=='animation')['pause'] = 100
        self.assertIsNone(optimize(src, self.root, m))


if __name__ == '__main__':
    unittest.main()
