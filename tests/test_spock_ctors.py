"""Optional independent original Spock constructor reproduction."""
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from spock_ctor_oracle import fixture
from spock_allocation_oracle import fixture as allocation_fixture

class SpockConstructorTests(unittest.TestCase):
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires private original media and optional Unicorn')
 def test_original_constructors(self):
  expected=json.loads((ROOT/'tests/fixtures/spock-ctors-source.json').read_text())
  self.assertEqual(fixture(os.environ['AD_STAR_TREK_SOURCE']),expected)

 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires private original media and optional Unicorn')
 def test_original_allocator_contract(self):
  expected=json.loads((ROOT/'tests/fixtures/spock-allocation-source.json').read_text())
  self.assertEqual(allocation_fixture(os.environ['AD_STAR_TREK_SOURCE']),expected)
  self.assertTrue(all(row['zeroed'] and row['events'][0][1] == 66 for row in expected['rows']))
