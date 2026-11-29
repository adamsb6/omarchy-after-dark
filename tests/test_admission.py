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

    def test_station_bank_rectangles_match_full_original_initializer(self):
        source=[row for row in json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text()) if row['encounter']=='station']
        station=self.data['stationController']
        self.assertTrue(source)
        for case in source:self.assertEqual(station['frameRects'],case['frameRects'])
        self.assertEqual(station['imageBank'][-1],'3004','The full-size final bank reuses original art')
        manifest=json.loads((ROOT/'all/art/startrek/mission/index.json').read_text())
        for name,rect in zip(station['imageBank'],station['frameRects']):
            bitmap=manifest['bitmaps'][name]
            self.assertEqual([bitmap['w'],bitmap['h']],[rect[2]-rect[0],rect[3]-rect[1]])
            self.assertTrue((ROOT/'all/art/startrek/mission'/bitmap['file']).is_file())

    def test_green_face_banks_include_native_size_and_all_eight_scales(self):
        face=self.data['greenFaceController']
        self.assertEqual(face['resourceFrames'],[10,11,12])
        self.assertEqual(face['optionalSlots'],[15])
        self.assertEqual(face['starfieldDivisor'],2000)
        manifest=json.loads((ROOT/'all/art/startrek/mission/index.json').read_text())
        for image in face['images']:
            self.assertEqual(image['imageBank'][3],str(image['bitmap']))
            for name,size in zip(image['imageBank'],image['bankSizes']):
                bitmap=manifest['bitmaps'][name]
                self.assertEqual([bitmap['w'],bitmap['h']],size)
                self.assertTrue((ROOT/'all/art/startrek/mission'/bitmap['file']).is_file())

    def test_amoeba_banks_match_complete_original_initializer(self):
        controller=self.data['amoebaController']
        self.assertEqual(controller['optionalSlots'],[18,19])
        self.assertEqual(controller['fixedSlots'],[6,4])
        fixtures=json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text())
        for row in fixtures:
            if row['encounter']=='amoeba':self.assertEqual(controller['frameRects'],row['frameRects'])
        self.assertEqual(controller['frameRects'][-2:],[ [0,0,112,92],[0,0,115,94]])
        self.assertEqual(controller['imageBanks'][0][10],'4232')
        manifest=json.loads((ROOT/'all/art/startrek/mission/index.json').read_text())
        for bank in controller['imageBanks']:
            for name,rect in zip(bank,controller['frameRects']):
                bitmap=manifest['bitmaps'][name]
                self.assertEqual([bitmap['w'],bitmap['h']],[rect[2]-rect[0],rect[3]-rect[1]])
                self.assertTrue((ROOT/'all/art/startrek/mission'/bitmap['file']).is_file())

    def test_tholian_resource_frames_bank_bounds_and_double_flip(self):
        controller=self.data['tholianController']
        self.assertEqual(controller['resourceFrames'],[8,9,10])
        self.assertEqual(controller['optionalSlots'],[15,6])
        self.assertEqual([row['size'] for row in controller['images']],[[60,54],[50,55],[47,54]])
        fixtures=json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text())
        traces=[row for row in fixtures if row['encounter']=='tholian']
        self.assertEqual(len(traces),5)
        for row in traces:
            self.assertEqual(controller['frameRects'],row['frameRects'])
            self.assertIn(row['flips'],[[],[[1,0]]*4])
        manifest=json.loads((ROOT/'all/art/startrek/mission/index.json').read_text())
        self.assertEqual(controller['imageBank'][-1],'3008')
        for name,rect in zip(controller['imageBank'],controller['frameRects']):
            bitmap=manifest['bitmaps'][name]
            self.assertEqual([bitmap['w'],bitmap['h']],rect[2:])
            self.assertTrue((ROOT/'all/art/startrek/mission'/bitmap['file']).is_file())

    def test_red_humanoid_growth_banks_and_independent_normal_image(self):
        controller=self.data['redHumanoidController']
        self.assertEqual(controller['imageSize'],[80,109])
        self.assertEqual(controller['normalImage'],dict(bitmap=4230,size=[73,109]))
        self.assertEqual(controller['optionalSlots'],[17,15,6])
        self.assertEqual(controller['preparationMilliseconds'],4000)
        self.assertEqual(controller['growthMilliseconds'],1200)
        fixtures=json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text())
        traces=[row for row in fixtures if row['encounter']=='red-humanoid']
        self.assertEqual(len(traces),4)
        for row in traces:
            self.assertEqual(controller['frameRects'],row['frameRects'])
            self.assertIn(row['flips'],[[],[[1,0]]*2])
            entrance=max(4000,50*row['clockStepMilliseconds'])
            self.assertEqual(next(s['time'] for s in row['samples'] if s['phase']==3),entrance)
            self.assertEqual(next(s['time'] for s in row['samples'] if s['phase']==4),entrance+1200)
        manifest=json.loads((ROOT/'all/art/startrek/mission/index.json').read_text())
        self.assertEqual(controller['imageBanks'][0][-1],'4231')
        for bank in controller['imageBanks']:
            for name,rect in zip(bank,controller['frameRects']):
                bitmap=manifest['bitmaps'][name]
                self.assertEqual([bitmap['w'],bitmap['h']],rect[2:])
                self.assertTrue((ROOT/'all/art/startrek/mission'/bitmap['file']).is_file())

    def test_energy_hand_banks_are_scaled_energy_not_the_final_hand(self):
        controller=self.data['energyHandController']
        self.assertEqual(controller['bitmap'],4238)
        self.assertEqual(controller['normalImage'],dict(bitmap=4239,size=[128,132]))
        self.assertEqual(controller['optionalSlots'],[19,15,6])
        self.assertEqual(controller['bottomInset'],50)
        fixtures=json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text())
        traces=[row for row in fixtures if row['encounter']=='energy-hand']
        self.assertEqual(len(traces),5)
        for row in traces:
            self.assertEqual(controller['frameRects'],row['frameRects'])
            self.assertEqual(row['bounds'],[106,75,536,268])
        manifest=json.loads((ROOT/'all/art/startrek/mission/index.json').read_text())
        for name,rect in zip(controller['imageBank'],controller['frameRects']):
            bitmap=manifest['bitmaps'][name]
            self.assertEqual(bitmap['derivedFrom'],'4238')
            self.assertEqual([bitmap['w'],bitmap['h']],rect[2:])
            self.assertTrue((ROOT/'all/art/startrek/mission'/bitmap['file']).is_file())

    def test_battlecruiser_banks_and_projectiles_match_original_initializer(self):
        controller=self.data['battlecruiserController']
        self.assertEqual(controller['slots'],[18,19,6,4,1,16])
        self.assertEqual(controller['target'],[101,53])
        self.assertEqual(controller['projectile']['frames'],[14,14])
        self.assertEqual(controller['projectile']['cue'],1911)
        fixtures=json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text())
        traces=[row for row in fixtures if row['encounter']=='battlecruiser']
        self.assertEqual(len(traces),4)
        self.assertEqual(sum(len(row['samples']) for row in traces),5241)
        for row in traces:self.assertEqual(controller['frameRects'],row['frameRects'])
        self.assertEqual(controller['imageBanks'][0][-1],'3002')
        manifest=json.loads((ROOT/'all/art/startrek/mission/index.json').read_text())
        for bank in controller['imageBanks']:
            for name,rect in zip(bank,controller['frameRects']):
                bitmap=manifest['bitmaps'][name]
                self.assertEqual([bitmap['w'],bitmap['h']],rect[2:])
                self.assertTrue((ROOT/'all/art/startrek/mission'/bitmap['file']).is_file())
        self.assertEqual([manifest['bitmaps']['4244'][axis] for axis in ['w','h']],[32,34])

    def test_plant_preserves_the_fitted_frame_and_original_particle_parameters(self):
        controller=self.data['plantController'];spores=controller['spores']
        self.assertEqual(controller['imageSize'],[96,131])
        self.assertEqual(controller['flower'],[84,13])
        self.assertEqual(controller['optionalSlots'],[28,29])
        self.assertEqual([self.data['cueSlots'][slot]['cue'] for slot in controller['optionalSlots']],[1909,1006])
        self.assertEqual(spores['size'],[64,64]);self.assertEqual(spores['count'],125)
        self.assertEqual(spores['velocityRect'],[0,-4,4,1]);self.assertEqual(spores['jitter'],[2,2])
        traces=[row for row in json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text()) if row['encounter']=='plant']
        self.assertEqual(len(traces),4)
        self.assertEqual(sum(len(row['samples']) for row in traces),3068)
        self.assertTrue(all(row['bounds']==[0,0,640,480] and row['samples'][-1]['done'] for row in traces))
        self.assertEqual({tuple(row['samples'][0]['plant']['origin']) for row in traces},{(10,46),(53,46)})
        self.assertTrue(any(not any(event['cue']==1909 for event in row['events']) for row in traces),'The no-burst branch is exercised')

    def test_enterprise_preserves_both_eighteen_image_banks_and_original_pool(self):
        controller=self.data['enterpriseController']
        self.assertEqual(controller['imageSize'],[162,43])
        self.assertEqual(controller['optionalSlots'],[18,19]);self.assertEqual(controller['fixedSlots'],[6,4])
        self.assertEqual(controller['preparationSteps'],72)
        self.assertEqual(controller['melt']['resolution'],16)
        self.assertEqual(controller['melt']['minimumChange'],256)
        manifest=json.loads((ROOT/'all/art/startrek/mission/index.json').read_text())
        for branch in controller['banks']:
            self.assertEqual(len(branch['rects']),18)
            for name,rect in zip(branch['images'],branch['rects']):
                bitmap=manifest['bitmaps'][name]
                self.assertEqual([bitmap['w'],bitmap['h']],rect[2:])
                self.assertTrue((ROOT/'all/art/startrek/mission'/bitmap['file']).is_file())
        self.assertEqual(controller['banks'][0]['rects'][-1],[0,0,324,86])
        self.assertEqual(controller['banks'][1]['rects'][-1],[0,0,20,5])
        self.assertEqual(self.data['browserSupport']['encounters'],list(range(15)))

    def test_hash_qualifies_offsets(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'MISSION.AD';path.write_bytes(b'Unqualified original')
            with self.assertRaisesRegex(ValueError,'qualified only'):mission_view(path)


if __name__=='__main__':unittest.main()
