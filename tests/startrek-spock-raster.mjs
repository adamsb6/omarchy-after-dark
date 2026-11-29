import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),native=JSON.parse(readFileSync(new URL('tools/data/spock-gdi-sampling.json',root)));
let count=0;
for(const row of native.primitives){
 const mode=Array.from({length:8},(_,i)=>sim.spockPenMode(i)).indexOf(row.rop2);
 if(mode<0)continue; // Native diagnostic R2_NOT/BLACK/WHITE are outside Spock's enum.
 const target=sim.spockRasterSurface(row.width,row.height,'native-binary-device',255);target.mode=mode;target.pen=row.inputRGB?.[0]??0;
 if(row.kind==='ellipse')sim.spockRasterFrameEllipse(target,[0,0,8,8]);
 else if(row.kind==='line')sim.spockRasterLine(target,...row.line);
 else sim.spockRasterPoint(target,[3,3]);
 assert.deepEqual(Array.from(target.indices,value=>value===0?1:0),row.ink,`${row.context} native case${row.case}`);count++;
}
// Clipping cannot restart a line or its endpoint phase. The ellipse uses the
// actual native outline rather than browser antialiasing or a filled oval.
const target=sim.spockRasterSurface(12,12,'native-binary-device',255);target.clip=[3,3,9,9];target.mode=6;target.pen=0;sim.spockRasterLine(target,[-4,-4],[12,12]);
assert.deepEqual(Array.from(target.indices).flatMap((value,i)=>value===0?[[i%12,Math.floor(i/12)]]:[]),[[3,3],[4,4],[5,5],[6,6],[7,7],[8,8]]);
assert.throws(()=>sim.spockRasterLine(target,[0,0],[2,3]),/qualification/);assert.throws(()=>sim.spockRasterFrameEllipse(target,[0,0,9,8]),/qualification/);
// Keep all monochrome source rows/columns until the original cache upload is
// sampled. A different-size mask must never be silently cropped into alpha.
const separate=sim.spockRasterDecode({w:2,h:1,maskWidth:3,maskHeight:1,indices:'1020',mask:'a0'},'independent-planes');
assert.equal(separate.mask.length,3);assert.throws(()=>sim.spockRasterSample(separate),/qualified cache/);
const combined=sim.spockRasterSample(separate,{width:2,height:1,color:{x:[0,1],y:[0]},mask:{x:[0,2],y:[0]}});
assert.deepEqual(Array.from(combined.indices),[16,32]);assert.deepEqual(Array.from(combined.mask),[255,255]);
console.log(`ok — ${count} directly measured native screen/DDB primitives, endpoint/clipping phase and independent color/mask upload guards`);
const metadata=JSON.parse(readFileSync(new URL('all/art/startrek/spock/index.json',root))),art=JSON.parse(readFileSync(new URL('tools/data/spock-nomad-native-bank.json',root)));
sim.data=metadata;const profile=sim.spockPaletteCreate(metadata.spockSource.raster.profile),body=sim.spockRasterBank(3006,profile),original=Buffer.from(art.colorIndicesHex,'hex'),mono=Buffer.from(art.maskBitsHex,'hex');
assert.equal(body.width,26);assert.equal(body.height,104);assert.deepEqual(Array.from(body.indices),Array.from(original),'The original cached device bytes survive import without RGB rematching');
let hidden=0;
for(let y=0;y<104;y++)for(let x=0;x<26;x++){
 const p=y*26+x,mask=mono[y*art.maskStride+(x>>3)]&(128>>(x&7))?255:0;assert.equal(body.mask[p],mask);if(mask&&body.indices[p])hidden++;
}
assert.equal(hidden,65,'Native cache sampling creates visible ROP contributions under white mask pixels');
for(const background of [0,23,232,255]){
 const screen=sim.spockRasterSurface(26,104,profile.paletteId,background);sim.spockRasterSprite(screen,body,0,0);
 assert.deepEqual(Array.from(screen.indices),Array.from(original,(color,p)=>(background&body.mask[p])|color),'Native two-pass index composition preserves device-index semantics');
}
console.log('ok — all2704 native cached Nomad color/mask pixels,65 hidden-color mask contributions and four indexed backgrounds');

// Original4:35df/36ba saves/restores the destination pen around Nomad lamps.
// Keeping the last lamp color would change subsequent monochrome expansion.
{
 const scene=sim.spockSceneCreate(640,480,42);scene.x=320;scene.y=160;scene.present=1;sim.spockSceneRefreshFigure(scene);sim.spockSpritePose(scene.figure,0);
 const screen=sim.spockRasterSurface(640,480,profile.paletteId),renderer=sim.spockRasterArena(scene,screen,profile),services=sim.spockRendererServices(renderer);renderer.services=services;scene.services=services;
 sim.spockSceneActorCreate(scene,12,0,services);scene.clock=1;const mix=renderer.surface('mix');mix.pen=23;mix.mode=2;
 renderer.draw({id:'nomad',to:'mix'},scene,services);assert.equal(mix.pen,23);assert.equal(mix.mode,2,'Source Nomad drawing restores incoming pen/mode');
}
