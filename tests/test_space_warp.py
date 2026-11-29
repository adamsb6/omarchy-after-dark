"""Original media must reproduce native Warp banks and exact Win16 probe inputs."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from adspace_warp import attach_space_warp
from prepare_space_zoom_probe import prepare
SOURCE=Path(os.environ.get('AFTER_DARK_ORIGINAL_MEDIA','/tmp/after-dark-new-media/startrek-expanded'))


@unittest.skipUnless((SOURCE/'SPACE.AD').is_file(),'Private original Star Trek media unavailable')
class WarpImporterTests(unittest.TestCase):
    def test_reproduce_native_color_and_mask_banks(self):
        data=json.loads((ROOT/'all/art/startrek/space/index.json').read_text())
        expected=data['spaceSource']['ships']['warpRaster']
        attach_space_warp(SOURCE,data)
        self.assertEqual(data['spaceSource']['ships']['warpRaster'],expected)

    def test_reproduce_native_probe_input_bytes(self):
        proof=json.loads((ROOT/'docs/star-trek-space-warp.json').read_text())
        with tempfile.TemporaryDirectory()as directory:
            self.assertEqual(prepare(SOURCE,Path(directory),warp=True),proof['probeInputs'])


if __name__=='__main__':unittest.main()
