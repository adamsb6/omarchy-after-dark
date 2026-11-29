"""Optional original graphics saved-storage layout reproduction with declared stack input."""
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from spock_graphics_layout_oracle import fixture,metadata

class SpockGraphicsLayoutTests(unittest.TestCase):
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires private original media and optional Unicorn')
 def test_original_graphics_layout(self):
  proof=fixture(os.environ['AD_STAR_TREK_SOURCE'])
  self.assertEqual(proof,json.loads((ROOT/'tests/fixtures/spock-graphics-layout-source.json').read_text()))
  self.assertEqual(metadata(proof),json.loads((ROOT/'tools/data/spock-graphics-layout.json').read_text()))
