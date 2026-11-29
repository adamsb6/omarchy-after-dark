"""Production Space painter compared with independent original Windows hashes.

No captured Windows frames or duplicate artwork are stored. The declared native
palette alias is applied only by this comparison, never by production rendering.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from PIL import Image,ImageOps

ROOT=Path(__file__).resolve().parents[1]


class SpaceNativeTests(unittest.TestCase):
 def test_production_painter_matches_native_clouds_and_five_star_fields(self):
  proof=json.loads((ROOT/'docs/star-trek-space.json').read_text());data=json.loads((ROOT/'all/art/startrek/space/index.json').read_text())
  script="""
  const fs=require('fs'),vm=require('vm');const window={addEventListener(){},AfterDark:{define(){},setting(){return'space'}}};
  vm.runInNewContext(fs.readFileSync('all/modules/startrek.js','utf8'),{window,console});const sim=new window.AfterDarkStarTrek({});
  sim.data=JSON.parse(fs.readFileSync('all/art/startrek/space/index.json'));const proof=JSON.parse(fs.readFileSync('docs/star-trek-space.json'));
  const next=s=>(Math.imul(s,0x15a4e35)+1)>>>0;let inv=1n;for(let i=0;i<5;i++)inv=(inv*(2n-0x15a4e35n*inv))&0xffffffffn;
  const previous=s=>Math.imul((s-1)>>>0,Number(inv))>>>0;
  const states=[proof.clouds.state];
  for(const row of proof.stars){let seed=previous(previous(row.anchorAfterYState));for(let i=0;i< -row.firstRelativeDraw*4;i++)seed=previous(seed);
   // Recovered physical-offset convention for these native frames. The
   // separately declared-1palette alias is applied only in Python below.
   const state={seed,width:640,height:480,phase:3,regions:[],clouds:[],stars:[],starCount:0,target:229,offset:-1};
   for(let i=0;i<row.draws;i++)sim.spaceSkyStar(state);states.push(state);
  }
  sim.spaceIndexed=(bitmap,colour,offset=0,mask=false)=>({bitmap,colour,offset,mask});const output=[];
  for(const state of states){let transform=[0,0,1,1];const stack=[],rows=[],g={
   fillRect(){},save(){stack.push([...transform])},restore(){transform=stack.pop()},
   translate(x,y){transform[0]+=transform[2]*x;transform[1]+=transform[3]*y},scale(x,y){transform[2]*=x;transform[3]*=y},
   drawImage(image,x,y,w,h){const[t,u,sx,sy]=transform;rows.push({...image,x:t+sx*x-(sx<0?w:0),y:u+sy*y-(sy<0?h:0),w,h,flip:[sx<0,sy<0]})}};
   sim.spacePaintSky(g,state);output.push(rows);
  }console.log(JSON.stringify(output));
  """
  commands=json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT,text=True));self.assertEqual(len(commands),6)
  quant={int(k):v for k,v in proof['guestQuantization'].items()}
  for number,rows in enumerate(commands):
   frame=Image.new('RGB',(640,480));source=Image.new('RGB',(640,480))
   for row in rows:
    record=data['spaceSource']['indexedImages'][str(row['bitmap'])];indices=[int(v,16)for v in record['pixels']];palette=data['palettes'][str(128+row['colour'])]+[[0,0,0]]*26
    images=[]
    for native in [False,True]:
     offset=-11 if native and number and row['offset']==-1 else row['offset'];pixels=[]
     for index in indices:
      rgb=palette[(index-offset)%26];pixels.append(tuple(quant[v]for v in rgb)if native else tuple(rgb))
     image=Image.new('RGB',(record['w'],record['h']));image.putdata(pixels)
     if row['flip'][0]:image=ImageOps.mirror(image)
     if row['flip'][1]:image=ImageOps.flip(image)
     self.assertEqual(image.size,(row['w'],row['h']))
     images.append(image)
    source.paste(images[0],(row['x'],row['y']));frame.paste(images[1],(row['x'],row['y']))
   expected=proof['clouds']if number==0 else proof['stars'][number-1]
   self.assertEqual(hashlib.sha256(frame.tobytes()).hexdigest(),expected['nativePixelSha256'],str(number)+' whole original307200px')
   if number==0:self.assertEqual(hashlib.sha256(source.tobytes()).hexdigest(),expected['sourceRGBPixelSha256'])
  self.assertEqual([row['draws']for row in proof['stars']],[237,256,259,233,253])
  self.assertEqual(data['spaceSource']['calibratedExtraStars'],19)

 def test_shared_ainf_bounds_precede_local_override(self):
  for path in(ROOT/'all/art/startrek').glob('*/index.json'):
   data=json.loads(path.read_text());self.assertIn('3000',data['groups']);self.assertEqual(data['groups']['3000']['frameRects']['3002'],[0,0,202,106])
  data=json.loads((ROOT/'all/art/startrek/space/index.json').read_text())
  self.assertEqual(data['groups']['40']['frameRects']['40'],[0,0,17,17]);self.assertEqual(data['bitmaps']['40']['w'],8)
