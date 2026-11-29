"""Original Tholian indexed textures and native palette-cycle samples."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from adtholian import tholian_data,attach_tholian_ships


class TholianTextureTests(unittest.TestCase):
 def test_production_stamps_match_native_strip_in_all_six_palette_states(self):
  proof=json.loads((ROOT/'docs/star-trek-tholian-textures.json').read_text())
  script="""
  const fs=require('fs'),vm=require('vm');const window={addEventListener(){},AfterDark:{define(){},setting(){return'tholian-web'}}};
  vm.runInNewContext(fs.readFileSync('all/modules/startrek.js','utf8'),{window,console});const sim=new window.AfterDarkStarTrek({});
  sim.data=JSON.parse(fs.readFileSync('all/art/startrek/tholian-web/index.json'));
  const proof=JSON.parse(fs.readFileSync('docs/star-trek-tholian-textures.json')),surfaces={screen:sim.tholianWebSurface(128,3)};
  for(let i=0;i<proof.sourceOffsets.length;i++){
   const x=proof.sourceOffsets[i];sim.tholianWebApply({kind:'masked-copy',canvas:'screen',sourceBank:'h-small',maskBank:'h-small-mask',source:[x,0,x+4,3],rect:[i*4,0,i*4+4,3]},surfaces);
  }
  const outputs=[];
  for(const row of proof.nativeFrames){
   const palette=sim.data.webSource.palette.map(c=>c.slice()),state={phase:row.phase,direction:1,indices:sim.data.webSource.cyclingIndices};
   for(const e of sim.tholianPaletteStep(state,0))palette[e.index]=e.rgb.map(v=>Math.round(v/257));
   outputs.push(Buffer.from(sim.tholianWebRgba(surfaces.screen,palette)).toString('hex'));
  }
  console.log(JSON.stringify(outputs));
  """
  outputs=json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT,text=True))
  q={int(k):v for k,v in proof['finiteNativeChannels'].items()}
  for output,row in zip(outputs,proof['nativeFrames'],strict=True):
   rgba=bytes.fromhex(output);self.assertEqual(len(rgba),128*3*4)
   self.assertTrue(all(rgba[i]==255 for i in range(3,len(rgba),4)))
   native=bytes(q[v] for i,v in enumerate(rgba)if i%4!=3)
   self.assertEqual(hashlib.sha256(native).hexdigest(),row['nativePixelSha256'],str(row['phase']))
  self.assertEqual(proof['totalNativePixels'],2304)

 def test_native_fixed_star_pixels(self):
  from PIL import Image
  proof=json.loads((ROOT/'docs/star-trek-tholian-native-stars.json').read_text())
  star=Image.open(ROOT/'all/art/startrek/tholian-web/4000.png').convert('RGBA')
  q={int(k):v for k,v in proof['finiteNativeChannels'].items()}
  pixels=bytes(q[channel]for pixel in star.get_flattened_data()if pixel[3]for channel in pixel[:3])*len(proof['positions'])
  self.assertEqual(len(pixels)//3,proof['opaquePixels'])
  self.assertEqual(hashlib.sha256(pixels).hexdigest(),proof['opaquePixelSha256'])

 @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE'),'Requires private original media')
 def test_imported_source_indices_masks_and_palette(self):
  data=json.loads((ROOT/'all/art/startrek/tholian-web/index.json').read_text())['webSource']
  expected={'webSource':tholian_data(os.environ['AD_STAR_TREK_SOURCE']),'bitmaps':{}}
  with tempfile.TemporaryDirectory()as temporary:
   attach_tholian_ships(os.environ['AD_STAR_TREK_SOURCE'],temporary,expected)
   self.assertEqual(expected['webSource'],data)
   for bitmap in expected['bitmaps'].values():
    self.assertEqual((Path(temporary)/bitmap['file']).read_bytes(),(ROOT/'all/art/startrek/tholian-web'/bitmap['file']).read_bytes())
  self.assertEqual(data['cyclingIndices'],[23,24])
  for texture in data['textures'].values():
   self.assertEqual(len(bytes.fromhex(texture['pixels'])),texture['w']*texture['h'])
   for index,mask in zip(bytes.fromhex(texture['pixels']),texture['mask'],strict=True):
    if mask=='1':self.assertEqual(data['palette'][index],[0,0,0])

 def test_complete_native_bank_rgba_and_sampling_provenance(self):
  from PIL import Image
  proof=json.loads((ROOT/'docs/star-trek-tholian-ships.json').read_text())
  self.assertEqual(hashlib.sha256((ROOT/proof['sampling']).read_bytes()).hexdigest(),proof['samplingSha256'])
  native=proof['nativeBank']
  self.assertEqual(hashlib.sha256((ROOT/native['probeSource']).read_bytes()).hexdigest(),native['sourceSha256'])
  count=0
  for row in native['samples']:
   image=Image.open(ROOT/'all/art/startrek/tholian-web'/row['file']).convert('RGBA')
   self.assertEqual(hashlib.sha256(image.tobytes()).hexdigest(),row['rgbaSha256'])
   self.assertEqual(image.width*image.height,row['pixels']);count+=row['pixels']
  self.assertEqual(count,3480);self.assertEqual(proof['totalOpaquePixels'],2559)

 def test_native_ship_samples(self):
  from PIL import Image
  proof=json.loads((ROOT/'docs/star-trek-tholian-ships.json').read_text())
  palette={tuple(int(v)for v in key.split(',')):tuple(value)for key,value in proof['finiteNativeColours'].items()}
  for row in proof['nativeSamples']:
   image=Image.open(ROOT/'all/art/startrek/tholian-web'/row['file']).convert('RGBA')
   pixels=bytes(channel for pixel in image.get_flattened_data()if pixel[3]for channel in palette[pixel[:3]])
   self.assertEqual(len(pixels)//3,row['opaquePixels'])
   self.assertEqual(hashlib.sha256(pixels).hexdigest(),row['nativeOpaqueSha256'])
