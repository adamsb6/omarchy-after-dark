"""Native console extraction and recovered Final Exam font regressions."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from export_final_console import extract_console, TEXT_RECT
from adstartrek import attach_final_console


class FinalConsoleTests(unittest.TestCase):
    def test_extraction_removes_text_without_repainting_hardware(self):
        original = Image.new('RGB', (640, 480), (23, 47, 93))
        result = extract_console(original)
        self.assertEqual(result.crop(TEXT_RECT).getbbox(), None)
        difference = ImageChops.difference(original, result)
        self.assertEqual(difference.getbbox(), TEXT_RECT)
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


if __name__ == '__main__':
    unittest.main()
