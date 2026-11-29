"""Full native finite polygon masks, independent of candidate rasterizer."""
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from read_spock_polygons import read

class SpockPolygons(unittest.TestCase):
    def test_complete_native_masks(self):
        data=json.loads((ROOT/'tools/data/spock-phaser-polygons.json').read_text())
        self.assertEqual(data['provenance']['nativeGetPixelCalls'],17384)
        self.assertEqual([frame['inkPixels']for frame in data['frames']],[506,506,469,469])
        self.assertEqual(hashlib.sha256((ROOT/data['provenance']['source']).read_bytes()).hexdigest(),data['provenance']['sourceSha256'])
        for frame in data['frames']:
            ink=bytes.fromhex(frame['inkHex'])
            self.assertEqual(len(ink),frame['width']*frame['height'])
            self.assertEqual(sum(ink),frame['inkPixels'])
            self.assertTrue(all(v in(0,1)for v in ink))

    @unittest.skipUnless(os.environ.get('AFTER_DARK_SPOCK_POLYGONS'),'private native polygon assay')
    def test_actual_native_result(self):
        actual=read(os.environ['AFTER_DARK_SPOCK_POLYGONS'])
        data=json.loads((ROOT/'tools/data/spock-phaser-polygons.json').read_text())
        self.assertEqual(actual['nativeBinarySha256'],data['nativeBinarySha256'])
        self.assertEqual(actual['frames'],data['frames'])

if __name__=='__main__':unittest.main()
