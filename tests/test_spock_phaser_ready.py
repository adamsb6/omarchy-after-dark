"""Optional original phaser-position admission predicate reproduction."""
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from spock_phaser_ready_oracle import fixture
class SpockPhaserReadyTests(unittest.TestCase):
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires private original media and optional Unicorn')
 def test_original_phaser_position(self):
  self.assertEqual(fixture(os.environ['AD_STAR_TREK_SOURCE']),json.loads((ROOT/'tests/fixtures/spock-phaser-ready-source.json').read_text()))
