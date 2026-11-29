"""Full native M-5 pixel goldens and optional original-code/capture reproduction."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from export_panels_m5 import recover


class M5OriginalTests(unittest.TestCase):
    def test_production_painter_matches_230_entire_native_frames(self):
        frames=json.loads(subprocess.check_output(['node',str(ROOT/'tests/startrek-panels-m5.mjs'),'--paint-native'],text=True))
        self.assertEqual(len(frames),230)
        folder=ROOT/'all/art/startrek/ship-panels'
        assets={path.stem:Image.open(path).convert('RGB')for path in folder.glob('m5*.png')}
        for frame in frames:
            image=Image.new('RGB',(490,185));draw=ImageDraw.Draw(image)
            for command in frame['commands']:
                if 'image'in command:image.paste(assets[command['image']],(command['x'],command['y']))
                else:
                    x,y,w,h=command['rect']
                    if w>0 and h>0:draw.rectangle((x,y,x+w-1,y+h-1),fill=command['colour'])
            self.assertEqual(hashlib.sha256(image.tobytes()).hexdigest(),frame['expected'],frame['frame'])

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Requires private original media and research Unicorn')
    def test_controller_matches_original_code(self):
        with tempfile.TemporaryDirectory() as temporary:
            output=Path(temporary)/'actual.json'
            subprocess.run([sys.executable,str(ROOT/'tools/trace_panels_m5.py'),
                os.environ['AD_STAR_TREK_SOURCE'],'--output',str(output)],check=True,capture_output=True,timeout=60)
            self.assertEqual(json.loads(output.read_text()),json.loads((ROOT/'tests/fixtures/panels-m5-controller.json').read_text()))

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_REFERENCE_VM'),'Requires private original Windows capture')
    def test_native_extraction_is_reproducible(self):
        body,banks,proof=recover(Path(os.environ['AD_STAR_TREK_REFERENCE_VM']),ROOT/'tests/fixtures/panels-m5-controller.json')
        folder=ROOT/'all/art/startrek/ship-panels'
        for key,image in [('m5',body),*banks.items()]:
            with Image.open(folder/(key+'.png'))as actual:self.assertEqual(actual.convert('RGB').tobytes(),image.tobytes())
        expected=json.loads((ROOT/'tools/startrek-panels-m5.json').read_text());expected.pop('assets')
        self.assertEqual(json.loads(json.dumps(proof)),expected)
        self.assertEqual(proof['matched'],230);self.assertEqual(proof['mismatched'],10)


if __name__=='__main__':unittest.main()
