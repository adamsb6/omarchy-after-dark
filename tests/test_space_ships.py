"""Preserve original Space actor art and independently observed native proof."""
import hashlib
import json
from pathlib import Path
import unittest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


class SpaceShipsTests(unittest.TestCase):
    def test_masked_original_art_and_padding(self):
        data = json.loads((ROOT/'all/art/startrek/space/index.json').read_text())
        count = 0
        for actor in data['spaceSource']['ships']['definitions']:
            if 'art' not in actor: continue
            image = Image.open(ROOT/'all/art/startrek/space'/data['bitmaps'][actor['art']]['file']).convert('RGBA')
            self.assertEqual(list(image.size), actor['size'])
            self.assertEqual(hashlib.sha256(image.tobytes()).hexdigest(), actor['rgbaSha256'])
            width = actor['sourceSize'][0]
            if width < image.width:
                self.assertEqual(image.crop((width, 0, image.width, image.height)).getchannel('A').getextrema(), (0, 0))
            count += 1
        self.assertEqual(count, 7)
        frames = data['spaceSource']['ships']['definitions'][8]['frames']
        for frame in frames:
            image = Image.open(ROOT/'all/art/startrek/space'/data['bitmaps'][frame['art']]['file']).convert('RGBA')
            self.assertEqual(list(image.size), frame['size'])
            self.assertEqual(hashlib.sha256(image.tobytes()).hexdigest(), frame['rgbaSha256'])

    def test_native_body_and_trajectory_evidence_stays_independent(self):
        proof = json.loads((ROOT/'docs/star-trek-space-ships.json').read_text())
        fixture = json.loads((ROOT/'tests/fixtures/space-ships-source.json').read_text())
        rows = proof['trajectory']['qualifiedFrames']
        self.assertEqual(rows, fixture['nativeNomad'])
        self.assertEqual([r['frame'] for r in rows], list(range(85, 600)))
        self.assertEqual(proof['body']['comparedPixels'], 7774*515)
        self.assertEqual(proof['body']['differentPixels'], 0)
        self.assertEqual(proof['browser']['pixels'], 7774)
        self.assertEqual(proof['browser']['sourceMismatches'], 0)
        self.assertEqual(proof['browser']['nativeMismatches'], 0)
        self.assertEqual(len(proof['qualifiedSourceActors']), 13)
        self.assertEqual(len(proof['pendingSourceActors']), 0)


if __name__ == '__main__': unittest.main()
