"""Independent native source truth and every finite random-pattern target pixel."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from read_spock_sampling_random import read

class RandomSampling(unittest.TestCase):
    def test_full_native_generated_pattern(self):
        data=json.loads(gzip.decompress((ROOT/'tools/data/spock-sampling-random.json.gz').read_bytes()))
        padded=json.loads((ROOT/'tools/data/spock-padded-cache-sampling.json').read_text())
        nomad=json.loads((ROOT/'tools/data/spock-nomad-cache-sampling.json').read_text())
        self.assertEqual(hashlib.sha256((ROOT/data['provenance']['source']).read_bytes()).hexdigest(),data['provenance']['sourceSha256'])
        truth={};total=0;sourceCount=0
        for row in data['rows']:
            actor,mask=row['actor'],row['mask']
            if row['stage']==0:
                truth[actor,mask]=row
                seed=row['seed']
                expected=[]
                for _ in row['pixels']:
                    seed=(seed*25173+13849)&65535
                    value=(seed>>15)*255 if mask else(seed>>12)*17
                    expected.append(value*0x010101)
                self.assertEqual(row['pixels'],expected,'Unscaled native source truth preserves every generated input value')
                sourceCount+=len(expected)
                continue
            source=truth[actor,mask]
            mapping=nomad if actor==0 else padded['flower']['frames'][row['frame']]if actor==1 else padded['horta']['frames'][actor-2]
            axes=mapping['mask'if mask else'color']
            expected=[source['pixels'][y*source['width']+x]for y in axes['y']for x in axes['x']]
            self.assertEqual(row['pixels'],expected,f'native actor{actor}/mask{mask}/frame{row["frame"]}')
            total+=len(expected)
        self.assertEqual(total,51168)
        self.assertEqual(sourceCount+total,85824)

    @unittest.skipUnless(os.environ.get('AFTER_DARK_SPOCK_RANDOM_SAMPLING'),'private raw native random-pattern result')
    def test_original_native_binary(self):
        actual=read(os.environ['AFTER_DARK_SPOCK_RANDOM_SAMPLING'])
        data=json.loads(gzip.decompress((ROOT/'tools/data/spock-sampling-random.json.gz').read_bytes()))
        self.assertEqual(actual['nativeBinarySha256'],data['nativeBinarySha256'])
        self.assertEqual(actual['rows'],data['rows'])

if __name__=='__main__':unittest.main()
