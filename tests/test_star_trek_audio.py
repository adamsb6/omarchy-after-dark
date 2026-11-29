"""Regressions for original sound ownership; playback fidelity is separate."""
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from adadditionalaudio import ST_SOUND, star_trek_modules
from adextract import extract


class StarTrekAudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.references = json.loads((ROOT / 'docs/star-trek-audio-references.json').read_text())
        cls.modules = json.loads((ROOT / 'desktop/audio-manifests.json').read_text())['modules']

    def test_frontier_cannot_receive_brain_cells_sound(self):
        frontier = self.modules['star-trek-final-frontier']['cues']
        self.assertEqual(list(frontier), ['1005'])
        self.assertAlmostEqual(frontier['1005']['duration'], 14.4627, places=3)
        brain = self.modules['star-trek-brain-cells']['cues']
        self.assertEqual(set(brain), {'1800', '1801', '1802', '1803', '1902'})
        self.assertNotIn('1400', brain)

    def test_import_uses_explicit_shared_references_and_rejects_missing_cues(self):
        shared = self.modules['star-trek-sounder']['cues']
        rebuilt = star_trek_modules(shared)
        self.assertEqual(len(rebuilt), 14)  # Plus the shared Sounder player.
        for ident, expected in rebuilt.items():
            self.assertEqual(self.modules[ident], expected)
            slug = ident.removeprefix('star-trek-')
            self.assertEqual(list(ST_SOUND[slug]), self.references['modules'][slug]['resourceIds'])
            for rid, cue in expected['cues'].items():
                self.assertEqual(cue['sha256'], self.references['clips'][rid]['sha256'])
                self.assertTrue((ROOT / 'all' / cue['src']).is_file())
        with self.assertRaisesRegex(ValueError, 'final-frontier.*1005'):
            star_trek_modules({k: v for k, v in shared.items() if k != '1005'})

    def test_previously_missing_modules_have_original_cues(self):
        self.assertEqual(set(self.modules['star-trek-space']['cues']), {'1007'})
        self.assertEqual(set(self.modules['star-trek-tholian-web']['cues']), {'1001'})
        self.assertEqual(set(self.modules['star-trek-scottys-files']['cues']), {str(i) for i in range(1100,1111)})
        self.assertEqual(set(self.modules['star-trek-planetary-atlas']['cues']),
                         {str(i) for i in range(1100, 1109)} | {'1110'})

    @unittest.skipUnless(os.environ.get('AD_STAR_TREK_SOURCE'), 'Set AD_STAR_TREK_SOURCE to audit the supplied original binaries')
    def test_original_binary_witnesses_and_wave_payloads(self):
        source = Path(os.environ['AD_STAR_TREK_SOURCE'])
        for name, digest in self.references['sources'].items():
            self.assertEqual(hashlib.sha256((source / name).read_bytes()).hexdigest(), digest, name)
        for witness in self.references['witnesses']:
            data = (source / witness['file']).read_bytes()
            ne = struct.unpack_from('<I', data, 0x3c)[0]
            table = ne + struct.unpack_from('<H', data, ne + 0x22)[0]
            shift = struct.unpack_from('<H', data, ne + 0x32)[0]
            sector = struct.unpack_from('<H', data, table + (witness['segment'] - 1) * 8)[0]
            start = (sector << shift) + witness['offset']
            expected = bytes.fromhex(witness['bytes'])
            self.assertEqual(data[start:start + len(expected)], expected, witness['meaning'])
        _, resources = extract(source / 'ST_SND.DLL')
        originals = {str(r.id): r.data[:8 + struct.unpack_from('<I', r.data, 4)[0]]
                     for r in resources if r.data[:4] == b'RIFF' and r.data[8:12] == b'WAVE'}
        self.assertEqual(len(originals), 71)
        for rid, metadata in self.references['clips'].items():
            self.assertEqual(hashlib.sha256(originals[rid]).hexdigest(), metadata['sha256'], rid)
