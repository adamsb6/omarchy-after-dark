"""Original assets plus independently native-qualified finite sampling maps."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from compare_comms_gdi import compose_atlas,compose_gold,qualify,read_probe
from prepare_comms_gdi import prepare


class CommunicationsGdiTests(unittest.TestCase):
    def test_original_assets_rebuild_native_atlas_and_recorded_gold_mask(self):
        proof=json.loads((ROOT/'docs/star-trek-comms-gdi.json').read_text())
        self.assertEqual(hashlib.sha256(compose_atlas().tobytes()).hexdigest(),proof['atlasSHA256'])
        self.assertEqual(hashlib.sha256(compose_gold().tobytes()).hexdigest(),proof['goldMaskSHA256'])
        self.assertEqual(proof['atlasPixels'],9835);self.assertEqual(proof['goldPixels'],3158)
        self.assertEqual(proof['independentCoordinateCases'],10)
        self.assertEqual(proof['atlasDifferentPixels']+proof['goldDifferentPixels'],0)

    def test_native_probe_rejects_truncated_or_wrong_profile_records(self):
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'probe.bin';path.write_bytes(b'COMMSAR1'+b'\0'*8+b'COMPLETE')
            with self.assertRaisesRegex(ValueError,'8-bit reference profile'):read_probe(path)
            path.write_bytes(b'COMMSAR1'+b'\0'*8)
            with self.assertRaisesRegex(ValueError,'Incomplete'):read_probe(path)

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_REFERENCE_VM'),'Requires private original Windows/GDI captures')
    def test_native_barcode_atlas_and_gold_scene_proof_reproduce(self):
        self.assertEqual(qualify(Path(os.environ['AD_STAR_TREK_REFERENCE_VM'])),json.loads((ROOT/'docs/star-trek-comms-gdi.json').read_text()))

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires supplied original COMMS.AD')
    def test_private_probe_inputs_are_original_and_idempotent(self):
        with tempfile.TemporaryDirectory()as tmp:
            output=Path(tmp)/'inputs';first=prepare(Path(os.environ['AD_STAR_TREK_SOURCE']),output)
            self.assertEqual(len(first),12);self.assertEqual(first,prepare(Path(os.environ['AD_STAR_TREK_SOURCE']),output))
            (output/'LOGO.BMP').write_bytes(b'different')
            with self.assertRaisesRegex(ValueError,'Refusing to overwrite'):prepare(Path(os.environ['AD_STAR_TREK_SOURCE']),output)


if __name__=='__main__':unittest.main()
