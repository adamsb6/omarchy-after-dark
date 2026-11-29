"""Native console extraction and recovered Final Exam font regressions."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from export_final_console import extract_console, extract_indicators, TEXT_RECT, HEADING_RECT
from adstartrek import attach_final_console


class FinalConsoleTests(unittest.TestCase):
    def test_extraction_removes_text_without_repainting_hardware(self):
        original = Image.new('RGB', (640, 480), (23, 47, 93))
        result = extract_console(original)
        self.assertEqual(result.crop(TEXT_RECT).getbbox(), None)
        difference = ImageChops.difference(original, result)
        self.assertEqual(difference.getbbox(), (HEADING_RECT[0],TEXT_RECT[1],TEXT_RECT[2],TEXT_RECT[3]))
        # The expanded heading removal must not clip the rounded lower-left
        # display border (the native cyan corner reaches x153,y351).
        self.assertEqual(result.getpixel((153,351)),original.getpixel((153,351)))
        with self.assertRaisesRegex(ValueError, '640x480'):
            extract_console(Image.new('RGB', (800, 600)))

    def test_bundled_console_matches_native_extraction_provenance(self):
        out = ROOT / 'all/art/startrek/final-exam'
        manifest = json.loads((out / 'index.json').read_text())
        rebuilt = {'bitmaps': {}}
        attach_final_console(out, rebuilt)
        self.assertEqual(rebuilt['console'], manifest['console'])
        self.assertEqual(rebuilt['bitmaps']['console'], manifest['bitmaps']['console'])
        with Image.open(out / 'console.png') as image:
            self.assertEqual(image.size, (640, 480))
            self.assertEqual(image.crop(TEXT_RECT).getbbox(), None)

    def test_original_font_105_is_preserved_without_resizing(self):
        out = ROOT / 'all/art/startrek/final-exam'
        manifest = json.loads((out / 'index.json').read_text())
        font = manifest['fonts']['105']
        self.assertEqual(manifest['bitmaps'][font['bitmap']]['h'], 13)
        self.assertEqual(sum(font['offsets'][ord(c)-32]-font['offsets'][ord(c)-33]
                             for c in 'According'), 82)
        shared = ROOT / 'all/art/startrek/communications/font105.png'
        self.assertEqual(hashlib.sha256((out / 'font105.png').read_bytes()).digest(),
                         hashlib.sha256(shared.read_bytes()).digest())

    def test_font_spaces_come_from_the_original_stft_header(self):
        manifest = json.loads((ROOT / 'all/art/startrek/final-exam/index.json').read_text())
        # AD_MOD34:05c3-05cd measures nonprinting characters with the
        # third STFT header word divided by2, independent of font height.
        self.assertEqual([manifest['fonts'][str(n)]['space'] for n in range(100,106)],
                         [5,7,15,16,10,8])
        self.assertEqual(manifest['fonts']['105']['maxWidth'],17)
        font=manifest['fonts']['100']; atlas=manifest['bitmaps'][font['bitmap']]
        def width(text):
            return sum(font['space'] if c==' ' else
                       (font['offsets'][ord(c)-32] if ord(c)-32<len(font['offsets']) else atlas['w'])
                       -font['offsets'][ord(c)-33] for c in text)
        self.assertEqual(width('PRESS NUM LOCK TO BEGIN EXAM'),200)

    def test_native_indicator_bank_has_both_states_for_every_lamp(self):
        out=ROOT / 'all/art/startrek/final-exam'
        manifest=json.loads((out/'index.json').read_text())
        data=manifest['console']['indicators']
        self.assertEqual(len(data['lamps']),24)
        with Image.open(out/data['file']) as image:
            for lamp in data['lamps']:
                _,_,w,h=lamp['rect']; y=lamp['atlasY']
                off=image.crop((0,y,w,y+h)); on=image.crop((49,y,49+w,y+h))
                self.assertIsNotNone(ImageChops.difference(off,on).getbbox())
                self.assertGreater(sum(on.tobytes()),sum(off.tobytes()))

    def test_indicator_extraction_rejects_a_transient_blank_frame(self):
        off=Image.new('RGB',(640,480),(20,30,40))
        on=Image.new('RGB',(640,480),(70,100,140))
        frames=[('transition',Image.new('RGB',(640,480))),
                *[(f'off{i}',off) for i in range(3)],*[(f'on{i}',on) for i in range(4)]]
        image,lamps=extract_indicators(frames)
        self.assertEqual(image.getpixel((0,0)),(20,30,40))
        self.assertEqual(image.getpixel((49,0)),(70,100,140))
        self.assertTrue(all(lamp['sources']==['off0','on0'] for lamp in lamps))

    def test_countdown_keeps_all_seventeen_distinct_native_rasters(self):
        out=ROOT / 'all/art/startrek/final-exam'
        data=json.loads((out/'index.json').read_text())['console']['gauge']
        with Image.open(out/data['file']) as image:
            self.assertEqual(image.size,(1122,66))
            counts=[]
            for tick in range(17):
                raster=image.crop((tick*66,0,(tick+1)*66,66)).convert('RGB').tobytes()
                counts.append(sum(r>g+50 and b>g+50 for r,g,b in zip(raster[::3],raster[1::3],raster[2::3])))
            self.assertEqual(counts,[0,187,309,440,625,841,970,1094,1275,1447,1573,1698,1905,2090,2209,2322,2509])
            self.assertEqual(counts,[frame['magentaPixels'] for frame in data['frames']])


if __name__ == '__main__':
    unittest.main()
