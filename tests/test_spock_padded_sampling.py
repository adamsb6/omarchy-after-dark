"""Finite native sampling contracts for the source3 padded cache layout."""
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from read_spock_sampling import read

class PaddedSampling(unittest.TestCase):
    def test_source_layout_and_independent_planes(self):
        data=json.loads((ROOT/'tools/data/spock-padded-cache-sampling.json').read_text())
        old=json.loads((ROOT/'tools/data/spock-gdi-sampling.json').read_text())
        self.assertEqual(data['flower']['frames'],old['flower']['frames'])
        self.assertEqual(data['flower']['backingSize'],[48,60])
        self.assertEqual([(f['width'],f['height'])for f in data['horta']['frames']],[(106,48),(102,48),(104,48)])
        self.assertEqual(data['horta']['frameOffsets'],[0,48,96])
        self.assertEqual(hashlib.sha256((ROOT/data['provenance']['source']).read_bytes()).hexdigest(),data['provenance']['sourceSha256'])
        for frame in data['horta']['frames']:
            self.assertNotEqual(frame['color']['x'],frame['mask']['x'])

    @unittest.skipUnless(os.environ.get('AFTER_DARK_SPOCK_PADDED_SAMPLING'),'private native sampling binary')
    def test_actual_native_capture(self):
        actual=read(os.environ['AFTER_DARK_SPOCK_PADDED_SAMPLING'],frame_counts=(8,1,1,1,8,1,1,1),color_planes=8,color_bits=1,color_scale=255,primitive_actor_start=8)
        data=json.loads((ROOT/'tools/data/spock-padded-cache-sampling.json').read_text())
        self.assertEqual(actual['binarySha256'],data['provenance']['nativeBinarySha256'])
        self.assertEqual(actual['getPixelCalls'],34944)
        for row in actual['maps']:
            actor=row['actor']%4
            frame=data['horta'if actor else'flower']['frames'][actor-1 if actor else row['frame']]
            self.assertEqual(frame['mask'if row['mask']else'color'],{key:row[key]for key in ['x','y']})

if __name__=='__main__':unittest.main()
