// Behavioural regressions for changes grounded in the original 1992 footage.
// Reference URLs, watched timestamps and inferred limits are in docs/star-trek.md.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const root=new URL('../',import.meta.url);
const records=[];
const ctx=()=>new Proxy({
  measureText:value=>({width:String(value).length*7}),
  createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),
  getImageData:(_x,_y,w,h)=>({data:new Uint8ClampedArray(w*h*4)}),
  drawImage(){},
}, {get:(target,key)=>key in target?target[key]:(...args)=>records.push([key,...args])});
const document={createElement:()=>({width:0,height:0,getContext:()=>ctx()})};
const window={addEventListener(){},AfterDark:{define(){},setting:(el,key)=>el.settings[key]??null,desktop:()=>({})},AfterDarkAudio:{effect:()=>Promise.resolve(true),catalog:()=>[]}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console});
function fixture(slug,settings={}) {
  const data=JSON.parse(readFileSync(new URL(`all/art/startrek/${slug}/index.json`,root)));
  const sim=new window.AfterDarkStarTrek({settings:{...data.defaults,...settings,module:slug}});
  const images=Object.fromEntries(Object.entries(data.bitmaps).map(([id,meta])=>[id,{width:meta.w,height:meta.h}]));
  sim.loaded(data,images);sim.resize(640,360);
  const draws=[],texts=[];
  sim.draw=(_g,id,x,y,options={})=>draws.push({id:Number(id),x,y,options});
  sim.technicalText=(_g,text)=>texts.push(String(text));
  return {sim,data,draws,texts,g:ctx()};
}
{
  const {sim,draws,texts,g}=fixture('sickbay');
  sim.sickbayText=(_g,text)=>texts.push(String(text));
  sim.sickbayChooseProfile=()=>112;
  sim.sickbay(g,0);
  for(let frame=1;frame<=750;frame++){sim.t=sim.stateTime=frame/50;sim.sickbay(g,.02);}
  for(let id=1011;id<=1016;id++)assert.ok(draws.some(draw=>draw.id===id),`Sickbay scale ${id}`);
  assert.ok(draws.some(draw=>draw.id===1006||draw.id===1007),'Original red lamps');
  assert.ok(texts.some(text=>text.trim()==='DIAGNOSIS:')&&texts.some(text=>text.includes('ZIENITE POISONING')),'Original profile tag selects its named diagnostic resource');
  assert.ok(!texts.some(text=>/VITAL SIGNS NOMINAL|BIOFUNCTION MONITOR/.test(text)),'No invented panel title/status');
}
{
  const {sim,data,g}=fixture('scottys-files');sim.resize(640,480);
  const images=new Map(Object.entries(sim.images).map(([id,image])=>[image,Number(id)])),draws=[];
  sim.image=id=>sim.images[String(id)];g.drawImage=(image,...xy)=>draws.push({id:images.get(image),xy});
  const cards=data.scottySource.cards;assert.equal(cards.length,14);
  sim.paintScottySource(g,cards[7],Infinity);
  assert.deepEqual(draws.find(draw=>draw.id===2933).xy,[107,250]);
  assert.deepEqual(draws.find(draw=>draw.id===2935).xy,[149,283]);
  const parts=card=>card.nodes.flatMap(node=>(node.parts||[]).map(part=>part.bitmap));
  assert.deepEqual(parts(cards[11]),[2946,2947,2948],'Klingon views remain separate original programs');
  assert.deepEqual(parts(cards[3]),[2875,2876,2877]);
  assert.deepEqual(parts(cards[6]),[2200,2201,2202,2203,2204,2205],'Original local phaser art replaces the false missing-art trace');
  for(const card of cards)for(const id of parts(card))assert.ok(sim.images[id],'Every source program has original art');
}
{
  const {sim,draws,g}=fixture('space',{ships:'none',nebulae:'3'});
  sim.space(g,0);const canvas=sim.lastSpaceSky.canvas;
  assert.ok(sim.lastSpaceSky.state.stars.some(star=>star.bitmap===43),'Original cross-shaped star sampler');
  draws.length=0;sim.space(g,.1);
  assert.equal(sim.lastSpaceSky.canvas,canvas);assert.equal(draws.length,0,'Stationary sky is cached');
  sim.resize(960,720);sim.space(g,0);assert.notEqual(sim.lastSpaceSky.canvas,canvas,'Sky changes with stage aspect');
}
{
  const {sim,g}=fixture('spock'),outputs=[];
  sim.spockSourceEpoch=()=>42;g.drawImage=(image,...rect)=>outputs.push({image,rect});
  sim.spock(g,0);const scene=sim.sourceSpockScene;
  assert.ok(scene?.actor,'Production Spock starts its original selector/actor constructor');
  assert.equal(scene.history[0],scene.current);assert.equal(scene.actor.action,scene.current);
  assert.equal(scene.bankAlignment,true,'Native bank geometry is the production profile');
  assert.equal(sim.firstSpockPresentation,undefined,'Production entry no longer starts the recorded-video slideshow');
  const output=scene.output;for(let frame=0;frame<60;frame++)sim.spock(g,1/60);
  assert.equal(sim.sourceSpockScene,scene);assert.equal(scene.clock,1042);assert.equal(scene.output,output);
  assert.ok(outputs.every(draw=>draw.image===output&&draw.rect.join(',')==='0,0,640,360'),'Retained output uses the logical source viewport');
  const seed=scene.seed;sim.stateTime=90;sim.spock(g,0);
  assert.equal(scene.clock,1042);assert.equal(scene.seed,seed,'Display age does not select a fixed Nomad encounter');
}
{
  const {sim,g}=fixture('tholian-web');
  records.length=0;sim.tholian_web(g,0);
  const scene=sim.tholianScene,output=scene.graphics.output;
  assert.deepEqual(Array.from(scene.graphics.byId.keys()),[2,1,0],'Original sprite order');
  assert.equal(scene.graphics.surfaces.screen.pixels.length,640*360,'Native resolution indexed framebuffer');
  for(let frame=0;frame<120;frame++)sim.tholian_web(g,1/60);
  assert.equal(sim.tholianScene,scene,'Controller persists across animation frames');
  assert.equal(scene.graphics.output,output,'Cached output canvas');
  assert.equal(scene.clock,scene.now,'Source Time advances independently of display refresh');
  assert.equal(scene.accumulator<1e-6,true,'Display frames consume forty explicit50ms callbacks');
  assert.equal(records.filter(([op])=>op==='ellipse'||op==='lineTo').length,0,'Original texture stamps replace invented web geometry');

}
{
  const {sim,g}=fixture('tribbles',{reproduce:'Never',klingon:'Never'});
  // Pin the source seed: the final pile depends on random trajectories
  // and source clears, so this bounded rendering regression must be repeatable.
  const create=sim.tribblesCreate.bind(sim);sim.tribblesCreate=options=>create({...options,seed:1234});
  for(let i=0;i<200;i++){sim.t+=.1;sim.stateTime+=.1;sim.tribbles(g,.1);}
  const state=sim.tribblesScene;
  assert.equal(state.actors.length,7,'Original allocates five adults and two child slots');
  assert.equal(state.clock,20000,'Original state calls use explicit50ms cadence');
  assert.ok(state.minimum<state.floor,'Never still drops/stamps adults into the original height field');
  assert.ok(state.actors.slice(5).every(actor=>actor.phase===0),'Never disables children');
  assert.ok(state.order.every(id=>id<3),'Only the first three adults enter the original background list');
}
console.log('ok — original last-eight monitor/schematics/stars/body joins/web/piles and cached sky regressions');
