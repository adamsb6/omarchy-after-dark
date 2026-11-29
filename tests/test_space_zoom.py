"""Reproduce cached banks and native-probe inputs from the original media."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from adspace_zoom import attach_space_zoom
from prepare_space_zoom_probe import prepare
SOURCE=Path(os.environ.get('AFTER_DARK_ORIGINAL_MEDIA','/tmp/after-dark-new-media/startrek-expanded'))


@unittest.skipUnless((SOURCE/'SPACE.AD').is_file(),'Private original Star Trek media unavailable')
class SpaceZoomImporterTests(unittest.TestCase):
    def test_original_media_reproduces_every_native_bank(self):
        data=json.loads((ROOT/'all/art/startrek/space/index.json').read_text())
        expected=data['spaceSource']['ships']['zoomRaster']
        attach_space_zoom(SOURCE,data)
        self.assertEqual(data['spaceSource']['ships']['zoomRaster'],expected)

    def test_native_probe_inputs_reproduce_qualified_bytes(self):
        proof=json.loads((ROOT/'docs/star-trek-space-zoom.json').read_text())
        with tempfile.TemporaryDirectory()as directory:
            self.assertEqual(prepare(SOURCE,Path(directory)),proof['probeInputs'])


if __name__=='__main__':unittest.main()
