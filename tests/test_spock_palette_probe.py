"""Preserve the independently executed probe source/input identities and scope."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from prepare_spock_palette_probe import prepare
SOURCE=Path(os.environ.get('AFTER_DARK_ORIGINAL_MEDIA','/tmp/after-dark-new-media/startrek-expanded'))


class SpockPaletteProbeTests(unittest.TestCase):
    def test_executed_sources_and_explicit_scope(self):
        proof=json.loads((ROOT/'docs/star-trek-spock-native-palette.json').read_text())
        for mode in ['sample','grid']:
            record=proof['tools'][mode];self.assertEqual(hashlib.sha256((ROOT/record['source']).read_bytes()).hexdigest(),record['sha256'])
        self.assertEqual(proof['evidence']['samples'],2194);self.assertEqual(proof['evidence']['gridInputs'],75520)
        self.assertEqual(proof['evidence']['actualCanvasNearestMismatches'],0)
        self.assertEqual(len(proof['tables']['reservedCanonicalDifferentIndices']),18)

    @unittest.skipUnless((SOURCE/'SPOCK.AD').is_file(),'Private original Star Trek media unavailable')
    def test_native_color_inputs_reproduce_exactly(self):
        proof=json.loads((ROOT/'docs/star-trek-spock-native-palette.json').read_text())
        with tempfile.TemporaryDirectory()as temporary:
            for grid,mode,count in[(False,'sample',2194),(True,'grid',2140)]:
                result=prepare(SOURCE,Path(temporary)/'COLORS.BIN',grid)
                self.assertEqual(result['samples'],count);self.assertEqual(result['sha256'],proof['tools'][mode]['inputSha256'])


if __name__=='__main__':unittest.main()
