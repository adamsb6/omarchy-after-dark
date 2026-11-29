"""Optional original Flower/Poof constructor and GDI-request reproduction."""
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from spock_effects_oracle import fixture
class SpockEffectsTests(unittest.TestCase):
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires private original media and optional Unicorn')
 def test_original_effects(self):
  self.assertEqual(fixture(os.environ['AD_STAR_TREK_SOURCE']),json.loads((ROOT/'tests/fixtures/spock-effects-source.json').read_text()))
