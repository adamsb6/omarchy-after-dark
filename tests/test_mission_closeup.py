"""Optional bounded original-code oracle for Mission close-up sound scheduling."""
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
SOURCE=Path(os.environ.get('AFTER_DARK_ORIGINAL_MEDIA','/tmp/after-dark-new-media/startrek-expanded'))


@unittest.skipUnless(importlib.util.find_spec('unicorn') and (SOURCE/'MISSION.AD').exists(),
                     'Optional Unicorn and original user-owned media are required')
class MissionCloseupProbeTests(unittest.TestCase):
    def test_original_cue_orders_and_timer_initialization(self):
        cases=[('kirk',1992,False,[1305],[1984],5978),
            ('kirk',12345,False,[1303,1304],[1488,7464],9800),
            ('kirk',42,False,[1304,1303],[4320,6464],11755),
            ('kirk',1992,True,[1305,1307],[1984,7278],12833),
            ('kirk',12345,True,[1303,1304,1307],[1488,7464,10438],13562),
            ('kirk',42,True,[1304,1303,1307],[4320,6464,8934],11409),
            ('tube',1992,False,[1401],[13240],16689),
            ('tube',12345,False,[1400,1401],[1896,5024],10080),
            ('tube',42,False,[1403,1402],[6416,8807],12235)]
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'probe.json'
            for camera,seed,forced,cues,times,duration in cases:
                with self.subTest(camera=camera,seed=seed,forced=forced):
                    command=[sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                        '--camera',camera,'--seed',str(seed),'--output',str(output)]
                    if forced:command.append('--forced-return')
                    subprocess.run(command,check=True,capture_output=True,timeout=10)
                    result=json.loads(output.read_text())
                    self.assertEqual(result['cues'],cues)
                    self.assertEqual(result['initialCueTimesMilliseconds'],times)
                    self.assertEqual(result['initialDurationMilliseconds'],duration)
            subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                '--no-sound-device','--output',str(output)],check=True,capture_output=True,timeout=10)
            result=json.loads(output.read_text())
            self.assertEqual(result['cues'],[])
            self.assertEqual(result['initialDurationMilliseconds'],5272)

    def test_nomad_original_movement_sound_and_completion(self):
        fixtures=json.loads((ROOT/'tests/fixtures/mission-nomad-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'nomad.json'
            for expected in fixtures:
                subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--nomad','--seed',str(expected['seed']),'--output',str(output)],
                    check=True,capture_output=True,timeout=10)
                actual=json.loads(output.read_text())
                self.assertEqual(actual['events'],expected['events'])
                self.assertEqual(actual['durationMilliseconds'],expected['durationMilliseconds'])
                samples={sample['time']:sample for sample in actual['samples']}
                for sample in expected['samples']:self.assertEqual(samples[sample['time']],sample)

    def test_botany_bay_factory_bounds_and_forced_heading(self):
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'botany.json'
            for seed in [1992,42,12345]:
                subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--botany','--seed',str(seed),'--output',str(output)],
                    check=True,capture_output=True,timeout=10)
                actual=json.loads(output.read_text())
                self.assertEqual(actual['controller'],'5:018c')
                self.assertEqual(actual['bounds'],[106,75,536,318])
                self.assertEqual(actual['samples'][0]['rect'][0],-88)
                self.assertGreater(actual['samples'][-1]['rect'][0],536)
                if seed==1992:
                    self.assertEqual(actual['durationMilliseconds'],7240)
                    self.assertEqual(actual['samples'][0]['rect'],[-88,219,106,278])
                    self.assertEqual([event for event in actual['events'] if event['kind']=='play'],
                        [dict(kind='play',time=1680,cue=1500),dict(kind='play',time=4080,cue=1304)])

    def test_planet_killer_includes_target_rng_and_master_effect_contract(self):
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'planet-killer.json'
            subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                '--encounter','planet-killer','--seed','1992','--output',str(output)],
                check=True,capture_output=True,timeout=20)
            actual=json.loads(output.read_text())
            self.assertEqual(actual['controller'],'9:01dd')
            self.assertEqual(actual['bounds'],[106,75,536,318])
            self.assertEqual(actual['durationMilliseconds'],52100)
            self.assertEqual(actual['beamTargetRelative'],[173,26])
            self.assertEqual(actual['beamRequests'],[
                dict(time=25400,active=True,target=[380,248]),
                dict(time=26840,active=False,target=[397,248])])
            events=[event for event in actual['events'] if event['kind']=='play']
            self.assertEqual([event['cue'] for event in events],
                [1007,1301,1302,1906,1906,1906,1906,1304,1300,1901])
            self.assertEqual([event['time'] for event in events],
                [1500,5880,9500,11520,13860,16200,18560,20900,23480,25400])
            self.assertEqual(actual['samples'][0]['rect'],[-106,214,107,267])

    def test_green_face_permanent_stamp_controller(self):
        fixtures=json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'face.json'
            for expected in [row for row in fixtures if row['encounter']=='green-face']:
                subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--encounter','green-face','--seed',str(expected['seed']),
                    '--clock-step-ms',str(expected['clockStepMilliseconds']),'--output',str(output)],check=True,capture_output=True,timeout=30)
                actual=json.loads(output.read_text())
                self.assertEqual(actual['rasterRequests'],expected['rasterRequests'])
                self.assertEqual(actual['samples'],expected['samples'])
                self.assertEqual([e for e in actual['events'] if e['kind']=='play'],expected['events'])
                self.assertEqual(actual['starfieldDivisor'],2000)

    def test_energy_hand_full_initializer_banks_motion_voice_and_done(self):
        fixtures=json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'hand.json'
            for expected in [row for row in fixtures if row['encounter']=='energy-hand']:
                run=subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--encounter','energy-hand','--seed',str(expected['seed']),'--output',str(output)],
                    capture_output=True,text=True,timeout=30)
                self.assertEqual(run.returncode,0,run.stderr)
                actual=json.loads(output.read_text())
                self.assertEqual(actual['samples'],expected['samples'])
                self.assertEqual(actual['bounds'],expected['bounds'])
                self.assertEqual(actual['boundsSource'],'22:19fb-1a12')
                self.assertEqual(actual['frameRects'],expected['frameRects'])
                self.assertEqual(actual['finalRandom'],expected['finalRandom'])
                self.assertEqual([e for e in actual['events'] if e['kind']=='play'],expected['events'])

    def test_red_humanoid_full_initializer_banks_motion_voice_and_done(self):
        fixtures=json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'red.json'
            for expected in [row for row in fixtures if row['encounter']=='red-humanoid']:
                run=subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--encounter','red-humanoid','--seed',str(expected['seed']),
                    '--clock-step-ms',str(expected['clockStepMilliseconds']),'--output',str(output)],
                    capture_output=True,text=True,timeout=30)
                self.assertEqual(run.returncode,0,run.stderr)
                actual=json.loads(output.read_text())
                self.assertEqual(actual['samples'],expected['samples'])
                self.assertEqual(actual['frameRects'],expected['frameRects'])
                self.assertEqual(actual['flips'],expected['flips'])
                self.assertEqual(actual['finalRandom'],expected['finalRandom'])
                self.assertEqual([e for e in actual['events'] if e['kind']=='play'],expected['events'])

    def test_amoeba_full_initializer_motion_banks_and_final_random_state(self):
        fixtures=json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'amoeba.json'
            for expected in [row for row in fixtures if row['encounter']=='amoeba']:
                subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--encounter','amoeba','--seed',str(expected['seed']),'--output',str(output)],
                    check=True,capture_output=True,timeout=15)
                actual=json.loads(output.read_text())
                for key in ['samples','frameRects','sourceFlip','finalRandom','durationMilliseconds']:
                    self.assertEqual(actual[key],expected[key],key)
                self.assertEqual([e for e in actual['events'] if e['kind']=='play'],expected['events'])

    def test_tholian_original_bank_animation_voice_and_complete_random_state(self):
        fixtures=json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'tholian.json'
            for expected in [row for row in fixtures if row['encounter']=='tholian']:
                result=subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--encounter','tholian','--seed',str(expected['seed']),'--output',str(output)],
                    capture_output=True,timeout=20)
                self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
                actual=json.loads(output.read_text())
                for key in ['samples','frameRects','flips','finalRandom','durationMilliseconds']:
                    self.assertEqual(actual[key],expected[key],key)
                self.assertEqual([e for e in actual['events'] if e['kind']=='play'],expected['events'])

    def test_battlecruiser_original_growth_projectiles_shared_sound_and_beam(self):
        fixtures=json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'battlecruiser.json'
            for expected in [row for row in fixtures if row['encounter']=='battlecruiser']:
                run=subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--encounter','battlecruiser','--seed',str(expected['seed']),'--output',str(output)],
                    capture_output=True,text=True,timeout=20)
                self.assertEqual(run.returncode,0,run.stderr)
                actual=json.loads(output.read_text())
                for key in ['samples','frameRects','flips','finalRandom','beamRequests','beamTargetRelative','durationMilliseconds']:
                    self.assertEqual(actual[key],expected[key],key)
                self.assertEqual([{k:v for k,v in item.items() if k!='pointer'} for item in actual['projectileRequests']],expected['projectileRequests'])
                self.assertEqual([event for event in actual['events'] if event['kind']=='play'],expected['events'])

    def test_plant_original_particles_persistent_mask_and_burst_cues(self):
        fixtures=json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'plant.json'
            for expected in [row for row in fixtures if row['encounter']=='plant']:
                command=[sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--encounter','plant','--seed',str(expected['seed']),'--clock-step-ms',str(expected['clockStepMilliseconds']),'--output',str(output)]
                if expected.get('rasterRequests'):command+=['--plant-raster-time',str(expected['rasterRequests'][0]['time'])]
                run=subprocess.run(command,capture_output=True,text=True,timeout=90)
                self.assertEqual(run.returncode,0,run.stderr)
                actual=json.loads(output.read_text())
                for key in ['samples','initialPlant','finalRandom','durationMilliseconds']:
                    self.assertEqual(actual[key],expected[key],key)
                if expected.get('rasterRequests'):self.assertEqual(actual['rasterRequests'],expected['rasterRequests'])
                self.assertEqual([event for event in actual['events'] if event['kind']=='play'],expected['events'])

    def test_enterprise_original_preparation_path_banks_and_melt_changes(self):
        fixtures=json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'enterprise.json'
            for expected in [row for row in fixtures if row['encounter']=='enterprise']:
                run=subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--encounter','enterprise','--seed',str(expected['seed']),'--clock-step-ms',str(expected['clockStepMilliseconds']),
                    '--output',str(output)],capture_output=True,text=True,timeout=30)
                self.assertEqual(run.returncode,0,run.stderr)
                actual=json.loads(output.read_text())
                for key in ['samples','initialEnterprise','trajectory','meltRequests','finalRandom','durationMilliseconds']:
                    self.assertEqual(actual[key],expected[key],key)
                self.assertEqual([event for event in actual['events'] if event['kind']=='play'],expected['events'])

    def test_shared_curve_math_positive_negative_and_power_of_two_steps(self):
        expected=json.loads((ROOT/'tests/fixtures/mission-curves-source.json').read_text())
        requests=[dict(count=curve['count'],controls=curve['controls']) for curve in expected]
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)/'input.json';source.write_text(json.dumps(requests))
            output=Path(temp)/'curves.json'
            subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                '--curve-input',str(source),'--output',str(output)],
                check=True,capture_output=True,timeout=20)
            actual=json.loads(output.read_text())['curves']
            self.assertEqual(actual,[{key:curve[key] for key in ['count','controls','points']} for curve in expected])

    def test_original_timer_range_and_draw_consumption(self):
        expected=json.loads((ROOT/'tests/fixtures/mission-ranges-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            requests=Path(temp)/'ranges.json'
            requests.write_text(json.dumps([{key:row[key] for key in ['seed','bound']} for row in expected['values']]))
            output=Path(temp)/'result.json'
            subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                '--range-input',str(requests),'--output',str(output)],check=True,capture_output=True,timeout=10)
            self.assertEqual(json.loads(output.read_text()),expected)

    def test_romulan_and_klingon_original_paths_voice_waits_and_flip(self):
        cases=[('romulan',1992,42440,False,
            [[50,253],[321,253],[321,244],[592,244]],[(7040,1301),(23700,1305),(39340,1304)]),
            ('romulan',0,30760,True,
            [[592,126],[321,126],[321,154],[50,154]],None),
            ('klingon',1992,37260,False,
            [[655,307],[321,307],[321,291],[-13,291]],[(23700,1301),(33640,1305)])]
        from admission import bezier_points
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'ship.json'
            for encounter,seed,duration,flip,controls,events in cases:
                run=subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--encounter',encounter,'--seed',str(seed),'--output',str(output)],
                    capture_output=True,text=True,timeout=20)
                self.assertEqual(run.returncode,0,run.stderr)
                actual=json.loads(output.read_text())
                self.assertEqual(actual['durationMilliseconds'],duration)
                self.assertEqual(actual['flipped'],[flip,False])
                self.assertEqual(actual['curveRequests'],[dict(count=255,controls=controls)])
                self.assertEqual(actual['trajectory'],bezier_points(controls))
                if events is not None:
                    self.assertEqual([(e['time'],e['cue']) for e in actual['events'] if e['kind']=='play'],events)

    def test_balok_direct_masked_image_placement_and_sound_timeline(self):
        cases=[(1992,None,[233,110,410,319],47140,[(9200,1500),(22260,1301),(44040,1304)]),
            (42,None,[233,110,410,319],17700,[(14520,1306)]),
            (12345,[106,75,536,175],[233,75,410,284],40580,
                [(1500,1500),(26900,1301),(37480,1304)])]
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'balok.json'
            for seed,bounds,destination,duration,events in cases:
                command=[sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--encounter','balok','--seed',str(seed),'--output',str(output)]
                if bounds:command+=['--bounds',*map(str,bounds)]
                subprocess.run(command,check=True,capture_output=True,timeout=20)
                actual=json.loads(output.read_text())
                self.assertEqual(actual['controller'],'38:01f2')
                self.assertEqual(actual['durationMilliseconds'],duration)
                self.assertEqual(actual['rasterRequests'],[dict(time=0,
                    sourceRect=[0,0,177,209],maskRect=[0,0,177,209],destinationRect=destination)])
                self.assertEqual([(e['time'],e['cue']) for e in actual['events'] if e['kind']=='play'],events)
                self.assertTrue(actual['samples'][-1]['done'])
                #Independent integer halves in the original placement produce
                #bottom319, not the viewport's318. Taller art anchors at top.
                self.assertEqual(actual['samples'][-1]['phase'],2)

    def test_original_scaled_image_bank_rectangles_include_negative_wrapping(self):
        expected=json.loads((ROOT/'tests/fixtures/mission-rectangles-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            requests=Path(temp)/'rectangles.json'
            requests.write_text(json.dumps([{key:row[key] for key in ['start','end','count']} for row in expected['values']]))
            output=Path(temp)/'result.json'
            subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                '--rect-input',str(requests),'--output',str(output)],check=True,capture_output=True,timeout=10)
            self.assertEqual(json.loads(output.read_text()),expected)

    def test_master_camera_chooser_source_retry_and_forced_return_draws(self):
        expected=json.loads((ROOT/'tests/fixtures/mission-cameras-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            requests=Path(temp)/'cameras.json'
            requests.write_text(json.dumps([{key:row[key] for key in ['seed','previous','forcedReturn']} for row in expected['values']]))
            output=Path(temp)/'result.json'
            subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                '--camera-input',str(requests),'--output',str(output)],check=True,capture_output=True,timeout=10)
            self.assertEqual(json.loads(output.read_text()),expected)

    def test_repeated_original_pool_epochs_and_weighted_flags(self):
        expected=json.loads((ROOT/'tests/fixtures/mission-pool-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            requests=Path(temp)/'pools.json'
            requests.write_text(json.dumps([{key:row[key] for key in ['seed','slots','weights','count']} for row in expected['values']]))
            output=Path(temp)/'result.json'
            subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                '--pool-input',str(requests),'--output',str(output)],check=True,capture_output=True,timeout=10)
            self.assertEqual(json.loads(output.read_text()),expected)

    def test_original_voice_tick_branches_and_readiness_timer_shifts(self):
        expected=json.loads((ROOT/'tests/fixtures/mission-voice-ticks-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            requests=Path(temp)/'ticks.json';requests.write_text(json.dumps([row['input'] for row in expected['values']]))
            output=Path(temp)/'result.json'
            subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                '--voice-tick-input',str(requests),'--output',str(output)],check=True,capture_output=True,timeout=10)
            self.assertEqual(json.loads(output.read_text()),expected)

    def test_original_beam_geometry_colors_and_impact_frame_boundaries(self):
        with tempfile.TemporaryDirectory() as temp:
            for name in ['mission-beams-source.json','mission-beam-ticks-source.json']:
                expected=json.loads((ROOT/'tests/fixtures'/name).read_text())
                requests=Path(temp)/'beams.json';requests.write_text(json.dumps([row['input'] for row in expected['values']]))
                output=Path(temp)/'result.json'
                subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--beam-input',str(requests),'--output',str(output)],check=True,capture_output=True,timeout=10)
                self.assertEqual(json.loads(output.read_text()),expected)

    def test_station_full_initializer_image_preparation_path_and_completion(self):
        cases=[row for row in json.loads((ROOT/'tests/fixtures/mission-encounters-source.json').read_text()) if row['encounter']=='station']
        self.assertEqual(len(cases),3)
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'station.json'
            for expected in cases:
                subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--encounter','station','--seed',str(expected['seed']),'--output',str(output)],
                    check=True,capture_output=True,timeout=10)
                actual=json.loads(output.read_text())
                for key in ['samples','path','frameRects','durationMilliseconds','bounds']:
                    self.assertEqual(actual[key],expected[key])
                self.assertEqual([event for event in actual['events'] if event['kind']=='play'],expected['events'])


if __name__=='__main__':unittest.main()
