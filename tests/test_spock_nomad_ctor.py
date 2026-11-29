"""Optional original Nomad/nested Scan constructor reproduction with declared stack input."""
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from spock_nomad_ctor_oracle import fixture

class SpockNomadCtorTests(unittest.TestCase):
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires private original media and optional Unicorn')
 def test_original_nomad_ctor(self):
  self.assertEqual(fixture(os.environ['AD_STAR_TREK_SOURCE']),json.loads((ROOT/'tests/fixtures/spock-nomad-ctor-source.json').read_text()))
