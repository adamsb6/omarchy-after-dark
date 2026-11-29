"""Optional original Spock communicator-state reproduction."""
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from spock_communicator_oracle import fixture

class SpockCommunicatorTests(unittest.TestCase):
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires private original media and optional Unicorn')
 def test_original_communicator(self):
  expected=json.loads((ROOT/'tests/fixtures/spock-communicator-source.json').read_text())
  self.assertEqual(fixture(os.environ['AD_STAR_TREK_SOURCE']),expected)
