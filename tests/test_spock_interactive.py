"""Optional original Spock selector interactive/transport guards reproduction with declared stack input."""
import gzip
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from spock_interactive_oracle import fixture

class SpockInteractiveTests(unittest.TestCase):
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires private original media and optional Unicorn')
 def test_original_interactive(self):
  self.assertEqual(fixture(os.environ['AD_STAR_TREK_SOURCE']),json.loads(gzip.decompress((ROOT/'tests/fixtures/spock-interactive-source.json.gz').read_bytes())))
