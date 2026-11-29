"""Original Frontier CIRC boundaries and full-sampler verification."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from adfrontier import circle_rows, TABLES


class FrontierProjectionTests(unittest.TestCase):
    def test_circle_rows_are_bounded_and_reject_truncation(self):
        empty = bytes(256)
        self.assertEqual(circle_rows(empty), [[] for _ in range(128)])
        valid = struct.pack('<3h', 1, 118, 10) + bytes(254)
        self.assertEqual(circle_rows(valid)[0], [[118, 10]])
        for invalid in (b'\0', empty[:-2], struct.pack('<h', -1) + empty,
                        struct.pack('<3h', 1, 120, 10) + empty, empty + b'\1\0'):
            with self.assertRaises(ValueError):
                circle_rows(invalid)

    def test_shipped_uvs_match_original_synthetic_sampler_hashes(self):
        original = json.loads(TABLES.read_text())
        data = json.loads((ROOT / 'all/art/startrek/final-frontier/index.json').read_text())['frontierProjection']
        for kind, count in [('partial', 6896), ('crescent', 12650)]:
            flat = data[kind]['pixels']
            self.assertEqual(len(flat), count * 3)
            self.assertEqual(hashlib.sha256(struct.pack('<' + 'H' * len(flat), *flat)).hexdigest(),
                             original['originalSamplerHashes'][kind])
            self.assertTrue(all(0 <= v < 512 for v in flat[1::3]))
            self.assertTrue(all(0 <= v < data[kind]['h'] for v in flat[2::3]))
            self.assertEqual(flat[::3], sorted(set(flat[::3])))
        self.assertEqual(data['sineQ16'][0], 0)
        self.assertEqual(data['sineQ16'][64], 65536)

    @unittest.skipUnless(os.environ.get('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Original math verification needs supplied source and research Unicorn')
    def test_complete_original_samplers_at_four_spin_offsets(self):
        from adfrontier_verify import verify
        report = verify(Path(os.environ['AD_STAR_TREK_SOURCE']))
        self.assertEqual(len(report['samples']), 16)

    @unittest.skipUnless(os.environ.get('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Original motion verification needs supplied source and research Unicorn')
    def test_original_motion_fixtures(self):
        from adfrontier_motion import samples
        actual = samples(Path(os.environ['AD_STAR_TREK_SOURCE']))
        expected = json.loads((ROOT / 'tests/fixtures/frontier-original-motion.json').read_text())
        self.assertEqual(actual, expected)


if __name__ == '__main__':
    unittest.main()
