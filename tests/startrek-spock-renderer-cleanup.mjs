import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),plain=v=>JSON.parse(JSON.stringify(v)),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});sim.mode='spock';sim.data=read('all/art/startrek/spock/index.json');sim.cue=()=>{};
const profile=sim.spockPaletteCreate(read('tools/data/spock-device-palette.json'));
let states=0;
for(const {input,output}of read('tests/fixtures/spock-cleanup-source.json').rows.filter(row=>row.input.background)){
 const scene=sim.spockSceneCreate(640,480,42),renderer=sim.spockRasterArena(scene,sim.spockRasterSurface(640,480,profile.paletteId),profile),events=[];
 scene.actor={action:input.kind==='drop'?8:0};let suppress=input.suppress;
 Object.defineProperty(scene,'suppress',{get:()=>suppress,set:value=>{suppress=value;events.push(['suppress',value]);}});
 for(const id of input.kind==='drop'?['flower','poof']:[input.kind]){
  if(input.kind==='drop'?input[id+'Added']:input.added)sim.spockGraphicsAdd(scene,id,id,[10,10,20,20]);
 }
 renderer.draw=()=>assert.equal(scene.suppress,1,'Source destructor guards all nested drawing');
 const remove=sim.spockGraphicsRemove,validate=sim.spockGraphicsValidate;let depth=0;
 sim.spockGraphicsRemove=(target,id,callbacks,drawExcluded)=>{
  events.push(['remove',id,+drawExcluded,target.suppress]);depth++;
  try{return remove.call(sim,target,id,callbacks,drawExcluded);}finally{depth--;}
 };
 sim.spockGraphicsValidate=(target,...args)=>{if(!depth)events.push(['validate',target.suppress]);return validate.call(sim,target,...args);};
 try{renderer.cleanup();}finally{sim.spockGraphicsRemove=remove;sim.spockGraphicsValidate=validate;}
 assert.deepEqual(events,output.events.filter(e=>e[0]!=='delete'),JSON.stringify(input));assert.equal(scene.suppress,output.suppress);assert.deepEqual(plain(scene.spriteBackground.sprites.map(s=>s.id)),['figure']);states++;
}
// Use actual typed drawing/services for the removed Nomad callback. Solid
// synthetic body pixels isolate lifecycle/RNG from native image sampling.
{
 const scene=sim.spockSceneCreate(640,480,42),renderer=sim.spockRasterArena(scene,sim.spockRasterSurface(640,480,profile.paletteId),profile),services=sim.spockRendererServices(renderer);
 renderer.services=services;scene.services=services;scene.present=1;sim.spockSceneRefreshFigure(scene);sim.spockSpritePose(scene.figure,0);
 const bank=sim.spockRasterBank;sim.spockRasterBank=(id,p)=>{const meta=sim.data.bitmaps[id],source=sim.spockRasterSurface(meta.w,meta.h,p.paletteId,15);source.mask=new Uint8Array(source.indices.length);return source;};
 try{
  sim.spockSceneActorCreate(scene,12,0,services);const prop=scene.actor.prop,[w,h]=sim.data.spockSource.nomad.composition.dimensions;
  prop.rect=[100,100,100+w,100+h];prop.x=100+Math.trunc(w/2);prop.y=100+Math.trunc(h/2);scene.clock=1000;prop.colorDeadline=scene.clock;
  renderer.move({id:'nomad',rect:prop.rect});renderer.validate();scene.clock=2000;
  const expected={...structuredClone(prop),seed:scene.seed,depth:scene.depth};sim.spockNomadDrawStep(expected,scene.clock,[]);
  const draw=sim.spockSceneNomadDraw;let draws=0;
  sim.spockSceneNomadDraw=(...args)=>{assert.equal(scene.suppress,1);draws++;return draw.apply(sim,args);};
  try{renderer.cleanup();}finally{sim.spockSceneNomadDraw=draw;}
  assert.equal(draws,1,'Original drawExcluded destructor requests exactly one final Nomad body/lamp draw');
  assert.equal(scene.seed,expected.seed,'The final removed draw must consume module RNG');assert.deepEqual(plain(prop.colors),expected.colors);assert.equal(prop.colorDeadline,expected.colorDeadline);assert.equal(scene.suppress,0);
 }finally{sim.spockRasterBank=bank;}
}
console.log(`ok —${states} original supported-background destructor guard/order cases, Flower-before-Poof, and exactly one actual removed-Nomad draw with source lamp RNG`);
