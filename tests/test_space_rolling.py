"""Original local image/mask identity and explicitly bounded native proof."""
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
SOURCE=Path(os.environ.get('AFTER_DARK_ORIGINAL_MEDIA','/tmp/after-dark-new-media/startrek-expanded'))


class SpaceRollingTests(unittest.TestCase):
    @unittest.skipUnless((SOURCE/'SPACE.AD').is_file(),'Private original Star Trek media unavailable')
    def test_original_tables_and_bank_provenance_reproduce(self):
        from adspace_rolling import attach_space_rolling
        data=json.loads((ROOT/'all/art/startrek/space/index.json').read_text());expected=data['spaceSource']['ships']['rolling']
        attach_space_rolling(SOURCE,data);self.assertEqual(data['spaceSource']['ships']['rolling'],expected)

    def test_unscaled_original_local_banks(self):
        data=json.loads((ROOT/'all/art/startrek/space/index.json').read_text());source=data['spaceSource']['ships']['rolling']
        self.assertEqual(len(source['angles']),20);self.assertEqual(len(source['anchors']),21);self.assertEqual(len(source['asin']),65)
        self.assertEqual(source['anchors'][0],[70,9]) # Original preceding table entry read by initial heading−1.
        for i,frame in enumerate(source['frames']):
            self.assertEqual(frame['art'],str(2000+i));image=Image.open(ROOT/'all/art/startrek/space'/data['bitmaps'][frame['art']]['file']).convert('RGBA')
            self.assertEqual(list(image.size),frame['size']);self.assertEqual(hashlib.sha256(image.tobytes()).hexdigest(),frame['rgbaSha256'])
            self.assertTrue(all(p[:3]==(0,0,0)or p[3]for p in image.getdata()),'Binary alpha must retain every nonblack source color')

    def test_source_and_native_evidence_are_separate(self):
        proof=json.loads((ROOT/'docs/star-trek-space-rolling.json').read_text())
        self.assertEqual(proof['sourceController']['callbacks'],29208)
        self.assertEqual(proof['nativeComposite']['pixels'],107620);self.assertEqual(proof['nativeComposite']['mismatches'],0)
        self.assertEqual(proof['browser']['nativePixels'],107620);self.assertEqual(proof['browser']['nativeMismatches'],0)
        self.assertEqual(proof['browser']['sourcePoses'],20);self.assertEqual(proof['browser']['sourceMismatches'],0)


if __name__=='__main__':unittest.main()
