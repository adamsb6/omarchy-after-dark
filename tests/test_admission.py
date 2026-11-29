"""Literal source records for The Mission, independently of its movie renderer."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from admission import mission_view,bezier_points,random_range,rectangle_sequence,camera_choice


class MissionSourceTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/'all/art/startrek/mission/index.json').read_text())['missionSource']

    def test_four_source_polygons_and_exact_clip_rectangle(self):
        self.assertEqual(self.data['referenceSize'],[640,480])
        self.assertEqual(self.data['contentRect'],[106,75,536,318])
        self.assertEqual(self.data['frame']['depths'],[1,4,8])
        polygons=self.data['frame']['polygons']
        self.assertEqual(len(polygons),4)
        self.assertEqual(polygons[0]['points'],[[0,0],[72,45],[572,45],[640,0],[0,0]])
        self.assertEqual([p['colors'][2] for p in polygons],[[31]*3,[31]*3,[31]*3,[63]*3])
        self.assertEqual(self.data['console']['polygons'][0]['rgb'],[191,0,0])

    def test_factory_distinguishes_first_two_shared_branch_targets(self):
        entries=self.data['episodeFactory']['entries']
        self.assertEqual(len(entries),15)
        self.assertEqual(entries[0]['target'],entries[1]['target'])
        self.assertEqual([entry['bounds'] for entry in entries[:3]],['fitted-frame','fitted-frame','viewscreen'])
        self.assertEqual(entries[5]['bottomInset'],50)
        self.assertEqual([e['constructor'] for e in entries],
            [f'{s}:0000' for s in [28,12,2,40,39,13,3,7,10,5,50,9,38,23,14]])

    def test_camera_weights_and_original_voice_pools(self):
        selection=self.data['cameraSelection']
        self.assertEqual(selection['initial'],'kirk')
        self.assertTrue(selection['rejectPrevious'])
        self.assertEqual([selection['choices'].count(x) for x in ['viewscreen','kirk','tube']],[5,3,2])
        audio=self.data['closeupAudio']
        self.assertEqual(audio['pools']['kirk']['cues'],[1303,1304,1305,1306])
        self.assertEqual(audio['pools']['tube']['cues'],[1400,1401,1402,1403,1404])
        self.assertEqual(audio['forcedKirkReturnCue'],1307)
        killer=self.data['planetKillerController']
        self.assertEqual(killer['masterEffectCue'],1901)
        self.assertEqual(killer['scriptExpansion']['followingCue'],1906)
        self.assertEqual(self.data['cueSlots'][4]['cue'],1302)
        resources=[entry['primaryAssets'] for entry in self.data['episodeFactory']['entries']]
        self.assertEqual([group[0]['bitmaps'][0] for group in resources],
            [3006,4249,4231,3000,3001,4238,4232,3008,4240,3007,3004,3005,4243,3003,3002])
        manifest=json.loads((ROOT/'all/art/startrek/mission/index.json').read_text())
        for groups in resources:
            for group in groups:
                self.assertTrue(all(str(bitmap) in manifest['bitmaps'] for bitmap in group['bitmaps']))
        self.assertEqual(self.data['nomadMotion']['wave'],[1,2,3,4,5,4,3,4,5,4,3,2,1,0,-1,0])
        encounter=self.data['encounterAudio']
        self.assertEqual(encounter['pools']['general']['slots'],[0,2,3,5,16397,16398])
        self.assertEqual(encounter['pools']['general']['weights'],[1,1,1,1,1,3])
        self.assertEqual(encounter['balokOptionalSlots'],[17,15,6])
        lengths=self.data['soundLengths']['milliseconds']
        self.assertEqual(len(lengths),71)
        self.assertEqual([lengths[str(cue)] for cue in [1303,1304,1307,1906]],[1056,1087,441,843])

    def test_source_reproduces_shipped_records(self):
        original=Path('/tmp/after-dark-new-media/startrek-expanded/MISSION.AD')
        if not original.exists():self.skipTest('Optional user-owned media not staged')
        self.assertEqual(mission_view(original),self.data)

    def test_original_integer_curve_samples(self):
        curves=json.loads((ROOT/'tests/fixtures/mission-curves-source.json').read_text())
        for curve in curves:
            self.assertEqual(bezier_points(curve['controls'],curve['count']),curve['points'])

    def test_original_range_generator_uses_the_draw_as_high_word(self):
        fixture=json.loads((ROOT/'tests/fixtures/mission-ranges-source.json').read_text())
        for row in fixture['values']:
            self.assertEqual(random_range(row['seed'],row['bound']),(row['seedAfter'],row['value']))

    def test_original_image_bank_rectangle_interpolation(self):
        fixture=json.loads((ROOT/'tests/fixtures/mission-rectangles-source.json').read_text())
        for row in fixture['values']:
            self.assertEqual(rectangle_sequence(row['start'],row['end'],row['count']),row['rectangles'])
        with self.assertRaises(ValueError):rectangle_sequence([0]*4,[1]*4,1)

    def test_camera_chooser_retry_draws_and_forced_return(self):
        fixture=json.loads((ROOT/'tests/fixtures/mission-cameras-source.json').read_text())
        for row in fixture['values']:
            self.assertEqual(camera_choice(row['seed'],row['previous'],row['forcedReturn']),
                (row['seedAfter'],row['nextCamera']))
            self.assertEqual(row['forcedReturnAfter'],0)
            if row['forcedReturn']:
                self.assertEqual(row['seedAfter'],row['seed'])
                self.assertEqual(row['nextCamera'],0)
            else:self.assertNotEqual(row['nextCamera'],row['previous'])

    def test_hash_qualifies_offsets(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'MISSION.AD';path.write_bytes(b'Unqualified original')
            with self.assertRaisesRegex(ValueError,'qualified only'):mission_view(path)


if __name__=='__main__':unittest.main()
