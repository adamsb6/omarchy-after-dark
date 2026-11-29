"""Original live-cache plane integrity; private native capture is optional."""
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from read_spock_cached_bank import read


class CachedNomad(unittest.TestCase):
    def test_verified_native_planes(self):
        data = json.loads((ROOT / 'tools/data/spock-nomad-native-bank.json').read_text())
        color = bytes.fromhex(data['colorIndicesHex'])
        mask = bytes.fromhex(data['maskBitsHex'])
        self.assertEqual(len(color), 2704)
        self.assertEqual(len(mask), 416)
        self.assertEqual(sum(c != 0 and bool(mask[y*4+x//8] & (0x80 >> (x%8)))
                             for y in range(104) for x,c in enumerate(color[y*26:(y+1)*26])), 65)
        self.assertTrue(all(mask[y*4+3] & 0x3f == 0 for y in range(104)))
        profile=json.loads((ROOT/'tools/data/spock-device-palette.json').read_text())
        paletteHash=hashlib.sha256(bytes(c for rgb in profile['devicePalette']for c in rgb)).hexdigest()
        self.assertEqual(paletteHash,data['proof']['devicePaletteRgbBytesSha256'])
        self.assertEqual(hashlib.sha256((ROOT/'tools/reference_spock_cached_bank.c').read_bytes()).hexdigest(),
                         data['proof']['sourceSha256'])

    @unittest.skipUnless(os.environ.get('AFTER_DARK_SPOCK_CACHED_BANK'), 'private original native cache capture')
    def test_original_native_capture(self):
        actual = read(os.environ['AFTER_DARK_SPOCK_CACHED_BANK'])
        data = json.loads((ROOT / 'tools/data/spock-nomad-native-bank.json').read_text())
        for key in ['colorIndicesHex', 'maskBitsHex', 'width', 'height', 'maskStride']:
            self.assertEqual(actual[key], data[key])
        self.assertEqual(actual['devicePaletteRgbBytesSha256'],data['proof']['devicePaletteRgbBytesSha256'])
        self.assertEqual(actual['nativeBinarySha256'], data['proof']['nativeBinarySha256'])


if __name__ == '__main__':
    unittest.main()
