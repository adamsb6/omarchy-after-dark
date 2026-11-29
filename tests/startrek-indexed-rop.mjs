import vm from'node:vm';import{readFileSync}from'node:fs';import assert from'node:assert/strict';import{createHash}from'node:crypto';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),data=read('all/art/startrek/space/index.json'),sampler=read('tools/data/space-zoom-sampling.json');
const window={addEventListener(){},AfterDark:{define(){},setting:(e,k)=>e.settings?.[k]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});sim.data=data;const paletteId='test-device-palette';
// Independently executed Windows8bpp GDI:21 completed primitive cases,
// three actual backgrounds. Aggregate unique byte triples contain no art.
const native=read('tests/fixtures/indexed-rop-native.json');let nativePixels=0;
for(const row of native.triples){
 const target={width:1,height:1,paletteId,indices:Uint8Array.of(native.targetIndex)},source={width:1,height:1,paletteId,indices:Uint8Array.of(row.orIndex),mask:Uint8Array.of(row.andIndex)};
 sim.indexedTwoRop(target,source);assert.equal(target.indices[0],row.output);nativePixels+=row.count;
}
assert.equal(nativePixels,native.pixels);assert.equal(nativePixels,67699);
// Exhaust every source/destination byte and both monochrome expansion values.
for(const mask of[0,255]){
 const source={width:256,height:256,paletteId,indices:Uint8Array.from({length:65536},(_,i)=>i&255),mask:new Uint8Array(65536).fill(mask)},
  target={width:256,height:256,paletteId,indices:Uint8Array.from({length:65536},(_,i)=>i>>8)};
 sim.indexedTwoRop(target,source);
 for(let i=0;i<65536;i++)assert.equal(target.indices[i],((i>>8)&mask)|(i&255));
}
assert.throws(()=>sim.indexedTwoRop({paletteId:'other'},{paletteId}),/palette/);
// Cropping and both flips use source coordinates before clipping.
const small={width:3,height:2,paletteId,indices:Uint8Array.from([1,2,3,4,5,6]),mask:new Uint8Array(6)};
for(const flipX of[false,true])for(const flipY of[false,true]){
 const target={width:2,height:2,paletteId,indices:new Uint8Array(4).fill(255)};sim.indexedTwoRop(target,small,-1,0,flipX,flipY);
 const expected=[];for(let y=0;y<2;y++)for(let x=0;x<2;x++)expected.push(small.indices[(flipY?1-y:y)*3+(flipX?1-x:x+1)]);
 assert.deepEqual(Array.from(target.indices),expected);
}
let pixels=0,hidden=0;
for(let factory=0;factory<2;factory++)for(let frame=0;frame<14;frame++){
 const raster=sim.spaceZoomRaster({factory,frame});assert.equal(raster.indices.length,raster.width*raster.height);
 assert.ok(Array.from(raster.mask).every(v=>v===0||v===255));
 for(const mask of[0,1]){
  const rgb=mask?Array.from(raster.mask).flatMap(v=>[v,v,v]):Array.from(raster.indices).flatMap(i=>raster.palette[i]);
  const expected=sampler.nativeBanks.find(r=>r.actor===factory&&r.mask===mask&&r.frame===frame);
  assert.equal(createHash('sha256').update(Uint8Array.from(rgb)).digest('hex'),expected.rgbSha256);pixels+=raster.width*raster.height;
 }
 for(let i=0;i<raster.indices.length;i++)hidden+=raster.mask[i]===255&&raster.indices[i]!==0;
}
assert.ok(hidden>0,'Preserve nonblack image data under white masks');
console.log(`ok —131072 device-index raster operations,${nativePixels} independent native primitive pixels, clip/flip and palette guards;${pixels} original native bank pixels;${hidden} hidden-color pixels retained`);

// A modern RGB background has no original device index. Its exact-color
// lookup must use the same first-entry policy as nearest matching, including
// duplicate black slots; selecting the last black changes a later index OR.
{
 const palette=Array.from({length:256},(_,i)=>[i,255,i]);palette[0]=[0,0,0];palette[1]=[1,0,0];palette[2]=[0,0,0];palette[3]=[0,1,0];
 const source={width:1,height:1,paletteId:'duplicate-RGB-device',palette,indices:Uint8Array.of(1),mask:Uint8Array.of(255)};let result;
 sim.indexedCanvasRop({canvas:{width:1,height:1},getImageData:()=>({data:Uint8ClampedArray.of(0,0,0,255)}),putImageData:output=>{result=output.data;}},source,0,0);
 assert.deepEqual(Array.from(result),[1,0,0,255]);
}
