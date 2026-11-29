"""Native Win16 brush importer and explicitly bounded whole-mask qualification."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from mission_gdi import brushes,import_brushes,raster_mask

class MissionGdiTests(unittest.TestCase):
    def test_native_tiles_and_full_mask_hashes(self):
        lookup=brushes();self.assertEqual(len(lookup['patterns']),1772)
        source=json.loads((ROOT/'tests/fixtures/mission-melt-source.json').read_text())
        proof=json.loads((ROOT/'tests/fixtures/mission-gdi-masks.json').read_text())
        for case,expected in zip(source['cases'],proof['cases']):
            pixels=raster_mask([0,0,320,160],case['operations'],lookup);packed=bytearray(6400)
            for i,v in enumerate(pixels):
                if v:packed[i//8]|=128>>(i%8)
            self.assertEqual(hashlib.sha256(packed).hexdigest(),expected['sourceMaskSha256'])
        self.assertEqual(sum(c['differentPixels']==0 for c in proof['cases']),43)
        self.assertEqual(sum(c['differentPixels'] for c in proof['cases']),10206)
        self.assertEqual([c['index'] for c in proof['cases'] if c['differentPixels']], [17,26,27,36,37,46,47])

    def test_truncated_or_wrong_probe_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'bad.bin';p.write_bytes(b'WDITHER1COMPLETE')
            with self.assertRaises(ValueError):import_brushes(p)
            p.write_bytes(b'WDITHER1'+bytes(655380)+b'COMPLETE')
            with self.assertRaises(ValueError):import_brushes(p)

    def test_optional_native_capture_reimport(self):
        p=ROOT.parent/'after-dark-reference-vm/driver-media/watcom-gdi-probe/native-wdither64.bin'
        if not p.exists():self.skipTest('Native reference brush capture is external to the repository')
        self.assertEqual(import_brushes(p),brushes())

if __name__=='__main__':unittest.main()
