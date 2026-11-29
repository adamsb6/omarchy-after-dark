"""Reproduce original bounded Spock motion and the independently read sine table."""
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from adspock import spock_source_data
from spock_path_oracle import fixture

class SpockPathTests(unittest.TestCase):
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires private original media and optional Unicorn')
 def test_original_paths(self):
  expected=json.loads((ROOT/'tests/fixtures/spock-path-source.json').read_text())
  self.assertEqual(fixture(os.environ['AD_STAR_TREK_SOURCE']),expected)
  shipped=json.loads((ROOT/'all/art/startrek/spock/index.json').read_text())['spockSource']
  self.assertEqual(spock_source_data(os.environ['AD_STAR_TREK_SOURCE']),shipped)
