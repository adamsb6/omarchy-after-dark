"""Compare all Mission6 arithmetic states, not just a visually similar path."""
import hashlib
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
from admission import random_step
from mission_motion import create_motion,set_fast,tick_motion
FIXTURE=json.loads((ROOT/'tests/fixtures/mission-motion-source.json').read_text())
def digest(samples):
    return hashlib.sha256(json.dumps(samples,sort_keys=True,separators=(',',':')).encode()).hexdigest()

class MotionTests(unittest.TestCase):
    def test_all_executed_source_states_and_random_consumption(self):
        count=0
        for case in FIXTURE['cases']:
            config=case['input'];seed=config['seed']
            def draw():
                nonlocal seed
                seed,value=random_step(seed);return value
            state=create_motion(config['bounds'],draw)
            if config['fast']:set_fast(state)
            self.assertEqual({k:v for k,v in state.items() if k!='bounds'},case['initial'])
            samples=[]
            for now in range(0,config['durationMs']+1,config.get('stepMs',20)):
                position=tick_motion(state,now,draw)
                samples.append(dict(time=now,position=position.copy(),
                    state=json.loads(json.dumps({k:v for k,v in state.items() if k!='bounds'})),finalRandom=seed))
            selected={sample['time']:sample for sample in samples}
            for sample in case['selectedSamples']:self.assertEqual(selected[sample['time']],sample)
            self.assertEqual(digest(samples),case['samplesSha256'])
            self.assertEqual(len(samples),case['samplesCount']);count+=len(samples)
        self.assertEqual(count,7212)

    def test_degenerate_area_does_not_divide_by_zero(self):
        state=create_motion([5,7,5,7],lambda:0)
        for now in [0,20,1000]:self.assertEqual(tick_motion(state,now,lambda:0),[5,7])
        self.assertEqual(state['duration'],0)

    def test_optional_original_code_reproduction(self):
        source=Path(os.environ.get('AFTER_DARK_ORIGINAL_MEDIA','/tmp/after-dark-new-media/startrek-expanded'))
        if not importlib.util.find_spec('unicorn') or not (source/'MISSION.AD').exists():
            self.skipTest('Optional Unicorn/original media unavailable')
        with tempfile.TemporaryDirectory() as directory:
            inp=Path(directory)/'input.json';output=Path(directory)/'output.json'
            inp.write_text(json.dumps([case['input'] for case in FIXTURE['cases']]))
            subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_motion.py'),str(source),
                '--input',str(inp),'--output',str(output)],check=True,capture_output=True,timeout=30)
            actual=json.loads(output.read_text())
            self.assertEqual(actual['sourceSha256'],FIXTURE['sourceSha256'])
            for expected,case in zip(FIXTURE['cases'],actual['cases']):
                self.assertEqual(case['initial'],expected['initial'])
                self.assertEqual(digest(case['samples']),expected['samplesSha256'])

if __name__=='__main__':unittest.main()
