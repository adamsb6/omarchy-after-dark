"""Optional original Drop+Scan+Flower+Poof inline-readiness reproduction."""
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from spock_drop_graph_oracle import fixture
class SpockDropGraphTests(unittest.TestCase):
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires private original media and optional Unicorn')
 def test_original_drop_graph(self):
  self.assertEqual(fixture(os.environ['AD_STAR_TREK_SOURCE']),json.loads((ROOT/'tests/fixtures/spock-drop-graph-source.json').read_text()))
