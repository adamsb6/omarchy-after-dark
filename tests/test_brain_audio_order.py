"""Optional complete original Brain audio-order fixture reproduction."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]


class BrainOriginalAudioOrderTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE')and importlib.util.find_spec('unicorn'),
                         'Requires private original Star Trek media and optional Unicorn')
    def test_full_original_frame_call_order(self):
        with tempfile.TemporaryDirectory()as temporary:
            output=Path(temporary)/'order.json'
            result=subprocess.run([sys.executable,str(ROOT/'tools/trace_brain_audio_order.py'),
                os.environ['AD_STAR_TREK_SOURCE'],str(output)],capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(json.loads(output.read_text()),json.loads((ROOT/'tests/fixtures/startrek-brain-audio-order.json').read_text()))


if __name__=='__main__':unittest.main()
