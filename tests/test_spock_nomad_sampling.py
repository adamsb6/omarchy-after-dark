"""Binary coordinate controls, including complete unscaled identity."""
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from read_spock_sampling import read

class NomadSampling(unittest.TestCase):
    def test_pinned_binary_probe(self):
        data=json.loads((ROOT/'tools/data/spock-nomad-cache-sampling.json').read_text())
        self.assertEqual(data['encoding']['colorValues'],[0,15])
        self.assertEqual(data['color']['y'],list(range(0,208,2)))
        self.assertEqual(hashlib.sha256((ROOT/data['provenance']['source']).read_bytes()).hexdigest(),data['provenance']['sourceSha256'])

    @unittest.skipUnless(os.environ.get('AFTER_DARK_SPOCK_NOMAD_SAMPLING'),'private binary-coordinate native capture')
    def test_every_native_bitplane_and_identity(self):
        native=read(os.environ['AFTER_DARK_SPOCK_NOMAD_SAMPLING'],frame_counts=(1,1,1,1),mask_planes=8,
                    depths=(1,8),primitive_actor_start=4,color_planes=8,color_bits=1,color_scale=255)
        data=json.loads((ROOT/'tools/data/spock-nomad-cache-sampling.json').read_text())
        self.assertEqual(native['binarySha256'],data['provenance']['nativeBinarySha256'])
        for row in native['maps']:
            if row['actor']>=2:
                self.assertEqual(row['x'],list(range(54)))
                self.assertEqual(row['y'],list(range(208)))
            else:
                self.assertEqual({k:row[k]for k in['x','y']},data['mask'if row['mask']else'color'])

if __name__=='__main__':unittest.main()
