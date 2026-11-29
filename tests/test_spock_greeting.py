"""Optional reproduction of original Spock greeting, salute and Nomad contracts."""
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from spock_greeting_oracle import fixture

class SpockGreetingTests(unittest.TestCase):
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires private original media and optional Unicorn')
 def test_original_greeting_salute_nomad(self):
  self.assertEqual(fixture(os.environ['AD_STAR_TREK_SOURCE']),json.loads((ROOT/'tests/fixtures/spock-greeting-source.json').read_text()))
