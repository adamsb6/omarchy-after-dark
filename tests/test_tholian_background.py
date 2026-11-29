"""Optional reproduction of the original Tholian background scene logic."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]

class TholianBackgroundOriginalTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Requires private original media and research Unicorn')
    def test_original_stars_blinks_and_cache_requests(self):
        with tempfile.TemporaryDirectory() as temporary:
            output=Path(temporary)/'actual.json'
            result=subprocess.run([sys.executable,str(ROOT/'tools/trace_tholian_background.py'),os.environ['AD_STAR_TREK_SOURCE'],
                                   '--output',str(output)],capture_output=True,text=True,timeout=60)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(output.read_text()),json.loads((ROOT/'tests/fixtures/tholian-background-source.json').read_text()))
