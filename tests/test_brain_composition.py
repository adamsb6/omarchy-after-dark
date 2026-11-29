"""Regressions for the original multipart Brain Cells artwork."""
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from adstartrek import brain_composition_data, brain_resample, brain_sample_axis, brain_flash_rgb, brain_stretch


class BrainCompositionTests(unittest.TestCase):
    def setUp(self):
        self.root = ROOT / 'all/art/startrek/brain-cells'
        self.manifest = json.loads((self.root / 'index.json').read_text())
        self.data = self.manifest['cellComposition']

    def test_import_reproduces_geometry_and_rejects_other_art_sizes(self):
        self.assertEqual(brain_composition_data(self.manifest['bitmaps']), self.data)
        changed = dict(self.manifest['bitmaps'])
        changed['1405'] = dict(changed['1405'], w=78, h=113)
        with self.assertRaisesRegex(ValueError, '1405'):
            brain_composition_data(changed)

    def test_original_state_four_joins_two_complete_source_halves(self):
        # Independently traced from BRAINCEL4:2486..272a and the original
        # bitmap headers, not a reflection or guessed missing-pixel fill.
        pose = self.data['poses'][self.data['variants']['0:0'][4]]
        self.assertEqual(pose, [
            [1400, 0, 0, 46, 81, -46, -40, 46, 81, 0],
            [1402, 0, 0, 39, 72, 0, -31, 39, 72, 0]])
        canvas = Image.new('RGBA', (85, 81))
        for rid, sx, sy, sw, sh, x, y, w, h, flip in pose:
            with Image.open(self.root / f'{rid}.png') as image:
                self.assertEqual((sx, sy, sw, sh), (0, 0, *image.size))
                canvas.alpha_composite(image, (x + 46, y + 40))
        # The former raw-frame renderer showed only the left46 pixels. The
        # joined source picture has artwork on both sides of its centre seam.
        self.assertEqual(canvas.getchannel('A').getbbox(), (0, 0, 85, 81))
        for x in (45, 46):
            self.assertGreater(sum(canvas.getpixel((x, y))[3] > 0 for y in range(81)), 50)

    def test_all_state_parts_fit_the_decoded_sources_without_ainf_cropping(self):
        self.assertEqual(len(self.data['poses']), 43)
        self.assertEqual(set(self.data['variants']), {'0:0', '0:1', '1:0', '1:1'})
        for sequence in self.data['variants'].values():
            self.assertEqual(len(sequence), 22)
            self.assertTrue(all(0 <= index < 43 for index in sequence))
        for pose in self.data['poses']:
            self.assertTrue(1 <= len(pose) <= 4)
            for rid, sx, sy, sw, sh, x, y, w, h, flip in pose:
                bitmap = self.manifest['bitmaps'][str(rid)]
                self.assertTrue(sx >= 0 and sy >= 0 and sw > 0 and sh > 0)
                self.assertLessEqual(sx + sw, bitmap['w'])
                self.assertLessEqual(sy + sh, bitmap['h'])
                self.assertTrue(w > 0 and h > 0 and 0 <= flip <= 3)
        self.assertEqual(self.data['sourceSizes']['1405'], [63, 83])
        self.assertEqual(self.manifest['groups']['1400']['frameRects']['1405'], [0, 0, 78, 113])

    def test_original_breathing_state_uses_resized_body_banks(self):
        # BRAINCEL4:0bf8..0c9e constructs smaller copies with Inset(1,2).
        # The native Windows One/Cleared capture alternates101x96 and97x92.
        pose = self.data['poses'][self.data['variants']['0:0'][8]]
        self.assertEqual(pose, [
            [1404, 0, 0, 56, 96, -54, -46, 54, 92, 0],
            [1406, 0, 0, 45, 84, 0, -34, 43, 80, 0],
            [1412, 0, 0, 54, 48, -33, -18, 54, 48, 0]])
        canvas = Image.new('RGBA', (160, 160))
        for rid, sx, sy, sw, sh, x, y, w, h, flip in pose:
            with Image.open(self.root / f'{rid}.png') as image:
                image = brain_resample(image, (w, h))
                canvas.alpha_composite(image, (x + 80, y + 80))
        self.assertEqual(canvas.getchannel('A').getbbox(), (26, 34, 123, 126))

    def test_windows_integer_run_reduction_and_reproducible_bank_exports(self):
        # Native state8 proves these discarded columns/rows. Center-nearest
        # drops11/33 for45→43, which disagrees with the original guest.
        for source, destination, missing in [(56, 54, [13, 41]), (96, 92, [11, 35, 59, 83]),
                (45, 43, [10, 32]), (84, 80, [10, 31, 52, 73])]:
            axis = brain_sample_axis(source, destination)
            self.assertEqual(len(axis), destination)
            self.assertEqual(sorted(set(range(source)) - set(axis)), missing)
        for key, name in self.manifest['cellBanks'].items():
            rid, size = key.split(':');w, h = map(int, size.split('x'))
            with Image.open(self.root / f'{rid}.png') as raw, Image.open(self.root / f'{name}.png') as bank:
                self.assertEqual(brain_resample(raw, (w, h)).tobytes(), bank.tobytes())

    def test_palette_flash_matches_native_windows_color_classes(self):
        # Measured in native000250.png. The guest VGA DAC expands the low bit;
        # this distinguishes the source16-bit ramp from CSS alpha blending.
        samples = [((85, 0, 0), (144, 95, 95)), ((102, 51, 0), (159, 127, 95)),
            ((153, 51, 51), (191, 127, 127)), ((255, 204, 102), (255, 223, 159))]
        for source, native in samples:
            logical = brain_flash_rgb(source, 4)
            dac = tuple((v >> 2 << 2) | (3 if v & 4 else 0) for v in logical)
            self.assertEqual(dac, native)

    def test_runtime_stretch_uses_axis_specific_gdi_reduction(self):
        # Native edge poses distinguish runtime StretchBlt from the earlier
        # precomputed body-bank sampler, including its horizontal tie rule.
        source = Image.new('RGBA', (102, 17))
        source.putdata([(x, y, 0, 255) for y in range(17) for x in range(102)])
        reduced = brain_stretch(source, (92, 14))
        xx = [reduced.getpixel((x, 0))[0] for x in range(92)]
        yy = [reduced.getpixel((0, y))[1] for y in range(14)]
        self.assertEqual(sorted(set(range(102)) - set(xx)), [4, 14, 24, 35, 45, 55, 65, 75, 86, 96])
        self.assertEqual(sorted(set(range(17)) - set(yy)), [2, 8, 13])
        narrow = brain_stretch(source.crop((0, 0, 39, 1)), (20, 1))
        self.assertEqual([narrow.getpixel((x, 0))[0] for x in range(20)],
                         [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38])

    def test_runtime_exports_flip_before_stretch_and_preserve_original_art(self):
        self.assertEqual(len(self.manifest['cellStretches']), 16)
        for key, name in self.manifest['cellStretches'].items():
            rid, size, flip = key.split(':'); w, h = map(int, size.split('x')); flip = int(flip)
            with Image.open(self.root / f'{rid}.png') as raw, Image.open(self.root / f'{name}.png') as exported:
                original = raw.convert('RGBA')
                if flip & 1: original = ImageOps.mirror(original)
                if flip & 2: original = ImageOps.flip(original)
                self.assertEqual(brain_stretch(original, (w, h)).tobytes(), exported.tobytes())


if __name__ == '__main__':
    unittest.main()
