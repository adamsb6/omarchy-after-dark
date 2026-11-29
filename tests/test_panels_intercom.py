"""Native Intercom pixel goldens and optional original-code/capture reproduction."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from export_panels_intercom import recover


class IntercomOriginalTests(unittest.TestCase):
    def test_complete_native_frames_match_recovered_body_and_switches(self):
        proof=json.loads((ROOT/'tools/startrek-panels-intercom.json').read_text())
        art=ROOT/'all/art/startrek/ship-panels'
        with Image.open(art/'intercom.png') as raw:body=raw.convert('RGB')
        goldens={}
        for mode in [0,1]:
            with Image.open(art/f'intercom-switch-{mode}.png') as raw:switch=raw.convert('RGB')
            image=body.copy();image.paste(switch,(170,165));goldens[mode]=hashlib.sha256(image.tobytes()).hexdigest()
        matches=[row for row in proof['frames'] if row['mode'] is not None]
        self.assertEqual(len(matches),180)
        for row in matches:self.assertEqual(row['pixelsSha256'],goldens[row['mode']])
        self.assertEqual(proof['mismatched'],9)

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Requires private original media and research Unicorn')
    def test_controller_matches_original_code(self):
        with tempfile.TemporaryDirectory() as temporary:
            output=Path(temporary)/'actual.json'
            subprocess.run([sys.executable,str(ROOT/'tools/trace_panels_intercom.py'),
                os.environ['AD_STAR_TREK_SOURCE'],'--output',str(output)],check=True,capture_output=True,timeout=60)
            self.assertEqual(json.loads(output.read_text()),json.loads((ROOT/'tests/fixtures/panels-intercom-controller.json').read_text()))

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_REFERENCE_VM'),'Requires private original Windows capture')
    def test_native_extraction_is_reproducible(self):
        body,switches,_=recover(Path(os.environ['AD_STAR_TREK_REFERENCE_VM']))
        for name,expected in zip(['intercom','intercom-switch-0','intercom-switch-1'],[body,*switches]):
            with Image.open(ROOT/f'all/art/startrek/ship-panels/{name}.png') as actual:
                self.assertEqual(actual.convert('RGB').tobytes(),expected.tobytes())
