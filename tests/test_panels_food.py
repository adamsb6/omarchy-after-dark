"""Production Food Dispenser commands versus complete native RGB goldens."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from PIL import Image,ImageDraw,ImageChops

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from export_panels_food import recover


class FoodOriginalTests(unittest.TestCase):
    def test_production_painter_matches_1471_entire_native_frames(self):
        frames=json.loads(subprocess.check_output(['node',str(ROOT/'tests/startrek-panels-food.mjs'),'--paint-native'],text=True))
        self.assertEqual(len(frames),1471)
        proof=json.loads((ROOT/'tools/startrek-panels-food.json').read_text())
        images={}
        for key,asset in proof['assets'].items():
            with Image.open(ROOT/'all/art/startrek/ship-panels'/asset['file']) as raw:images[key]=raw.convert('RGBA')
        for frame in frames:
            output=Image.new('RGBA',(487,202),(0,0,0,255))
            for command in frame['commands']:
                layer=Image.new('RGBA',output.size)
                if 'image' in command:
                    args=command['args'];image=images[command['image']]
                    if len(args)==2:x,y=args
                    else:
                        sx,sy,sw,sh,x,y,w,h=args
                        self.assertEqual((sw,sh),(w,h),'Original copied pixels are not rescaled')
                        image=image.crop((sx,sy,sx+sw,sy+sh))
                    layer.paste(image,(x+1,y+1))
                else:
                    x,y,w,h=command['rect']
                    if w>0 and h>0:ImageDraw.Draw(layer).rectangle((x+1,y+1,x+w,y+h),fill=command['colour'])
                if command['clip']:
                    x,y,w,h=command['clip'];mask=Image.new('L',output.size)
                    ImageDraw.Draw(mask).rectangle((x+1,y+1,x+w,y+h),fill=255)
                    layer.putalpha(ImageChops.multiply(mask,layer.getchannel('A')))
                output=Image.alpha_composite(output,layer)
            self.assertEqual(hashlib.sha256(output.convert('RGB').tobytes()).hexdigest(),frame['expected'],frame['frame'])

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Requires private original media and research Unicorn')
    def test_controller_and_actual_food_callback_match_original_code(self):
        with tempfile.TemporaryDirectory() as temporary:
            output=Path(temporary)/'actual.json'
            result=subprocess.run([sys.executable,str(ROOT/'tools/trace_panels_food.py'),os.environ['AD_STAR_TREK_SOURCE'],
                '--output',str(output)],capture_output=True,text=True,timeout=90)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(output.read_text()),json.loads((ROOT/'tests/fixtures/panels-food-controller.json').read_text()))

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_REFERENCE_VM') and importlib.util.find_spec('numpy'),
                         'Requires private original Windows captures and research NumPy')
    def test_original_artwork_reproduction(self):
        images=recover(Path(os.environ['AD_STAR_TREK_REFERENCE_VM']))
        for key,expected in images.items():
            with Image.open(ROOT/f'all/art/startrek/ship-panels/{key}.png') as actual:
                self.assertEqual(actual.convert('RGBA').tobytes(),expected.convert('RGBA').tobytes(),key)
