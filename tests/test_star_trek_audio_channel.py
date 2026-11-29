"""Original MME/Windows channel proofs; optional binaries remain private."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/'tests/fixtures/star-trek-audio-channel.json'


class StarTrekOriginalChannelTests(unittest.TestCase):
    def test_original_driver_requests_replacement_and_resets_unfinished_wave(self):
        proof=json.loads(FIXTURE.read_text())
        for case in proof['driverCases']:
            calls=case['sndPlaySoundCalls']
            if calls:
                self.assertEqual(len(calls),1)
                self.assertIn(calls[0][0],(6,7,15))
                self.assertEqual(calls[0][0]&16,0,'Original MME does not request NOSTOP')
            else:self.assertEqual(case['result'],0)
        for case in proof['windowsCases']:
            self.assertEqual('waveOutReset'in case['events'],case['active']and not case['done'])
            self.assertEqual(case['waveHandle'],0)
            if case['active']:
                self.assertIn('waveOutClose',case['events'])
                if not case['done']:self.assertEqual(case['events'][0],'waveOutReset')

    def reproduce(self,mmsystem=None):
        with tempfile.TemporaryDirectory()as temporary:
            output=Path(temporary)/'channel.json'
            command=[sys.executable,str(ROOT/'tools/trace_star_trek_audio_channel.py'),
                     os.environ['AD_STAR_TREK_SOURCE'],'--output',str(output)]
            if mmsystem:command+=['--mmsystem',mmsystem]
            result=subprocess.run(command,capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            return json.loads(output.read_text())

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE')and importlib.util.find_spec('unicorn'),
                         'Requires private original Star Trek media and optional Unicorn')
    def test_original_driver_flag_execution(self):
        expected=json.loads(FIXTURE.read_text())
        actual=self.reproduce()
        for key in actual:self.assertEqual(actual[key],expected[key])

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE')and os.getenv('AD_STAR_TREK_MMSYSTEM')and importlib.util.find_spec('unicorn'),
                         'Requires private original driver, Windows3.11 DLL and optional Unicorn')
    def test_original_windows_replacement_execution(self):
        self.assertEqual(self.reproduce(os.environ['AD_STAR_TREK_MMSYSTEM']),json.loads(FIXTURE.read_text()))


if __name__=='__main__':unittest.main()
