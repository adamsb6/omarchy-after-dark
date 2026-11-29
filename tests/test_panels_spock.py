"""Production SpockScreen painter compared with independently captured GDI hashes."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from PIL import Image,ImageColor

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'all/art/startrek/ship-panels'


class NativeSpocksScreenTests(unittest.TestCase):
    def test_complete_native_instruments_match_production(self):
        proof=json.loads((ROOT/'tools/startrek-panels-spock.json').read_text())
        script="""
        const fs=require('fs'),vm=require('vm');
        const window={addEventListener(){},AfterDark:{define(){},setting(){return 'ship-panels'}}};
        vm.runInNewContext(fs.readFileSync('all/modules/startrek.js','utf8'),{window,console});
        const sim=new window.AfterDarkStarTrek({});
        sim.data=JSON.parse(fs.readFileSync('all/art/startrek/ship-panels/index.json'));sim.images={};
        for(const key of Object.keys(sim.data.bitmaps))sim.images[key]=key;
        const proof=JSON.parse(fs.readFileSync('tools/startrek-panels-spock.json'));
        const output=[];
        for(const frame of proof.frames){
          if(!frame.matched)continue;
          const rows=[],g={drawImage(key,x,y){rows.push(['image',key,x,y]);},fillRect(x,y,w,h){rows.push(['rect',this.fillStyle,x,y,w,h]);}};
          sim.drawSpocksPanel(g,{lamps:frame.lamps,drawPhase:frame.phase});output.push(rows);
        }console.log(JSON.stringify(output));
        """
        commands=json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT,text=True))
        manifest=json.loads((ART/'index.json').read_text());cache={}
        for key,asset in proof['assets'].items():
            path=ART/asset['file'];self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),asset['sha256'])
            with Image.open(path)as image:cache[key]=image.convert('RGB')
            self.assertIn(key,manifest['bitmaps'])
        frames=[frame for frame in proof['frames']if frame['matched']]
        self.assertEqual(len(frames),198);self.assertEqual(len(commands),len(frames));self.assertEqual(proof['excluded'],45)
        for frame,rows in zip(frames,commands):
            image=Image.new('RGB',(457,292))
            for kind,*values in rows:
                if kind=='image':key,x,y=values;image.paste(cache[key],(x+1,y+1))
                else:
                    color,x,y,w,h=values;image.paste(ImageColor.getrgb(color),(x+1,y+1,x+w+1,y+h+1))
            with self.subTest(frame=frame['frame']):
                self.assertEqual(hashlib.sha256(image.tobytes()).hexdigest(),frame['pixelsSha256'])

    def test_palette_classes_and_original_geometry_are_explicit(self):
        proof=json.loads((ROOT/'tools/startrek-panels-spock.json').read_text())
        self.assertEqual(len(proof['sourcePolygons']),160)
        self.assertTrue(all(len(p['points'])==4 for p in proof['sourcePolygons']))
        self.assertEqual(len(proof['lamps']),21);self.assertEqual({p['phase']for p in proof['phases']},set(range(4)))
        self.assertEqual(proof['lamps'][0]['rect'],[310,27,330,67]);self.assertEqual(proof['plot'],[38,28,270,260])


if __name__=='__main__':unittest.main()
