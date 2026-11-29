"""Original Sickbay named-resource associations and opaque panel rasterization."""
import json
from pathlib import Path
import struct
import sys
import unittest
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from adextract import Resource
from adstartrek import sickbay_data


class SickbaySourceTests(unittest.TestCase):
    def test_profile_uses_case_insensitive_name_table_alias_not_numeric_order(self):
        names = b'SKDI\0RIGFEVER\0'
        alias = struct.pack('<3H', 6 + len(names), 0xff05, 0x800f) + names + bytes(4)
        profile = bytes(10) + struct.pack('<30H', *range(30)) + b'\x04\x08RigFever' + bytes(30)
        result = sickbay_data([Resource(15, 1, alias), Resource(2, 106, profile)], {2: 'SKSD'})
        self.assertEqual(result['diagnosticAliases'], {'RIGFEVER': '15'})
        self.assertEqual(result['medicalProfiles']['106']['diagnosticId'], '15')

    def test_shipped_profiles_cover_exactly_the_named_diagnostics(self):
        data = json.loads((ROOT / 'all/art/startrek/sickbay/index.json').read_text())
        self.assertEqual({p['diagnosticId'] for p in data['medicalProfiles'].values() if 'diagnosticId' in p},
                         set(map(str, range(1, 23))))
        self.assertNotIn('diagnosticId', data['medicalProfiles']['100'])
        self.assertEqual(data['medicalProfiles']['112']['diagnosticId'], '22')

    def test_short_yellow_legends_are_opaque_original_images(self):
        folder = ROOT / 'all/art/startrek/sickbay'
        for rid in range(1000, 1020):
            with Image.open(folder / f'{rid}.png') as image:
                self.assertEqual(image.getchannel('A').getextrema(), (255, 255))
        # The generic edge-color key removed these main yellow strokes. These
        # counts come from the original SICT raster, not a redrawn text label.
        for rid, yellow in [(1002, 67), (1017, 71)]:
            with Image.open(folder / f'{rid}.png') as image:
                self.assertEqual(sum(pixel[:3] == (255, 204, 0) for pixel in image.getdata()), yellow)


if __name__ == '__main__':
    unittest.main()
