import assert from 'node:assert/strict';
import {createHash}from 'node:crypto';
import {readFileSync}from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=path=>JSON.parse(readFileSync(new URL(path,root))),plain=value=>JSON.parse(JSON.stringify(value));
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document:{},console});
const sim=new window.AfterDarkStarTrek({});sim.data=read('all/art/startrek/communications/index.json');
const random=initial=>{let seed=initial;return()=>{seed=(Math.imul(seed,0x015a4e35)+1)>>>0;return(seed>>>16)&32767;};};
const snapshot=s=>plain({main:s.main,char:s.char,point:[s.x,s.y],phase:s.phase,direction:s.direction,gag:s.gag,gagStarted:s.gagStarted,
 hortaFrame:s.hortaFrame,redshirtFrame:s.redshirtFrame,horta:s.horta,redshirt:s.redshirt,
 clocks:[s.hortaInterval,s.redshirtInterval,s.hortaLast,s.redshirtLast,s.soundLast,s.soundWait]});
const fixture=read('tests/fixtures/comms-original-threads.json').find(row=>row.style==='horta22');
const initial=sim.commsHortaCreate(...fixture.size,fixture.message,0,random(1));assert.deepEqual(plain(initial.bounds),fixture.bounds);
for(const frame of fixture.frames){
 const commands=[];sim.commsHortaTick(initial,frame.now,event=>commands.push(plain(event)));
 assert.deepEqual(snapshot(initial),frame.controller,'Original Horta state at'+frame.now);
 assert.deepEqual(commands,frame.commands,'Original Horta drawing/audio order at'+frame.now);
}
assert.deepEqual(Array.from(initial.background.sprites,s=>s.id),['redshirt','horta'],'Actual original49 constructor list order');
const comma=initial.visible.find(row=>row.glyph===',');
assert.equal(comma.clip[3],181,'Original47 final screen copy stops at the dirty sprite baseline');
assert.ok(comma.rect[3]>comma.clip[3],'Glyph scratch descenders are not copied outside the invalid rectangle');
// Canonical per-frame digests retain complete original controllers and ordered
// drawing/Stop/Play commands without checking in15,000 repetitive frame objects.
const canonical=value=>Array.isArray(value)?value.map(canonical):value&&typeof value==='object'?
 Object.fromEntries(Object.keys(value).sort().map(key=>[key,canonical(value[key])])):value;
const replays=read('tests/fixtures/comms-horta-replays.json');
for(const test of replays){
 const state=sim.commsHortaCreate(test.width,test.height,test.message,0,random(test.seed)),hash=createHash('sha256');
 assert.deepEqual(plain(state.bounds),test.bounds);
 for(let tick=0;tick<test.ticks;tick++){
  const now=tick*test.step,commands=[];sim.commsHortaTick(state,now,event=>commands.push(plain(event)));
  const frame={now,threadState:state.main===0?0:1,controller:snapshot(state),commands};
  hash.update(JSON.stringify(canonical(frame))+'\n');
 }
 assert.equal(hash.digest('hex'),test.traceSHA256,test.name+' entire original trace');
 assert.notEqual(state.doneAt,null,'Natural original final-line completion');
}
// Mirrored source-strip coordinates retain the original-1 left edge. Clip
// that source pixel and translate the destination, without changing state.
{
 const image={width:144,height:24},calls=[],atlas=sim.commsHortaAtlas;
 sim.commsHortaAtlas=()=>({horta:[image,image],redshirt:[image,image]});
 sim.drawCommsHorta({fillRect(){},drawImage:(...args)=>calls.push(args)},
  {width:640,height:480,visible:[],direction:0,horta:{image:[-1,0,49,24],rect:[10,10,60,34]},redshirt:{image:[0,0,29,33],rect:[-29,0,0,33]}});
 assert.deepEqual(calls,[[image,0,0,49,24,11,10,49,24]]);
 sim.commsHortaAtlas=atlas;
}
// Production20ms caller-clock normalization is independent of display refresh.
sim.mode='communications';sim.layer={};sim.w=640;sim.h=480;sim.index=0;
sim.setting=(name,fallback)=>({'style':'Hortavetica 22','message':'Neutral Zone'}[name]??fallback);
sim.drawCommsHorta=()=>{};sim.cue=()=>{};
const states=[];
for(const hz of [30,60,144]){
 sim.commsHortaScene=null;const create=sim.commsHortaCreate.bind(sim);
 sim.commsHortaCreate=(w,h,text,now)=>create(w,h,text,now,random(1));
 sim.commsHorta({},0);for(let frame=0;frame<hz*10;frame++)sim.commsHorta({},1/hz);
 states.push(snapshot(sim.commsHortaScene));sim.commsHortaCreate=create;
}
assert.deepEqual(states[0],states[1]);assert.deepEqual(states[1],states[2]);
console.log(`ok —1,000 exact Horta frame comparisons,${replays.reduce((sum,test)=>sum+test.ticks,0)} complete original replay frames and30/60/144Hz production parity`);
