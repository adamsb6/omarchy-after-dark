"""Rebuild original Borg cache/composites; never store private bitmap dumps."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from adspace_borg import attach_space_borg
from qualify_space_borg import read_bank, read_composites
SOURCE = Path(os.environ.get('AD_STAR_TREK_SOURCE','/tmp/after-dark-new-media/startrek-expanded'))
REFERENCE = Path(os.environ.get('AD_STAR_TREK_REFERENCE_VM','/home/adamsb6/Work/after-dark-reference-vm'))
PROBE = REFERENCE/'driver-media/space-borg-probe'


class BorgQualificationTests(unittest.TestCase):
    def test_all_nine_native_composites_match_shipped_planes(self):
        manifest=json.loads((ROOT/'all/art/startrek/space/index.json').read_text())
        proof=json.loads((ROOT/'tools/data/space-borg-native.json').read_text())
        banks=manifest['spaceSource']['ships']['borgRaster']['banks']
        for expected in proof['nativeComposites']:
            bank=banks[expected['frame']];colour=bytes.fromhex(bank['indices']);packed=bytes.fromhex(bank['mask'])
            mask=bytes(255 if packed[i//8]&(128>>(i%8)) else 0 for i in range(len(colour)))
            result=bytes((expected['backgroundIndex']&m)|c for m,c in zip(mask,colour))
            self.assertEqual(hashlib.sha256(result).hexdigest(),expected['indicesSha256'])

    @unittest.skipUnless((SOURCE/'SPACE.AD').is_file(),'Private original media unavailable')
    def test_importer_reproduces_exact_native_verified_manifest(self):
        manifest=json.loads((ROOT/'all/art/startrek/space/index.json').read_text())
        expected=copy.deepcopy(manifest['spaceSource']['ships']['borgRaster'])
        attach_space_borg(SOURCE,manifest)
        self.assertEqual(manifest['spaceSource']['ships']['borgRaster'],expected)

    @unittest.skipUnless((PROBE/'native-normal-bank.bin').is_file(),'Private original native Borg dumps unavailable')
    def test_native_raw_bits_getpixel_and_original_resources_agree(self):
        proof=json.loads((ROOT/'tools/data/space-borg-native.json').read_text())
        for label in ('normal','fast'):
            bank=read_bank(PROBE/f'native-{label}-bank.bin',SOURCE)
            rop=read_composites(PROBE/f'native-{label}-rop.bin',bank)
            self.assertEqual(bank['palette'],proof['devicePalette'])
            self.assertEqual(bank['frames'],proof['nativeFrames'])
            self.assertEqual(bank['sourceColorMap'],proof['sourceColorMap'])
            self.assertEqual(rop['records'],proof['nativeComposites'])
            metadata=proof['proof'] if label=='normal' else proof['proof']['repeat']
            self.assertEqual(bank['sha256'],metadata['bankBinarySha256'])
            self.assertEqual(rop['sha256'],metadata['ropBinarySha256'])

    @unittest.skipUnless((SOURCE/'SPACE.AD').is_file(),'Private original media unavailable')
    def test_importer_rejects_modified_original_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory);(path/'SPACE.AD').write_bytes(b'modified')
            with self.assertRaisesRegex(ValueError,'qualified original SPACE.AD'):
                attach_space_borg(path,{'spaceSource':{'ships':{}}})


if __name__=='__main__':unittest.main()
