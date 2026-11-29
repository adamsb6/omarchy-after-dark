"""Electrical polygon coverage measured from original Windows, without captures."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('tube_compare', ROOT/'tools/compare_mission_tube_guest.py')
comparison = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comparison)


class NativeTubeRasterTests(unittest.TestCase):
    def test_original_windows_electrical_coverage(self):
        fixture = json.loads((ROOT/'tests/fixtures/startrek-mission-tube-native.json').read_text())
        # Run the production rasterizer. Expected masks are hashes of three
        # independently observed native GDI regions, not a second rasterizer.
        script = """
        const fs=require('fs'),vm=require('vm');
        const window={addEventListener(){},AfterDark:{define(){},setting(){return 'mission';}}};
        vm.runInNewContext(fs.readFileSync('all/modules/startrek.js','utf8'),{window,console});
        const sim=new window.AfterDarkStarTrek({});
        const data=JSON.parse(fs.readFileSync('all/art/startrek/mission/index.json'));
        const tube=data.actorData.tube;
        const patches=tube.electrical.banks[tube.polygonDepths.indexOf(8)].surfaces;
        console.log(JSON.stringify(patches.flatMap(p=>p.on).map(p=>sim.firstMissionTubeSurfaceSpans(p.points))));
        """
        spans = json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT,text=True))
        pixels = comparison.actor(**fixture['actorPose'])
        for expected, rows in zip(fixture['surfaces'],spans):
            mask = bytearray(640*480)
            for y,x,width in rows:
                for column in range(x,x+width):
                    at=(y+240)*640+column+320
                    if not pixels[at*4+3]: mask[at]=1
            with self.subTest(surface=expected['name']):
                self.assertEqual(sum(mask),expected['count'])
                self.assertEqual(hashlib.sha256(mask).hexdigest(),expected['sha256'])


if __name__ == '__main__':
    unittest.main()
