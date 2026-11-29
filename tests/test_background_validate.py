"""Optional original AD_MOD dirty scheduler and sprite setter execution."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path(os.environ.get('AD_STAR_TREK_SOURCE','/tmp/after-dark-new-media/startrek-expanded'))


@unittest.skipUnless(importlib.util.find_spec('unicorn') and (SOURCE/'AD_MOD.DLL').exists(),
                     'Optional original1992 media/Unicorn unavailable')
class BackgroundValidateOracleTests(unittest.TestCase):
    def test_original_dirty_merge_commit_and_virtual_dispatch(self):
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'result.json'
            result=subprocess.run([sys.executable,str(ROOT/'tools/background_validate_oracle.py'),
                                   str(SOURCE/'AD_MOD.DLL'),'--output',str(output)],
                                  capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            actual=json.loads(output.read_text())
        expected=json.loads((ROOT/'tests/fixtures/background-validate-source.json').read_text())
        self.assertEqual(actual,expected)
        self.assertEqual(len(actual['cases']),1517)


if __name__=='__main__':unittest.main()
