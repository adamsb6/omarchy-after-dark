"""Independent native GDI witnesses for Kirk's opaque console copies."""
import hashlib
import importlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from PIL import Image,ImageColor

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'all/art/startrek/mission'


class KirkBackgroundArtTests(unittest.TestCase):
    def test_production_console_geometry_matches_original_windows(self):
        fixture=json.loads((ROOT/'tests/fixtures/startrek-mission-kirk-background-native.json').read_text())
        # Capture the actual production painter's integer primitives, then
        #apply them using the shipped original pixels. The expected masks
        #come from independent Windows capture000100, not another grid loop.
        script="""
        const fs=require('fs'),vm=require('vm');
        const window={addEventListener(){},AfterDark:{define(){},setting(){return 'mission';}}};
        vm.runInNewContext(fs.readFileSync('all/modules/startrek.js','utf8'),{window,console});
        const sim=new window.AfterDarkStarTrek({});
        sim.data=JSON.parse(fs.readFileSync('all/art/startrek/mission/index.json'));
        sim.w=640;sim.h=480;sim.images={};
        const fixture=JSON.parse(fs.readFileSync('tests/fixtures/startrek-mission-kirk-background-native.json'));
        const rows=[],g={fillRect(x,y,w,h){rows.push(['rect',this.fillStyle,x,y,w,h]);}};
        sim.firstMissionKirkBackgroundPaint(g,{background:fixture.background},(id,xy,opaque)=>{
          if(!opaque)throw Error('Original CopyPixels must preserve every RGB pixel');
          rows.push(['image',id,320+xy[0],240+xy[1]]);
        });console.log(JSON.stringify(rows));
        """
        commands=json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT,text=True))
        manifest=json.loads((ART/'index.json').read_text());canvas=Image.new('RGB',(640,480))
        for kind,*values in commands:
            if kind=='rect':
                color,x,y,w,h=values;canvas.paste(ImageColor.getrgb(color),(x,y,x+w,y+h))
            else:
                rid,x,y=values;key=manifest['actorData']['kirk']['background']['opaque'][str(rid)]
                with Image.open(ART/manifest['bitmaps'][key]['file']) as image:canvas.paste(image.convert('RGB'),(x,y))
        for name,rect in fixture['regions'].items():
            if not name.startswith('console'):continue
            mask=bytearray(640*480)
            for y in range(rect[1],rect[3]):
                for x in range(rect[0],rect[2]):mask[y*640+x]=int(canvas.getpixel((x,y))!=(0,0,0))
            with self.subTest(panel=name):
                self.assertEqual(sum(mask),fixture['nativeMasks'][name]['nonblack'])
                self.assertEqual(hashlib.sha256(mask).hexdigest(),fixture['nativeMasks'][name]['sha256'])

    def test_opaque_copy_and_original_stretch_export_are_reproducible(self):
        sys.path.insert(0,str(ROOT/'tools'))
        try:export=importlib.import_module('adstartrek')
        finally:sys.path.pop(0)
        manifest=json.loads((ART/'index.json').read_text());background=manifest['actorData']['kirk']['background']
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)
            originals=background['opaqueBitmaps']+background['tribbles']['bitmaps']
            before={}
            for rid in originals:
                name=manifest['bitmaps'][str(rid)]['file'];shutil.copyfile(ART/name,path/name);before[name]=(path/name).read_bytes()
            export.attach_kirk_art(path,manifest,export.brain_stretch)
            keys=list(background['opaque'].values())+[key for bank in background['tribbles']['banks'].values()for key in bank]
            self.assertEqual(len(keys),19)
            for key in keys:
                name=manifest['bitmaps'][key]['file']
                with Image.open(path/name) as actual,Image.open(ART/name) as expected:
                    self.assertEqual(actual.size,expected.size);self.assertEqual(actual.tobytes(),expected.tobytes())
            hidden=0
            for rid,key in background['opaque'].items():
                with Image.open(path/manifest['bitmaps'][rid]['file']) as original,Image.open(path/manifest['bitmaps'][key]['file']) as opaque:
                    self.assertEqual(original.convert('RGB').tobytes(),opaque.convert('RGB').tobytes())
                    self.assertEqual(opaque.getchannel('A').getextrema(),(255,255))
                    pixels=original.convert('RGBA').tobytes()
                    hidden+=sum(pixels[i+3]==0 and any(pixels[i:i+3])for i in range(0,len(pixels),4))
            self.assertGreater(hidden,150,'The regression must exercise hidden, nonblack source RGB')
            for name,content in before.items():self.assertEqual((path/name).read_bytes(),content)


if __name__=='__main__':unittest.main()
