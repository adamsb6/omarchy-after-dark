"""Retain independently measured color/mask axes and actual Win3.11 point modes."""
import hashlib
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from read_spock_sampling import read
NATIVE=ROOT.parent/'after-dark-reference-vm/driver-media/spock-palette-probe/native-spock-graphics-rop.bin'


class SpockSamplingTests(unittest.TestCase):
    def test_original_sampling_paths_remain_distinct(self):
        data=json.loads((ROOT/'tools/data/spock-gdi-sampling.json').read_text())
        self.assertEqual(hashlib.sha256((ROOT/data['provenance']['source']).read_bytes()).hexdigest(),data['provenance']['sourceSha256'])
        self.assertEqual(len(data['flower']['frames']),8);self.assertEqual(len(data['horta']['frames']),3)
        first=data['flower']['frames'][0];self.assertEqual(first['color']['x'],[21,43]);self.assertEqual(first['mask']['x'],[0,22])
        for family,sizes in[(data['flower'],[data['flower']['sourceSize']]*8),(data['horta'],data['horta']['sourceSizes'])]:
            for frame,size in zip(family['frames'],sizes):
                for plane in['color','mask']:
                    self.assertEqual(len(frame[plane]['x']),frame['width']);self.assertEqual(len(frame[plane]['y']),frame['height'])
                    self.assertTrue(all(0<=value<size[0]for value in frame[plane]['x']));self.assertTrue(all(0<=value<size[1]for value in frame[plane]['y']))

    def test_native_primitives_and_setpixel_rop2_controls(self):
        data=json.loads((ROOT/'tools/data/spock-gdi-sampling.json').read_text());cases=data['primitives']
        for context in['screen8','memory8']:
            group=[p for p in cases if p['context']==context];self.assertEqual(len(group),12)
            self.assertEqual([sum(p['ink'])for p in group],[20,7,7,7,7,0,1,1,1,1,0,1])
            self.assertEqual(group[11]['rop2'],10);self.assertEqual(group[6]['returnedRGB'],0)
        self.assertEqual([p['ink']for p in cases[:12]],[p['ink']for p in cases[12:]])

    @unittest.skipUnless(NATIVE.is_file(),'Private native Spock sampling capture unavailable')
    def test_direct_getpixel_decoder_reproduces_native_maps(self):
        proof=json.loads((ROOT/'tools/data/spock-gdi-sampling.json').read_text());native=read(NATIVE)
        self.assertEqual(native['binarySha256'],proof['provenance']['nativeBinarySha256']);self.assertEqual(native['records'],200);self.assertEqual(native['getPixelCalls'],11760)
        for row in native['maps']:
            expected=proof['flower']['frames'][row['frame']]if row['actor']==0 else proof['horta']['frames'][row['actor']-1]
            self.assertEqual({k:row[k]for k in['x','y']},expected['mask'if row['mask']else'color'])


if __name__=='__main__':unittest.main()
