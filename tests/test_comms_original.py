"""Bounded original Communications threads and independent native typography."""
from collections import Counter
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from compare_comms_typography import qualify
from adcomms import attach_comms
from compare_comms_native import compose_horta,qualify_horta,compose_subspace,qualify_subspace


class CommunicationsOriginalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles={row['style']:row for row in json.loads((ROOT/'tests/fixtures/comms-original-threads.json').read_text())}

    def test_original_fonts_and_actor_banks(self):
        loads=lambda style,kind,key:[row[key]for row in self.profiles[style]['constructor']if row['kind']==kind]
        # The constructor loads both heading103 and footer101, then aliases
        # one of those two objects for its selected main text size.
        self.assertEqual(loads('subspace10','font-load','font'),['103','101'])
        self.assertEqual(loads('subspace24','font-load','font'),['103','101'])
        self.assertEqual(loads('klingon30','font-load','font'),['103','101'])
        self.assertEqual(loads('horta22','font-load','font'),['104'])
        self.assertEqual(loads('horta22','image-load','rid'),['1640','1641','1642','1625','1626','1627','1628','2630'])
        for style,font in [('subspace10','101'),('subspace24','103')]:
            body=[row for frame in self.profiles[style]['frames']for row in frame['commands']
                  if row['kind']=='text'and row['colour']==[65280,48128,4352]]
            self.assertTrue(body)
            self.assertEqual({row['font']for row in body},{font})

    def test_horta_letters_commit_after_actor_motion_not_a_visible_prefix(self):
        data=self.profiles['horta22']
        self.assertEqual(data['bounds'],[108,165,484,369])
        events=[(frame['now'],row)for frame in data['frames']for row in frame['commands']]
        self.assertEqual(Counter(row['kind']for _,row in events),dict(stop=685,fill=28,text=28,copy=28,cue=17,flip=4))
        copies=[(now,row)for now,row in events if row['kind']=='copy']
        self.assertEqual([row['destRect']for _,row in copies[:4]],
                         [[107,164,122,185],[123,164,136,185],[135,164,149,185],[149,165,159,186]])
        self.assertEqual(copies[0][0],2760)
        self.assertEqual(data['frames'][100]['controller']['horta']['rect'],[46,157,92,181])
        self.assertEqual(data['frames'][696]['controller']['direction'],0)
        self.assertEqual(data['frames'][696]['controller']['gagStarted'],1)

    def test_klingon_blank_uses_glyph_atlas_and_skips_incoming_alert(self):
        data=self.profiles['klingon30']
        self.assertEqual(sum(row['kind']=='copy'for row in data['blank']),8,
                         'Measured text bounds limit this original seeded glyph area to one row')
        self.assertFalse(any(row['kind']=='cue'for row in data['blank']))
        # The real LineBreaker may return state1 between its wrapped Latin
        # input lines, triggering a typing beep despite custom Time returning0.
        # Do not incorrectly classify Klingon as completely silent.
        sounds=[row['cue']for frame in data['frames']for row in frame['commands']if row['kind']=='cue']
        self.assertEqual(sounds,[1101])
        self.assertFalse(any(row['kind']=='text'and row.get('font')=='103'and row['text']=='C'
                             for frame in data['frames']for row in frame['commands']))

    def test_finite_native_actor_bank_proof_covers_all_horta_poses(self):
        proof=json.loads((ROOT/'docs/star-trek-comms-typography.json').read_text())
        self.assertEqual({row['bitmap']for row in proof['actors']},{1640,1641,1642,1626,1628})
        self.assertEqual(sum(row['opaquePixels']for row in proof['actors']),4009)
        self.assertEqual(sum(row['differentPixels']for row in proof['actors']),0)

    def test_native_whole_horta_compositor_fixture(self):
        proof=json.loads((ROOT/'docs/star-trek-comms-horta-native.json').read_text())
        self.assertEqual(hashlib.sha256(compose_horta().tobytes()).hexdigest(),proof['rgbSHA256'])
        self.assertEqual(proof['comparedPixels'],307200)
        self.assertEqual(proof['productionDifferentPixels'],0)

    def test_native_whole_subspace_compositor_fixtures(self):
        for proof in json.loads((ROOT/'docs/star-trek-comms-subspace-native.json').read_text()):
            size=int(proof['style'].removeprefix('Subspace'))
            with self.subTest(size=size):
                self.assertEqual(hashlib.sha256(compose_subspace(size).tobytes()).hexdigest(),proof['rgbSHA256'])
                self.assertEqual(proof['comparedPixels'],307200)
                self.assertEqual(proof['productionDifferentPixels'],0)

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_REFERENCE_VM'),'Requires private original Windows captures')
    def test_native_subspace_compositors_are_reproducible(self):
        for expected in json.loads((ROOT/'docs/star-trek-comms-subspace-native.json').read_text()):
            expected.pop('productionDifferentPixels')
            self.assertEqual(qualify_subspace(Path(os.environ['AD_STAR_TREK_REFERENCE_VM']),int(expected['style'].removeprefix('Subspace'))),expected)

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_REFERENCE_VM'),'Requires private original Windows captures')
    def test_native_horta_compositor_is_reproducible(self):
        expected=json.loads((ROOT/'docs/star-trek-comms-horta-native.json').read_text());expected.pop('productionDifferentPixels')
        self.assertEqual(qualify_horta(Path(os.environ['AD_STAR_TREK_REFERENCE_VM'])),expected)

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_REFERENCE_VM'),'Requires private original Windows captures')
    def test_native_font_masks_and_finite_realized_inks(self):
        expected=json.loads((ROOT/'docs/star-trek-comms-typography.json').read_text())
        self.assertEqual(qualify(Path(os.environ['AD_STAR_TREK_REFERENCE_VM'])),expected)

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE')and importlib.util.find_spec('unicorn'),
                         'Requires supplied originals and optional research Unicorn')
    def test_original_code_reproduces_all_controller_frames_and_commands(self):
        with tempfile.TemporaryDirectory()as tmp:
            for style,expected in self.profiles.items():
                with self.subTest(style=style):
                    output=Path(tmp)/(style+'.json')
                    subprocess.run([sys.executable,str(ROOT/'tools/comms_text_oracle.py'),
                        os.environ['AD_STAR_TREK_SOURCE'],'--style',style,'--output',str(output),
                        '--ticks',str(len(expected['frames'])),'--step',str(expected['step'])],
                        check=True,capture_output=True,timeout=30)
                    self.assertEqual(json.loads(output.read_text()),expected)

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE')and importlib.util.find_spec('unicorn'),
                         'Requires supplied originals and optional research Unicorn')
    def test_extended_original_horta_replay_digests(self):
        with tempfile.TemporaryDirectory()as tmp:
            for case in json.loads((ROOT/'tests/fixtures/comms-horta-replays.json').read_text()):
                with self.subTest(name=case['name']):
                    output=Path(tmp)/'frames.json'
                    subprocess.run([sys.executable,str(ROOT/'tools/comms_text_oracle.py'),
                        os.environ['AD_STAR_TREK_SOURCE'],'--style','horta22','--output',str(output),
                        '--ticks',str(case['ticks']),'--step',str(case['step']),
                        '--width',str(case['width']),'--height',str(case['height']),'--message',case['message']],
                        check=True,capture_output=True,timeout=30)
                    data=json.loads(output.read_text());digest=hashlib.sha256()
                    for frame in data['frames']:digest.update((json.dumps(frame,sort_keys=True,separators=(',',':'))+'\n').encode())
                    self.assertEqual(digest.hexdigest(),case['traceSHA256'])

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE')and importlib.util.find_spec('unicorn'),
                         'Requires supplied originals and optional research Unicorn')
    def test_extended_original_subspace_replay_digests(self):
        with tempfile.TemporaryDirectory()as tmp:
            for case in json.loads((ROOT/'tests/fixtures/comms-subspace-replays.json').read_text()):
                with self.subTest(name=case['name']):
                    output=Path(tmp)/'frames.json'
                    subprocess.run([sys.executable,str(ROOT/'tools/comms_text_oracle.py'),
                        os.environ['AD_STAR_TREK_SOURCE'],'--style',case['style'],'--output',str(output),
                        '--ticks',str(case['ticks']),'--step',str(case['step']),'--seed',str(case['seed']),
                        '--width',str(case['width']),'--height',str(case['height']),'--message',case['message']],
                        check=True,capture_output=True,timeout=30)
                    data=json.loads(output.read_text());digest=hashlib.sha256()
                    self.assertEqual(data['bounds'],case['bounds']);self.assertEqual(data['blank'],case['blank']);self.assertEqual(data['cue'],case['cue'])
                    for frame in data['frames']:digest.update((json.dumps(frame,sort_keys=True,separators=(',',':'))+'\n').encode())
                    self.assertEqual(digest.hexdigest(),case['traceSHA256'])

    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires supplied originals')
    def test_metadata_hook_preserves_other_data_and_rejects_changed_contract(self):
        manifest=json.loads((ROOT/'all/art/startrek/communications/index.json').read_text())
        source=Path(os.environ['AD_STAR_TREK_SOURCE']);expected=copy.deepcopy(manifest)
        attach_comms(source,manifest);self.assertEqual(manifest,expected)
        manifest['fonts']['104']['ascent']+=1
        with self.assertRaisesRegex(ValueError,'font contract changed'):attach_comms(source,manifest)


if __name__=='__main__':unittest.main()
