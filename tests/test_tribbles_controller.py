"""Reexecute bounded original Tribbles logic when user media is available."""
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
SOURCE=Path(os.environ.get('AD_STAR_TREK_SOURCE','/tmp/after-dark-new-media/startrek-expanded'))


class TribblesMetadataTests(unittest.TestCase):
    def test_original_defaults_ranges_assets_and_sound_deadlines(self):
        metadata=json.loads((ROOT/'all/art/startrek/tribbles/index.json').read_text())['tribblesSource']
        self.assertEqual(metadata['sliders']['reproduce']['default'],52)
        self.assertEqual(metadata['sliders']['klingon']['default'],46)
        self.assertEqual(metadata['sliders']['reproduce']['legacyPositions'][-1],100)
        self.assertEqual([metadata[k]for k in ['adultSlots','activeAdults','childSlots','heightColumns']],[5,3,2,1024])
        self.assertEqual(metadata['soundDeadlines'],{'1600':1315,'1601':1237,'1602':463,'1603':596})

    @unittest.skipUnless((SOURCE/'TRIBBLE.AD').exists(),'Optional original1992 media unavailable')
    def test_reimported_control_metadata_is_reproducible(self):
        from adextract import extract
        from adstartrek import controls
        from adtribbles import tribbles_data,tribbles_control_fields
        resources=extract(SOURCE/'TRIBBLE.AD')[1]
        metadata=tribbles_data(SOURCE,resources)
        self.assertEqual(metadata,json.loads((ROOT/'all/art/startrek/tribbles/index.json').read_text())['tribblesSource'])
        fields=tribbles_control_fields(resources,controls,metadata)
        self.assertEqual([f['default']for f in fields],['52','46','yes'])
        self.assertTrue(all(0<=int(v)<=100 for f in fields if 'legacyValues'in f for v in f['legacyValues'].values()))


@unittest.skipUnless(importlib.util.find_spec('unicorn') and (SOURCE/'TRIBBLE.AD').exists(),
                     'Optional original1992 media/Unicorn unavailable')
class TribblesOracleTests(unittest.TestCase):
    def test_original_coupled_controller_prefixes(self):
        fixture=json.loads((ROOT/'tests/fixtures/tribbles-controller-source.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'result.json'
            for profile in fixture['profiles']:
                with self.subTest(reproduce=profile['reproduce'],klingon=profile['klingon'],asynchronous=profile['asynchronous']):
                    result=subprocess.run([sys.executable,str(ROOT/'tools/trace_tribbles_controller.py'),str(SOURCE),
                        '--summary','--frames','601','--seed',str(profile['seed']),
                        '--width',str(profile.get('width',640)),'--height',str(profile.get('height',480)),
                        '--reproduce',str(profile['reproduce']),'--klingon',str(profile['klingon']),
                        '--async',str(profile['asynchronous']),'--output',str(output)],capture_output=True,text=True,timeout=30)
                    self.assertEqual(result.returncode,0,result.stderr)
                    actual=json.loads(output.read_text())
                    self.assertEqual(actual['sourceSha256'],profile['sourceSha256'])
                    self.assertEqual(actual['initial'],profile['initial'])
                    self.assertEqual(actual['stateSha256'],profile['prefixSha256']['601']['state'])
                    self.assertEqual(actual['eventsSha256'],profile['prefixSha256']['601']['events'])


if __name__=='__main__':unittest.main()
