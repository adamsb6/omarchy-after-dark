"""Original unequal mono uploads use full mask bounds and color frame rectangles."""
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from read_spock_sampling import read

class UnequalMasks(unittest.TestCase):
    def test_native_dimension_and_bank_origin_contract(self):
        data=json.loads((ROOT/'tools/data/spock-unequal-mask-sampling.json').read_text())
        self.assertEqual(list(data['frames']),['3230','3237','3258','3301','3310'])
        self.assertEqual(data['frames']['3230']['x'],[0,1,3,4,5,6,8,9,10,11,13,14])
        self.assertEqual(data['frames']['3237']['y'],[0,1,2,4,5,6,7,8,9,11,12])
        self.assertEqual(data['frames']['3301']['origin'],[0,6])
        self.assertEqual(hashlib.sha256((ROOT/data['provenance']['source']).read_bytes()).hexdigest(),data['provenance']['sourceSha256'])

    @unittest.skipUnless(os.environ.get('AFTER_DARK_SPOCK_UNEQUAL_MASKS'),'private native mask assay')
    def test_actual_native_bitplanes(self):
        actual=read(os.environ['AFTER_DARK_SPOCK_UNEQUAL_MASKS'],frame_counts=(1,1,1,1,1),mask_planes=8,depths=(1,),masks=(1,))
        data=json.loads((ROOT/'tools/data/spock-unequal-mask-sampling.json').read_text())
        self.assertEqual(actual['binarySha256'],data['provenance']['nativeBinarySha256'])
        self.assertEqual(actual['getPixelCalls'],3840)
        for row,frame in zip(actual['maps'],data['frames'].values()):
            self.assertEqual(row['x'],frame['x'])
            self.assertEqual(row['y'],frame['y'])

if __name__=='__main__':unittest.main()
