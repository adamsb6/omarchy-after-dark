"""Optional original Sprite saved-copy geometry and flag reproduction."""
import json
import os
from pathlib import Path
import sys
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from spock_saved_copy_oracle import fixture


class SpockSavedCopyTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'), 'Requires private original media and optional Unicorn')
    def test_original_saved_copy(self):
        self.assertEqual(fixture(os.environ['AD_STAR_TREK_SOURCE']),
                         json.loads((ROOT / 'tests/fixtures/spock-saved-copy-source.json').read_text()))
