"""Independent native Engineering instruments qualify production GDI coverage."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from PIL import Image,ImageColor

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'all/art/startrek/ship-panels'


class EngineeringNativeTests(unittest.TestCase):
    def test_production_raster_matches_complete_original_windows_frames(self):
        proof=json.loads((ROOT/'tools/startrek-panels-engineering.json').read_text())
        script="""
        const fs=require('fs'),vm=require('vm');
        const window={addEventListener(){},AfterDark:{define(){},setting(){return 'ship-panels'}}};
        vm.runInNewContext(fs.readFileSync('all/modules/startrek.js','utf8'),{window,console});
        const sim=new window.AfterDarkStarTrek({});sim.images={};
        sim.data=JSON.parse(fs.readFileSync('all/art/startrek/ship-panels/index.json'));
        for(const key of Object.keys(sim.data.bitmaps))sim.images[key]=key;
        const proof=JSON.parse(fs.readFileSync('tools/startrek-panels-engineering.json')),output=[];
        for(const frame of proof.frames){
         if(!frame.matched)continue;
         const rows=[],g={drawImage(key,x,y){rows.push(['image',key,x,y]);},fillRect(x,y,w,h){rows.push(['rect',this.fillStyle,x,y,w,h]);}};
         sim.paintEngineering(g,{cells:frame.states,strip:[144-frame.stripOffset,150,240-frame.stripOffset,156]});output.push(rows);
        }console.log(JSON.stringify(output));
        """
        commands=json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT,text=True))
        path=ART/proof['assets']['engineering']['file'];self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),proof['assets']['engineering']['sha256'])
        with Image.open(path)as raw:body=raw.convert('RGB')
        frames=[f for f in proof['frames']if f['matched']];self.assertEqual(len(frames),223);self.assertEqual(proof['excluded'],19)
        self.assertEqual(len(commands),len(frames));self.assertEqual({f['stripOffset']for f in frames},set(range(12)))
        for frame,rows in zip(frames,commands):
            image=Image.new('RGB',(471,311))
            for kind,*values in rows:
                if kind=='image':key,x,y=values;self.assertEqual(key,'engineering');image.paste(body,(x+1,y+1))
                else:
                    color,x,y,w,h=values;image.paste(ImageColor.getrgb(color),(x+1,y+1,x+w+1,y+h+1))
            with self.subTest(frame=frame['frame']):self.assertEqual(hashlib.sha256(image.tobytes()).hexdigest(),frame['pixelsSha256'])

    def test_exact_native_ellipse_masks_and_inherited_beacons(self):
        proof=json.loads((ROOT/'tools/startrek-panels-engineering.json').read_text());cells=proof['cells']
        self.assertEqual(len(cells),104)
        sizes={cell['rect'][2]-cell['rect'][0]:len(cell['mask'])for cell in cells if cell['kind']=='fillEllipse'}
        self.assertEqual(sizes,{2:4,4:12,5:21})
        beacons=[cell for cell in cells if cell['kind']=='fillEllipse'and len(cell['mask'])==4]
        self.assertEqual([cell['rect']for cell in beacons],[[244,244,246,246],[269,244,271,246],[289,215,291,217]])


if __name__=='__main__':unittest.main()
