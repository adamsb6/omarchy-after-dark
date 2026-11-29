"""Optional independent original-code/native-frame checks for the Shuttle port."""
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
from export_panels_shuttle import recover
from compare_panels_shuttle_guest import compare


class ShuttleOriginalTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Requires private original media and research Unicorn')
    def test_controller_matches_original_code(self):
        with tempfile.TemporaryDirectory() as temporary:
            output=Path(temporary)/'actual.json'
            subprocess.run([sys.executable,str(ROOT/'tools/trace_panels_shuttle.py'),
                os.environ['AD_STAR_TREK_SOURCE'],'--output',str(output)],check=True,capture_output=True,timeout=60)
            self.assertEqual(json.loads(output.read_text()),json.loads((ROOT/'tests/fixtures/panels-shuttle-controller.json').read_text()))

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_REFERENCE_VM'),'Requires private original Windows capture')
    def test_art_and_ray_masks_match_native_capture(self):
        reference=Path(os.environ['AD_STAR_TREK_REFERENCE_VM'])
        self.assertEqual(compare(reference),json.loads((ROOT/'tests/fixtures/panels-shuttle-rays.json').read_text()))
        image,sources,transient=recover(reference)
        with Image.open(ROOT/'all/art/startrek/ship-panels/shuttle.png') as actual:
            self.assertEqual(actual.convert('RGB').tobytes(),image.tobytes())
        self.assertEqual(len(sources),61);self.assertEqual(len(transient),15)
