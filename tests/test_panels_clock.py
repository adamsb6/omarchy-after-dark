"""Native clock pixel goldens and optional original-code/capture reproduction."""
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
from export_panels_clock import recover


class ClockOriginalTests(unittest.TestCase):
    def test_six_hundred_native_wheel_pixel_regions(self):
        proof=json.loads((ROOT/'tools/startrek-panels-clock.json').read_text())
        banks=[]
        for i in range(6):
            with Image.open(ROOT/f'all/art/startrek/ship-panels/clock-wheel-{i}.png') as raw:
                banks.append(raw.convert('RGB'))
        self.assertEqual(len(proof['wheelPixels']),600)
        self.assertEqual(proof['incompleteWheelSamples'],[])
        for sample in proof['wheelPixels']:
            for top in sample['tops']:
                pixels=banks[sample['wheel']].crop((0,80-top,11,98-top)).tobytes()
                self.assertEqual(hashlib.sha256(pixels).hexdigest(),sample['sha256'])

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Requires private original media and research Unicorn')
    def test_controller_matches_original_code(self):
        with tempfile.TemporaryDirectory() as temporary:
            output=Path(temporary)/'actual.json'
            subprocess.run([sys.executable,str(ROOT/'tools/trace_panels_clock.py'),
                os.environ['AD_STAR_TREK_SOURCE'],'--output',str(output)],check=True,capture_output=True,timeout=60)
            self.assertEqual(json.loads(output.read_text()),json.loads((ROOT/'tests/fixtures/panels-clock-controller.json').read_text()))

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_REFERENCE_VM'),'Requires private original Windows capture')
    def test_body_lamps_and_wheels_reproduce_native_extraction(self):
        body,lamps,banks,_=recover(Path(os.environ['AD_STAR_TREK_REFERENCE_VM']))
        names=['chronometer','clock-lamp-1','clock-lamp-2',*[f'clock-wheel-{i}' for i in range(6)]]
        for name,expected in zip(names,[body,*lamps,*banks]):
            with Image.open(ROOT/f'all/art/startrek/ship-panels/{name}.png') as actual:
                self.assertEqual(actual.convert('RGB').tobytes(),expected.tobytes())
