"""Optional original-code phase probe; never opens a Windows/host API bridge."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path('/tmp/after-dark-new-media/startrek-expanded')


@unittest.skipUnless(importlib.util.find_spec('unicorn') and (SOURCE/'SPOCK.AD').exists(),
                     'Optional Unicorn package and user-owned original media are required')
class OriginalSpockControllerTests(unittest.TestCase):
    def test_all_five_original_lyre_phrase_rows(self):
        source=json.loads((ROOT/'all/art/startrek/spock/index.json').read_text())['actorData']
        with tempfile.TemporaryDirectory() as tmp:
            for row in range(5):
                path=Path(tmp)/f'row-{row}.json'
                subprocess.run([sys.executable,str(ROOT/'tools/trace_spock_controller.py'),str(SOURCE),
                    '--phrase-row',str(row),'--output',str(path)],check=True,capture_output=True,timeout=15)
                trace=json.loads(path.read_text())
                sounds=[event for event in trace['events'] if event['kind']=='sound']
                expected=[]
                for slot in source['lyrePhrases'][row]:
                    if slot<0:break
                    expected.append(source['lyreSounds']['cues'][slot])
                self.assertEqual([event['args'][2] for event in sounds],expected)
                self.assertEqual(sounds[0]['time'],1620,'Nine175ms steps quantize to180ms at the declared10ms test clock')
                self.assertLess(trace['durationMilliseconds'],25000)
                poses=[event['args'][0] for event in trace['events'] if event['kind']=='pose']
                self.assertEqual(poses[:7],[0,5,9,10,11,10,9])
                self.assertEqual(poses[-7:],[9,10,11,10,9,5,0])


if __name__=='__main__':unittest.main()
