"""Original Melt command geometry is distinct from unqualified GDI mask pixels."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from mission_melt import gray_rect,gray_shade,mask_commands
FIXTURE=json.loads((ROOT/'tests/fixtures/mission-melt-source.json').read_text())

class MissionMeltTests(unittest.TestCase):
    def test_all_original_gray_outputs(self):
        count=0
        for case in FIXTURE['grayCases']:
            actual=[gray_shade(case['level'],case['resolution'],i)
                    for i in range(case['resolution'])]
            self.assertEqual(actual,case['shades'])
            count+=len(actual)
        self.assertEqual(count,620)

    def test_complete_original_mask_commands(self):
        count=0
        for case in FIXTURE['cases']:
            actual=mask_commands(case['rect'],case['level'],case['resolution'],case['seed'])
            self.assertEqual(actual['operations'],case['operations'])
            self.assertEqual(actual['finalRandom'],case['finalRandom'])
            count+=len(actual['operations'])
        self.assertEqual(count,670)

    def test_viewport_compensation_and_brush_phase(self):
        result=mask_commands([23,-7,261,43],32768,8,1)
        for index,op in zip(range(7,-1,-1),result['operations'][1:]):
            device=[v+op['origin'][i%2] for i,v in enumerate(op['rect'])]
            self.assertEqual(device,gray_rect([23,-7,261,43],8,index))
        self.assertEqual(result['operations'][1]['origin'],[26,2])
        self.assertEqual(result['operations'][2]['origin'],[38,2])
        self.assertEqual(gray_shade(0,8,0),0)
        self.assertEqual(gray_shade(65535,8,7),65535)

    def test_invalid_bounds_and_singular_resolution_rejected(self):
        for rect in [[0,0,0,10],[10,0,0,10],[0,0,40000,10]]:
            with self.assertRaises(ValueError):mask_commands(rect,1000,8)
        for res in [0,1,32768]:
            with self.assertRaises(ValueError):gray_shade(0,res,0)
        for level in [-1,65536]:
            with self.assertRaises(ValueError):gray_shade(level,8,0)

    def test_optional_original_code_reproduction(self):
        source=Path(os.environ.get('AFTER_DARK_ORIGINAL_MEDIA','/tmp/after-dark-new-media/startrek-expanded'))
        if not importlib.util.find_spec('unicorn') or not (source/'AD_MOD.DLL').exists():
            self.skipTest('Optional Unicorn/original1992 source unavailable')
        with tempfile.TemporaryDirectory() as directory:
            input_path=Path(directory)/'input.json';output=Path(directory)/'output.json'
            input_path.write_text(json.dumps([{k:c[k] for k in ('rect','level','resolution','seed')}
                                             for c in FIXTURE['cases']]))
            result=subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_melt.py'),str(source),
                            '--input',str(input_path),'--output',str(output)],check=False,
                           capture_output=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
            reproduced=json.loads(output.read_text())
            self.assertEqual(reproduced['sourceSha256'],FIXTURE['sourceSha256'])
            self.assertEqual(reproduced['cases'],FIXTURE['cases'])

if __name__=='__main__':unittest.main()
