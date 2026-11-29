import vm from'node:vm';
import{readFileSync}from'node:fs';
import{createHash}from'node:crypto';
import assert from'node:assert/strict';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),
 data=read('all/art/startrek/space/index.json'),proof=read('tools/data/space-borg-native.json'),
 window={addEventListener(){},AfterDark:{define(){},setting:(e,k)=>e.settings?.[k]??null,desktop:()=>({})}},
 document={createElement:()=>({getContext:()=>new Proxy({},{get:()=>()=>{}})})};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console});
const sim=new window.AfterDarkStarTrek({settings:{module:'space'}});sim.loaded(data,{});sim.resize(640,480);
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const banks=[0,1,2].map(borgPhase=>sim.spaceBorgRaster({borgPhase}));
assert.equal(new Set(proof.devicePalette.map(c=>c.join(','))).size,86);
let pixels=0,hidden=0;
for(let phase=0;phase<3;phase++){
 const bank=banks[phase],expected=proof.nativeFrames[phase];
 assert.equal(sha(bank.indices),expected.indicesSha256);assert.equal(sha(bank.mask),expected.maskSha256);
 const count=bank.mask.reduce((n,m,i)=>n+Number(m===255&&bank.indices[i]!==0),0);
 assert.equal(count,[598,298,276][phase]);hidden+=count;
}
for(const expected of proof.nativeComposites){
 const bank=banks[expected.frame],{width,height}=bank,bg=expected.backgroundIndex,
  target={width,height,paletteId:bank.paletteId,indices:new Uint8Array(width*height).fill(bg)};
 sim.indexedTwoRop(target,bank,0,0);
 assert.equal(sha(target.indices),expected.indicesSha256);
 const rgba=new Uint8ClampedArray(width*height*4),color=proof.devicePalette[bg];
 for(let i=0;i<width*height;i++)rgba.set([...color,255],i*4);
 const g={canvas:{width,height},getImageData:(x,y,w,h)=>{assert.deepEqual([x,y,w,h],[0,0,width,height]);return{data:rgba};},
  putImageData:(image,x,y)=>{assert.equal(image.data,rgba);assert.deepEqual([x,y],[0,0]);}};
 // Exercise the production painter and Canvas adapter, not just the formula.
 sim.spaceShipPaint(g,{factory:8,active:1,borgPhase:expected.frame,rect:[0,0,width,height]},{seed:0},0);
 const rgb=Uint8Array.from(rgba.filter((_,i)=>i%4!==3));
 assert.equal(sha(rgb),expected.rgbSha256,`native frame${expected.frame}/background${bg}`);
 assert.ok(rgba.every((v,i)=>i%4!==3||v===255));pixels+=width*height;
}
assert.equal(pixels,25584);assert.equal(hidden,1172);
console.log(`ok — Borg3 native cached planes and9 original GDI composites: ${pixels} pixels, ${hidden} hidden-color pixels retained; duplicate palette first-index compatibility explicit`);
