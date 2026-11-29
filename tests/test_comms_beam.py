"""Source-executed Beam arithmetic/palettes and a scoped font-stencil proof."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from compare_comms_beam import qualify


class BeamRasterTests(unittest.TestCase):
    def test_source_palette_texture_and_original_font_composition(self):
        pose=json.loads((ROOT/'tests/fixtures/comms-beam-page.json').read_text())['rasterProof']
        self.assertEqual(qualify(pose),json.loads((ROOT/'docs/star-trek-comms-beam.json').read_text())['sourceRaster'])


@unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE')and importlib.util.find_spec('unicorn'),
                     'Requires supplied originals and optional research Unicorn')
class BeamOriginalTests(unittest.TestCase):
    def run_original(self,path,*arguments):
        subprocess.run([sys.executable,str(ROOT/'tools/comms_beam_oracle.py'),os.environ['AD_STAR_TREK_SOURCE'],
                        '--output',str(path),*arguments],check=True,capture_output=True,timeout=180)
        return json.loads(path.read_text())

    def test_guarded_blocks_and_instruction_hooks_match_original_arithmetic(self):
        expected=json.loads((ROOT/'tests/fixtures/comms-beam-arithmetic.json').read_text())
        with tempfile.TemporaryDirectory()as tmp:
            for hooks in ['instruction','block']:
                with self.subTest(hooks=hooks):
                    self.assertEqual(self.run_original(Path(tmp)/'trace.json','--beam-mode','arithmetic','--beam-hooks',hooks),expected)

    def test_complete_original_palette_callbacks(self):
        expected=json.loads((ROOT/'tests/fixtures/comms-beam-palette.json').read_text())
        with tempfile.TemporaryDirectory()as tmp:
            self.assertEqual(self.run_original(Path(tmp)/'trace.json','--beam-mode','palette'),expected)

    def test_both_original_fonts_and_complete_page_lifecycles(self):
        with tempfile.TemporaryDirectory()as tmp:
            for name in ['comms-beam-page.json','comms-beam-page10.json']:
                expected=json.loads((ROOT/'tests/fixtures'/name).read_text())
                with self.subTest(style=expected['style']):
                    self.assertEqual(self.run_original(Path(tmp)/'trace.json','--style',expected['style'],
                        '--message',expected['message'],'--ticks',str(len(expected['frames'])),'--step',str(expected['step'])),expected)


if __name__=='__main__':unittest.main()
