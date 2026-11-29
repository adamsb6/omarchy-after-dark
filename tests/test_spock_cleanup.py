"""Optional original cleanup order/suppression instruction reproduction."""
import json,os,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from spock_cleanup_oracle import fixture
class SpockCleanupTests(unittest.TestCase):
 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires original media and optional Unicorn')
 def test_original_cleanup(self):
  self.assertEqual(fixture(os.environ['AD_STAR_TREK_SOURCE']),json.loads((ROOT/'tests/fixtures/spock-cleanup-source.json').read_text()))
