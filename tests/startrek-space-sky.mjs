import vm from'node:vm';import{readFileSync}from'node:fs';import{createHash}from'node:crypto';import assert from'node:assert/strict';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),data=read('all/art/startrek/space/index.json'),fixture=read('tests/fixtures/space-sky-source.json');
const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');let random=()=>.25;
const math=Object.create(Math);math.random=()=>random();
const context=()=>new Proxy({createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),measureText:()=>({width:1})},{get:(o,k)=>o[k]??(()=>{})});
const document={createElement:()=>{const c={width:0,height:0};const g=context();g.putImageData=p=>{c.pixels=p.data;};c.getContext=()=>g;return c;}};
const window={addEventListener(){},AfterDark:{define(){},setting:(e,k)=>e.settings[k]??null,desktop:()=>({})}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console,Math:math});
const make=(settings={})=>{const s=new window.AfterDarkStarTrek({settings:{module:'space',ships:'none',nebulae:'3',...settings}});s.loaded(data,{});s.resize(640,480);s.cue=()=>{};return s;};
const sim=make();assert.equal(data.spaceSource.sourceSha256,fixture.sourceHashes['SPACE.AD']);
let layouts=0,calls=0;
for(let bits=0;bits<256;bits++)for(let tail=0;tail<8;tail++){
 const main=sim.spaceCloudLayout(bits),copies=main.copies.slice(),regions=main.regions.slice(),draws=[0xf22,0x1087,0x10bc];
 if(bits&128){const e=sim.spaceCloudTail(main,tail);copies.push(e);regions.unshift(e.rect);draws.push(0x14d5);}
 assert.equal(hash({copies,regions,draws}),fixture.cloudLayouts[bits][tail],`Original15 layout${bits}/${tail}`);layouts++;
}
for(const p of fixture.profiles){
 const state={...structuredClone(p.initial),width:p.width,height:p.height,nebulae:p.nebulae,clouds:[]};
 for(const row of p.rows){
  const copies=sim.spaceSkyCloud(state);assert.equal(hash({seed:state.seed,phase:state.phase,count:state.count,regions:state.regions}),hash(row.state));assert.equal(hash(copies),hash(row.copies));calls++;
 }
}
const s={...structuredClone(fixture.starInitial),width:640,height:480,stars:[]};
for(const row of fixture.stars){
 const star=sim.spaceSkyStar(s),pick={seed:s.seed,phase:s.phase,starCount:s.starCount,target:s.target,colour:s.colour,offset:s.offset,regions:s.regions};
 assert.equal(hash(pick),hash(row.state));assert.equal(row.events.length,1);const e=row.events[0];assert.equal(hash(star.rect),hash(e.rect));
 if(star.inside){assert.equal(e.kind,star.mask?'copyMask':'copy');assert.equal(hash(e.source),hash(fixture.starRects[6*s.colour+star.bitmap-40]));}
 else{
  assert.equal(e.kind,'imagePalette');assert.equal(Number(e.bitmap),star.bitmap);
  const pixels=sim.spaceIndexed(star.bitmap,0,star.offset).pixels,indices=data.spaceSource.indexedImages[star.bitmap].pixels;
  for(let i=0;i<indices.length;i++){const rgb=e.colours[Number.parseInt(indices[i],16)];assert.deepEqual([...pixels.slice(i*4,i*4+4)],[...rgb.map(v=>v>>8),255]);}
 }
}
// Source star43 contains distinct13/14 black indices in its embedded palette;
// dynamic colourization must retain them, including opaque background pixels.
assert.equal(data.spaceSource.indexedImages['43'].pixels[0],'e');
assert.deepEqual([...sim.spaceIndexed(43,0,0).pixels.slice(0,4)],[17,17,17,255]);
const generated=sim.spaceGenerateSky(1992,640,480,3);assert.equal(generated.starCount,229+19);
assert.equal(generated.stars.length,generated.starCount);assert.ok(generated.clouds.length<=18);
random=()=>.75;const comet=make({ships:'1',nebulae:'none'}),cues=[];comet.cue=id=>cues.push(id);comet.space(context(),0);
assert.equal(comet.people[0].id,3005);assert.deepEqual(cues,[1007]);comet.space(context(),.1);assert.deepEqual(cues,[1007]);
const empty=make({ships:'none',nebulae:'none'});empty.cue=id=>{throw Error('Empty sky emitted ship cue'+id)};empty.space(context(),0);
assert.equal(empty.people.length,0);assert.equal(empty.lastSpaceSky.state.clouds.length,0);
console.log(`ok — ${layouts} original cloud layouts,${calls} placement/rejection calls across48 profiles,260 exact star/RNG/palette/framebank updates, indexedRGBA and conditionalcomet cue`);
