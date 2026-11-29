"""Optional execution of the original Tholian phase and ship-geometry code."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path(os.environ.get('AD_STAR_TREK_SOURCE','/tmp/after-dark-new-media/startrek-expanded'))

@unittest.skipUnless(importlib.util.find_spec('unicorn') and (SOURCE/'THOLIAN.AD').exists(),
                     'Optional original1992 media/Unicorn unavailable')
class TholianControllerOracleTests(unittest.TestCase):
    def run_original(self,mode):
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/'result.json'
            result=subprocess.run([sys.executable,str(ROOT/'tools/trace_tholian_controller.py'),str(SOURCE),
                                   '--mode',mode,'--output',str(out)],capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            return json.loads(out.read_text())

    def test_original_two_ship_phase_guards_and_callback_order(self):
        actual=self.run_original('branches')
        expected=json.loads((ROOT/'tests/fixtures/tholian-controller-source.json').read_text())
        for row in actual['cases']:
            row['events']=[({'kind':'reorder'}if e['kind']=='reorder'else{'kind':e['kind'],'sound':e['sound']})for e in row['events']]
        self.assertEqual(actual['cases'],expected['cases'])
        self.assertEqual(len(actual['cases']),6528)

    def test_original_geometry_boundaries_and_real_size_presets(self):
        actual=self.run_original('geometry')
        expected=json.loads((ROOT/'tests/fixtures/tholian-ship-source.json').read_text())
        normalized=[{**{k:r[k]for k in ['function','mode','large','width','height','x','y','extra','rect','value']},'modeAfter':r['after'][8]}for r in actual['states']]
        self.assertEqual(normalized,expected['states'])
        self.assertEqual(actual['presets'],expected['presets'])
        self.assertEqual(actual['initialRects'],expected['initialRects'])
        self.assertEqual(actual['sourceHashes'],expected['sourceHashes'])

    def test_original_art_profiles_have_valid_pascal_depth_and_mask_contract(self):
        result=self.run_original('art')
        self.assertEqual(len(result['profiles']),12)
        for profile in result['profiles']:
            initialization=profile['initialization']
            self.assertEqual([e['depth']for e in initialization if e['kind']=='offscreen'],[8,8,1,1])
            self.assertEqual([e['monochrome']for e in initialization if e['kind']=='image'],[False,False,True,True])
            self.assertFalse(any(e['kind']=='sprite-init' for e in initialization),
                             'SetLarge rebuilds art and calls mode setters; it must not reinitialize Sprite flags')
            self.assertEqual(profile['sprite']['imageRect'],profile['sprite']['maskRect'])
            self.assertEqual(profile['words'][8],profile['mode'])

    def test_original_master_deadlines_speed_refresh_and_enterprise_order(self):
        actual=self.run_original('timing')
        expected=json.loads((ROOT/'tests/fixtures/tholian-timing-source.json').read_text())
        self.assertEqual(actual,expected)
        self.assertEqual(len(actual['cases']),6656)

    def test_original_factory_and_reset_draw_order_and_retained_fields(self):
        expected=json.loads((ROOT/'tests/fixtures/tholian-initialize-source.json').read_text())
        self.assertEqual(len(expected['cases']),16)
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'result.json'
            for row in expected['cases']:
                result=subprocess.run([sys.executable,str(ROOT/'tools/trace_tholian_controller.py'),str(SOURCE),
                    '--mode','initialize','--seed',str(row['seed']),'--width',str(row['viewport'][2]),
                    '--height',str(row['viewport'][3]),'--reset-ms',str(row['resetNow']),'--output',str(output)],
                    capture_output=True,text=True,timeout=30)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(json.loads(output.read_text()),row)

    def run_dirty_summary(self,duration):
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'result.json'
            result=subprocess.run([sys.executable,str(ROOT/'tools/trace_tholian_controller.py'),str(SOURCE),
                '--mode','timeline','--dirty','--summary','--duration-ms',str(duration),'--output',str(output)],
                capture_output=True,text=True,timeout=1200)
            self.assertEqual(result.returncode,0,result.stderr)
            return json.loads(output.read_text())

    def test_original_literal_dirty_whole_controller_prefix(self):
        expected=json.loads((ROOT/'tests/fixtures/tholian-scene-source.json').read_text())
        actual=self.run_dirty_summary(5000)
        self.assertEqual(actual['frameCount'],101)
        self.assertEqual(actual['stateSha256'],expected['prefixSha256']['101'])
        self.assertEqual(actual['sourceHashes'],expected['sourceHashes'])

    @unittest.skipUnless(os.environ.get('AD_STAR_TREK_FULL_THOLIAN')=='1','Explicit slow full-scene original execution opt-in')
    def test_original_full_tholian_scene(self):
        expected=json.loads((ROOT/'tests/fixtures/tholian-scene-source.json').read_text())
        actual=self.run_dirty_summary(expected['durationMilliseconds'])
        for key in ['frameCount','stateSha256','prefixSha256','samples','plays','sourceHashes']:
            self.assertEqual(actual[key],expected[key],key)

if __name__=='__main__':unittest.main()
