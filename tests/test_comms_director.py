"""Bounded original COMMS3 chooser/constructor/control-flow qualification."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
FIXTURES=ROOT/'tests/fixtures'


class DirectorMetadataTests(unittest.TestCase):
    def test_importer_and_production_share_pinned_director_metadata(self):
        expected=json.loads((ROOT/'tools/startrek-comms-director.json').read_text())
        actual=json.loads((ROOT/'all/art/startrek/communications/index.json').read_text())
        self.assertEqual(actual['commsSource']['director'],expected['director'])
        self.assertEqual(expected['director']['styles'],['Random','Subspace 10','Subspace 24','Zap Klingon 30','Hortavetica 22','Beam 10','Beam 24'])
        self.assertEqual(expected['director']['familyWeights'],{'subspace':40,'beam':30,'horta':20,'klingon':10})
        for name in ['selection','restart']:
            self.assertEqual(json.loads((FIXTURES/f'comms-director-{name}.json').read_text())['sourceHashes'],expected['sourceHashes'])
        fixtures=json.loads((FIXTURES/'comms-director-bootstrap.json').read_text())['cases']
        self.assertEqual(sum(len(case['frames']) for case in fixtures),450)
        self.assertEqual({case['style']for case in fixtures},{1,2,3,4,5,6})
        for case in fixtures:self.assertEqual(case['sourceHashes'],expected['sourceHashes'])


@unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE')and importlib.util.find_spec('unicorn'),
                     'Requires supplied originals and optional research Unicorn')
class DirectorOriginalTests(unittest.TestCase):
    def original(self,*args):
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'trace.json'
            subprocess.run([sys.executable,str(ROOT/'tools/comms_director_oracle.py'),os.environ['AD_STAR_TREK_SOURCE'],
                            '--output',str(path),*args],check=True,capture_output=True,timeout=180)
            return json.loads(path.read_text())

    def test_original_weighted_styles_messages_and_hook_parity(self):
        expected=json.loads((FIXTURES/'comms-director-selection.json').read_text())
        for hooks in ['instruction','block']:
            with self.subTest(hooks=hooks):
                self.assertEqual(self.original('--director-mode','selection','--message',expected['custom'],'--beam-hooks',hooks),expected)

    def test_original_strict_restart_latch_including_clock_wrap(self):
        expected=json.loads((FIXTURES/'comms-director-restart.json').read_text())
        self.assertEqual(self.original('--director-mode','restart'),expected)

    def test_coupled_original_constructor_blank_and_frames(self):
        for expected in json.loads((FIXTURES/'comms-director-bootstrap.json').read_text())['cases']:
            expected=dict(expected);name=expected.pop('name')
            with self.subTest(case=name):
                actual=self.original('--director-mode','bootstrap','--style-control',str(expected['styleControl']),
                    '--message-control',str(expected['messageControl']),'--message',expected['custom'],
                    '--seed',str(expected['seedTick']),'--width',str(expected['size'][0]),'--height',str(expected['size'][1]),
                    '--step',str(expected['step']),'--ticks',str(len(expected['frames'])))
                self.assertEqual(actual,expected)


if __name__=='__main__':unittest.main()
