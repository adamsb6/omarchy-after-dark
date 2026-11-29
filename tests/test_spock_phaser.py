"""Optional independent original Spock phaser component reproduction."""
import gzip
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from spock_phaser_oracle import fixture

class SpockPhaserTests(unittest.TestCase):
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires private original media and optional Unicorn')
 def test_original_phaser(self):
  expected=json.loads(gzip.decompress((ROOT/'tests/fixtures/spock-phaser-source.json.gz').read_bytes()))
  self.assertEqual(fixture(os.environ['AD_STAR_TREK_SOURCE']),expected)
