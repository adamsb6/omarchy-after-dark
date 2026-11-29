import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
const document={createElement(){
 let image;return {getContext(){return {drawImage(value){image=value;},getImageData(){return {data:image.rgba};}};}};
}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document});
const create=()=>{const sim=new window.AfterDarkStarTrek({});sim.data=JSON.parse(readFileSync(new URL('all/art/startrek/tholian-web/index.json',root)));return sim;};
const sim=create(),palette=sim.data.webSource.palette;
const rgba=new Uint8ClampedArray([...palette[0],255,...palette[1],0,...palette[2],255]);
const indexed=sim.tholianIndexedImage({width:3,height:1,rgba},'alpha-regression');
assert.deepEqual(Array.from(indexed.pixels),[0,255,2],'Opaque palette black and transparent art remain distinct');
const target=sim.tholianWebSurface(3,1,9);
sim.tholianCopySurface(target,indexed,[0,0,3,1],[0,0,3,1],null,null,true);
assert.deepEqual(Array.from(target.pixels),[0,9,2],'Transparent body corners preserve the existing screen');

// Both source origin and destination clip must survive negative placement;
// a mask rejects source pixels independently of the destination clip.
const from=sim.tholianWebSurface(4,2);from.pixels.set([1,2,3,4,5,6,7,8]);
const mask=sim.tholianWebSurface(4,2,0);mask.pixels[2]=255;
const clipped=sim.tholianWebSurface(4,2,99);
sim.tholianCopySurface(clipped,from,[0,0,4,2],[-1,0,3,2],[0,0,2,1],mask);
assert.deepEqual(Array.from(clipped.pixels),[2,99,99,99,99,99,99,99],'Masked copy clips destination without shifting the source');

// Source5:0770 allocates80x72 once. A later size change followed by a partial
// save must retain background bytes outside the new partial save.
const scene=sim.tholianAttachGraphics(sim.tholianDirectorCreate(0,[0,0,640,480]),true,true),sprite=scene.graphics.byId.get(0);
sprite.rect=[0,0,2,2];scene.graphics.surfaces.mix.pixels[0]=11;
sim.tholianBackgroundPaint(scene,{kind:'sprite',slot:32,id:0,rect:[0,0,1,1]});
const saved=sprite.savedSurface;saved.pixels[2]=23;saved.pixels[81]=37;
sprite.rect=[0,0,3,3];scene.graphics.surfaces.mix.pixels[0]=17;
sim.tholianBackgroundPaint(scene,{kind:'sprite',slot:32,id:0,rect:[0,0,1,1]});
assert.equal(sprite.savedSurface,saved,'Size changes preserve the original saved-background canvas');
assert.deepEqual([saved.width,saved.height,saved.pixels[0],saved.pixels[2],saved.pixels[81]],[80,72,17,23,37]);
scene.graphics.clip=[0,0,1,1];scene.graphics.surfaces.mix.pixels.fill(99);
sim.tholianBackgroundPaint(scene,{kind:'sprite',slot:24,id:0,rect:[0,0,2,2]});
assert.deepEqual([scene.graphics.surfaces.mix.pixels[0],scene.graphics.surfaces.mix.pixels[1],scene.graphics.surfaces.mix.pixels[640]],[17,99,99],'RestorePart respects the current dirty clip');

// Native departure XDissolve blocks Time. Modern raster yielding must retain
// that controller boundary, even when a job spans several presentation frames.
const blocking=create(),layer={};blocking.layer=layer;blocking.w=4;blocking.h=4;
blocking.tholianScene={layer,clock:0,accumulator:0,callbacks:{},graphics:{dirty:false,clear:true,output:{},dissolve:{}}};
let controllerCalls=0,dissolveCalls=0;
blocking.tholianDirectorTick=()=>{controllerCalls++;};
blocking.tholianDissolveTick=graphics=>{if(graphics.dissolve&&++dissolveCalls===2)graphics.dissolve=null;};
const g={drawImage(){}};
blocking.tholianSourceFrame(g,.05);assert.equal(controllerCalls,0);assert.equal(dissolveCalls,1);
blocking.tholianSourceFrame(g,.05);assert.equal(controllerCalls,0);assert.equal(dissolveCalls,2);
blocking.tholianSourceFrame(g,.05);assert.equal(controllerCalls,1);assert.equal(blocking.tholianScene.clock,150);
// Every original logical color and transparent sentinel must retain exact
// RGBA bytes when reusing ImageData, including an unaligned caller buffer.
{
 const palette=sim.data.webSource.palette,indices=[...palette.keys(),255,...palette.keys()].reverse(),
   source={width:indices.length,height:1,pixels:new Uint8Array(indices)},
   expected=new Uint8ClampedArray(indices.flatMap(i=>i===255?[0,0,0,0]:[...palette[i],255])),
   reused=new Uint8ClampedArray(indices.length*4),unaligned=new Uint8ClampedArray(new ArrayBuffer(indices.length*4+1),1);
 for(const output of[reused,unaligned]){
  output.fill(255);assert.equal(sim.tholianWebRgba(source,palette,output),output,'Reuse the provided ImageData buffer');
  assert.deepEqual(Array.from(output),Array.from(expected),'Packed conversion preserves source RGBA bytes');
 }
}
console.log('ok — Tholian exact packed RGBA, reusable ImageData, transparency, clipped masks, retained saved backgrounds and blocking dissolve boundary');
