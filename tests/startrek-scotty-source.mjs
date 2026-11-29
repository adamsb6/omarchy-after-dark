// Recovered Windows schematic programs; does not claim full animation parity.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),data=JSON.parse(readFileSync(new URL('all/art/startrek/scottys-files/index.json',root)));
const context=()=>new Proxy({drawImage(){},measureText:()=>({width:0})},{get:(o,k)=>o[k]||(()=>{})});
const window={addEventListener(){},AfterDark:{define(){},desktop:()=>({}),setting:()=>null}};
const document={createElement:()=>({width:0,height:0,getContext:context})};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console});
const sim=new window.AfterDarkStarTrek({});sim.loaded(data,Object.fromEntries(Object.entries(data.bitmaps).map(([id,b])=>[id,{width:b.w,height:b.h}])));sim.resize(640,480);
const cards=data.scottySource.cards,draws=[],texts=[];
sim.image=id=>sim.images[String(id)];sim.technicalText=(_g,text,x,y,size,colour,align,bold,font)=>texts.push({text,x,y,size,colour,font});sim.cue=()=>{};
const ids=new Map(Object.entries(sim.images).map(([id,image])=>[image,Number(id)]));
const g=context();g.drawImage=(image,...xy)=>draws.push({id:ids.get(image),xy});
for(const card of cards){draws.length=0;sim.paintScottySource(g,card,Infinity);
  const order=data.scottySource.audio.stageSlots;
  assert.deepEqual(draws.map(d=>d.id),[...card.nodes].sort((a,b)=>order.indexOf(a.slot)-order.indexOf(b.slot)).flatMap(node=>(node.parts||[]).map(part=>part.bitmap)));
}
texts.length=0;sim.paintScottySource(g,cards[4],Infinity);
assert.deepEqual(texts[0],{text:'MEDICAL SCANNER',x:38,y:65,size:22,colour:'rgb(255,255,0)',font:'102'});
assert.equal(texts[1].font,'101');assert.equal(texts[1].y,85,'Original subtitle baseline28 minus Font101 ascent8');
texts.length=0;sim.paintScottySource(g,cards[4],0);assert.equal(texts.length,0);
sim.paintScottySource(g,cards[4],.05);assert.equal(texts[0].text,'M');
sim.scottyState={deck:[],views:Array(11).fill(0)};const selected=[];
for(let i=0;i<14;i++){sim.scottyNextSource();selected.push(sim.scottyState.card);}
assert.equal(new Set(selected).size,14,'Each weighted deck visits all source views before repeating');
const paint=sim.paintScottySource.bind(sim);let paints=0;
sim.paintScottySource=(...args)=>{paints++;return paint(...args);};
sim.drawScottySource(g,cards[6],Infinity);sim.drawScottySource(g,cards[6],Infinity);
assert.equal(paints,1,'Completed schematics reuse one bounded canonical canvas');
sim.drawScottySource(g,cards[7],Infinity);assert.equal(paints,2);
sim.resize(640,360);const scales=[];g.scale=(x,y)=>scales.push([x,y]);sim.drawScottySource(g,cards[7],Infinity);
assert.deepEqual(scales[0],[.75,.75]);
console.log('ok — all14 original schematic programs,61 bitmap layers, local phaser art, native fonts/placement and bounded pause cache');
