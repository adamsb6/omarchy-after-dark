"""Original sound scheduler selection, director order and reproducible importer."""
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
from adscotty import AUDIO,scotty_data
from adadditionalaudio import ST_SOUND,star_trek_modules


class ScottyAudioTests(unittest.TestCase):
 def test_all_eleven_reachable_resources_and_integer_clocks(self):
  audio=json.loads(AUDIO.read_text());fixture=json.loads((ROOT/'tests/fixtures/scotty-original-audio.json').read_text())
  self.assertEqual(audio['milliseconds'],fixture['lengths'])
  self.assertEqual(audio['sourceHashes'],fixture['sourceHashes'])
  self.assertEqual(set(audio['pendingCues']),set(range(1100,1111)))
  self.assertEqual(audio['stageSlots'],[0,4,5,3,6,7,1,2])
  manifest=json.loads((ROOT/'desktop/audio-manifests.json').read_text())['modules']
  expected=star_trek_modules(manifest['star-trek-sounder']['cues'])['star-trek-scottys-files']
  self.assertEqual(manifest['star-trek-scottys-files'],expected)
  self.assertEqual(ST_SOUND['scottys-files'],tuple(range(1100,1111)))

 @unittest.skipUnless(os.environ.get('AD_STAR_TREK_SOURCE')and importlib.util.find_spec('unicorn'),
  'Original scheduler probe needs supplied originals and optional research Unicorn')
 def test_bounded_original_reproduces_all_scheduler_and_director_cases(self):
  with tempfile.TemporaryDirectory()as folder:
   out=Path(folder)/'scotty-audio.json'
   subprocess.run([sys.executable,str(ROOT/'tools/trace_scotty_audio.py'),os.environ['AD_STAR_TREK_SOURCE'],str(out)],
    check=True,capture_output=True,timeout=30)
   self.assertEqual(json.loads(out.read_text()),json.loads((ROOT/'tests/fixtures/scotty-original-audio.json').read_text()))

 @unittest.skipUnless(os.environ.get('AD_STAR_TREK_SOURCE'),'Set AD_STAR_TREK_SOURCE for original import qualification')
 def test_import_preserves_layout_and_sound_controller_metadata(self):
  manifest=json.loads((ROOT/'all/art/startrek/scottys-files/index.json').read_text())
  self.assertEqual(scotty_data(Path(os.environ['AD_STAR_TREK_SOURCE'])/'SCOTTYS.AD',manifest),manifest['scottySource'])

if __name__=='__main__':unittest.main()
