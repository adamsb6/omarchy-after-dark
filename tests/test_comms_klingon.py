"""Independent pinned-original checks for the Communications Klingon port."""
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


@unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE')and importlib.util.find_spec('unicorn'),
                     'Requires supplied originals and optional research Unicorn')
class KlingonOriginalTests(unittest.TestCase):
    def test_original_signed_character_hash_loop(self):
        expected=json.loads((ROOT/'tools/startrek-comms-klingon.json').read_text())
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'hash.json'
            subprocess.run([sys.executable,str(ROOT/'tools/comms_hash_oracle.py'),
                            os.environ['AD_STAR_TREK_SOURCE'],'--output',str(path)],
                           check=True,capture_output=True,timeout=15)
            self.assertEqual(json.loads(path.read_text()),expected)

    def test_original_klingon_extended_replays(self):
        with tempfile.TemporaryDirectory()as tmp:
            for case in json.loads((ROOT/'tests/fixtures/comms-klingon-replays.json').read_text()):
                with self.subTest(name=case['name']):
                    path=Path(tmp)/'trace.json'
                    subprocess.run([sys.executable,str(ROOT/'tools/comms_text_oracle.py'),
                        os.environ['AD_STAR_TREK_SOURCE'],'--style','klingon30','--output',str(path),
                        '--ticks',str(case['ticks']),'--step',str(case['step']),'--seed',str(case['seed']),
                        '--width',str(case['width']),'--height',str(case['height']),'--message',case['message']],
                        check=True,capture_output=True,timeout=30)
                    data=json.loads(path.read_text());digest=hashlib.sha256()
                    self.assertEqual(data['bounds'],case['bounds']);self.assertEqual(data['blank'],case['blank']);self.assertEqual(data['cue'],case['cue'])
                    for frame in data['frames']:
                        digest.update((json.dumps(frame,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode())
                    self.assertEqual(digest.hexdigest(),case['traceSHA256'])


if __name__=='__main__':unittest.main()
