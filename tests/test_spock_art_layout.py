"""Original art-selection and nested bank-layout source regeneration."""
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from spock_art_selector_oracle import fixture as selection_fixture
from spock_bank_layout_oracle import fixture as layout_fixture,metadata


class SpockArtLayoutTests(unittest.TestCase):
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires original media and optional Unicorn')
 def test_original_art_selection(self):
  self.assertEqual(selection_fixture(os.environ['AD_STAR_TREK_SOURCE']),json.loads((ROOT/'tests/fixtures/spock-art-selector-source.json').read_text()))
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires original media and optional Unicorn')
 def test_original_nested_bank_layout(self):
  proof=layout_fixture(os.environ['AD_STAR_TREK_SOURCE'])
  self.assertEqual(proof,json.loads((ROOT/'tests/fixtures/spock-bank-layout-source.json').read_text()))
  self.assertEqual(metadata(proof),json.loads((ROOT/'tools/data/spock-native-bank-layout.json').read_text()))
