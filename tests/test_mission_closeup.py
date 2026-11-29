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
                subprocess.run([sys.executable,str(ROOT/'tools/trace_mission_closeup.py'),str(SOURCE),
                    '--encounter',encounter,'--seed',str(seed),'--output',str(output)],
                    check=True,capture_output=True,timeout=20)
                actual=json.loads(output.read_text())
                self.assertEqual(actual['durationMilliseconds'],duration)
                self.assertEqual(actual['flipped'],[flip,False])
                self.assertEqual(actual['curveRequests'],[dict(count=255,controls=controls)])
                self.assertEqual(actual['trajectory'],bezier_points(controls))
                if events is not None:
                    self.assertEqual([(e['time'],e['cue']) for e in actual['events'] if e['kind']=='play'],events)


if __name__=='__main__':unittest.main()
