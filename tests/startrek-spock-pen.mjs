import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=JSON.parse(readFileSync(new URL('tests/fixtures/spock-pen-source.json',root)));
for(const row of proof.rows)assert.equal(sim.spockPenMode(row.input),row.output.events[0][2]);
for(const row of proof.copies){const [name,low,high]=row.output.events[0];assert.equal(name,row.stretch?'StretchBlt':'BitBlt');assert.equal(sim.spockCopyMode(row.mode),((high<<16)|low)>>>0);}
const target=sim.spockRasterSurface(4,2,'synthetic-device'),source=sim.spockRasterSurface(4,2,'synthetic-device');target.indices.fill(0x35);target.mode=6;target.pen=0;sim.spockRasterFill(target,[0,0,1,1]);assert.equal(target.indices[0],0xca,'Black NOT-XOR pen inverts the device index');
source.indices.fill(0);sim.spockRasterCopy(target,source,[1,0,2,1],[1,0,2,1],6);assert.equal(target.indices[1],0x35,'Black XOR transfer preserves the destination');sim.spockRasterCopy(target,source,[2,0,3,1],[2,0,3,1],2);assert.equal(target.indices[2],0xca,'Black NOT-XOR transfer differs from the pen table');
source.indices.set([0,255,0,255]);target.pen=0x42;sim.spockRasterStencil(target,source,[0,0,4,1],[0,1,4,2]);assert.deepEqual(Array.from(target.indices.slice(4)),[0x42,0x35,0x42,0x35]);
target.indices.set([1,2,3,4]);sim.spockRasterCopy(target,target,[0,0,3,1],[1,0,4,1],0);assert.deepEqual(Array.from(target.indices.slice(0,4)),[1,1,2,3]);
assert.throws(()=>sim.spockRasterCopy(target,source,[0,0,1,1],[0,0,2,2]),/sampling/);assert.throws(()=>sim.spockRasterStencil(target,{...source,paletteId:'another-device'},[0,0,1,1],[0,0,1,1]),/palette/);
const profile={paletteId:'synthetic-grayscale',palette:Array.from({length:256},(_,i)=>[i,i,i])},rgba=new Uint8ClampedArray([12,34,56,255,77,88,99,255]),screen=sim.spockRasterFromRgba(2,1,rgba,profile),mask=sim.spockRasterSurface(2,1,profile.paletteId,255);screen.pen=42;
sim.spockRasterStencil(screen,mask,[0,0,2,1],[0,0,2,1]);assert.deepEqual(Array.from(sim.spockRasterRgba(screen,profile)),Array.from(rgba),'White stencil retains arbitrary modern screenshot colors');
const saved=sim.spockRasterSurface(2,1,profile.paletteId);sim.spockRasterCopy(saved,screen,[0,0,2,1],[0,0,2,1],0);screen.mode=6;screen.pen=0;sim.spockRasterFill(screen,[0,0,1,1]);assert.deepEqual(Array.from(sim.spockRasterRgba(screen,profile).slice(0,4)),[221,221,221,255],'Inversion changes the nearest device index, not individual RGB channels');sim.spockRasterCopy(screen,saved,[0,0,2,1],[0,0,2,1],0);assert.deepEqual(Array.from(sim.spockRasterRgba(screen,profile)),Array.from(rgba),'Saved background restores untouched RGBA exactly');
console.log('ok — 8 original pen and16 copy/stretch mode requests, distinct XOR/NOT-XOR semantics, indexed inversion/stencil, overlapping copy and device/stretch guards');

const clipped=sim.spockRasterSurface(6,4,'clip-test',17),picture={width:3,height:2,paletteId:'clip-test',indices:new Uint8Array([1,2,3,4,5,6]),mask:new Uint8Array(6)};
clipped.clip=[2,1,4,3];clipped.origin=[1,1];sim.spockRasterSprite(clipped,picture,0,0,true);
assert.deepEqual(Array.from(clipped.indices),[17,17,17,17,17,17,17,17,2,1,17,17,17,17,5,4,17,17,17,17,17,17,17,17],'Target clipping preserves the mirrored source phase and DC origin');
const stretch=sim.spockRasterSurface(3,2,'clip-test');sim.spockRasterCopy(stretch,{...picture,origin:[0,0]},[0,0,3,2],[0,0,2,2],0,{x:[0,2],y:[0,1]});
assert.deepEqual(Array.from(stretch.indices),[1,3,0,4,6,0]);
clipped.pen=255;clipped.mode=0;sim.spockRasterFill(clipped,[-100,-100,100,100]);assert.equal(clipped.indices.filter(value=>value===255).length,4,'Fill honors the same original DC clip');
const lazyProfile={paletteId:'lazy-screenshot',palette:Array.from({length:256},(_,i)=>[i,i,i])},lazy=sim.spockRasterFromRgba(256,128,new Uint8ClampedArray(256*128*4).fill(73),lazyProfile),savedLazy=sim.spockRasterSurface(256,128,lazyProfile.paletteId);
sim.spockRasterCopy(savedLazy,lazy,[0,0,256,128],[0,0,256,128],0);
assert.equal(lazyProfile.rgbCache,undefined,'Capturing and saving a modern desktop does not quantize every screenshot color');
lazy.mode=6;lazy.pen=0;sim.spockRasterPoint(lazy,[31,17]);assert.equal(lazy.unquantized.reduce((sum,value)=>sum+value,0),256*128-1,'Only the pixel read by the indexed effect is quantized');
sim.spockRasterCopy(lazy,savedLazy,[0,0,256,128],[0,0,256,128],0);assert.deepEqual(Array.from(sim.spockRasterRgba(lazy,lazyProfile)),Array.from(savedLazy.rgba),'Saved screenshot restores exact RGBA and deferred device colors');
