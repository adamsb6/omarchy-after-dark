"""Optional original-executable text-engine reproduction; media stays private."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
ROOT = Path(__file__).resolve().parents[1]


class OriginalSickbayTextTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Private original Star Trek source and optional Unicorn are required')
    def test_original_wrapper_and_two_whole_diagnostic_layouts(self):
        # Subprocess isolates the deliberately stateful bounded16-bit loader.
        script = '''import sys,json
sys.path.insert(0,sys.argv.pop(1))
import sickbay_text_oracle as oracle
fixture=json.load(open(sys.argv[2]))
for expected in fixture['programs']:
 if expected['field']!='edge':continue
 actual=oracle.program(expected['text'],expected['font'],expected['width'])
 assert [line['text']for line in actual['lines']]==expected['lines']
 assert [[g['time'],g['text'],*g['xy']]for g in actual['glyphs']]==expected['glyphs']
for viewport in [(640,480),(512,384)]:
 actual=oracle.controller(122,viewport)
 expected=next(c for c in fixture['controllers']if c['profile']=='122'and c['viewport']==list(viewport))
 assert actual==expected
print('original edge programs and regular/compact whole diagnosis agree')
'''
        process = subprocess.run([sys.executable, '-c', script, str(ROOT / 'tools'),
                                  os.environ['AD_STAR_TREK_SOURCE'],
                                  str(ROOT / 'tests/fixtures/sickbay-original-text.json')],
                                 cwd=ROOT, capture_output=True, text=True, timeout=90)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)


if __name__ == '__main__':
    unittest.main()
