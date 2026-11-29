"""Preserve the original shared brush table and explicit native-proof limits."""
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from adspace_melt import attach_space_melt


class SpaceMeltMetadataTests(unittest.TestCase):
    def test_reproduce_shared_native_brush_metadata(self):
        data=json.loads((ROOT/'all/art/startrek/space/index.json').read_text())
        expected=data['spaceSource']['ships']['melt'];attach_space_melt(data)
        self.assertEqual(data['spaceSource']['ships']['melt'],expected)
        self.assertEqual(expected['brushes']['dimensions'],[64,256,8])

    def test_native_endpoint_does_not_claim_unqualified_intermediate_masks(self):
        proof=json.loads((ROOT/'docs/star-trek-space-melt.json').read_text())
        self.assertEqual(proof['nativeComposite']['pixels'],10640)
        self.assertEqual(proof['browserNativeComposite']['mismatches'],0)
        self.assertEqual(proof['sharedNativeBrushes']['exactMasks'],43)
        self.assertEqual(proof['sharedNativeBrushes']['differingPixels'],10206)


if __name__=='__main__':unittest.main()
