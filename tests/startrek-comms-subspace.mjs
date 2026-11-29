import assert from 'node:assert/strict';
import {createHash}from 'node:crypto';
import {readFileSync}from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),plain=v=>JSON.parse(JSON.stringify(v));
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
const ctx={fillRect(){},imageSmoothingEnabled:false};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document:{createElement:()=>({getContext:()=>ctx})},console});
const sim=new window.AfterDarkStarTrek({});sim.data=read('all/art/startrek/communications/index.json');
const random=initial=>{let seed=initial;return()=>{seed=(Math.imul(seed,0x015a4e35)+1)>>>0;return(seed>>>16)&32767;};};
const snapshot=s=>plain({main:s.body.main,char:s.body.char,point:[s.body.x,s.body.y],clocks:[s.start,0,s.alertWait,s.typingWait],headerPhase:s.headerPhase});
const canonical=value=>Array.isArray(value)?value.map(canonical):value&&typeof value==='object'?
 Object.fromEntries(Object.keys(value).sort().map(key=>[key,canonical(value[key])])):value;
const make=test=>sim.commsSubspaceCreate(test.width??test.size[0],test.height??test.size[1],test.message,test.style==='subspace10'?'101':'103',0,random(test.seed??1));
let compared=0;
for(const test of read('tests/fixtures/comms-original-threads.json').filter(t=>t.style.startsWith('subspace'))){
 const state=make(test);assert.deepEqual(plain(state.bodyBounds),test.bounds);assert.deepEqual(plain(state.blank),test.blank);assert.deepEqual(plain(state.cue),test.cue);
 for(const frame of test.frames){
  const commands=[],threadState=sim.commsSubspaceTick(state,frame.now,event=>commands.push(plain(event)));
  assert.equal(threadState,frame.threadState);assert.deepEqual(snapshot(state),frame.controller,test.style+' state at'+frame.now);
  assert.deepEqual(commands,frame.commands,test.style+' original drawing/audio order at'+frame.now);compared++;
 }
 assert.equal(state.heading,'URGENT');assert.ok(state.doneAt!==null);
}
const replays=read('tests/fixtures/comms-subspace-replays.json'),headings=new Set(),alerts=new Set();
for(const test of replays){
 const state=make(test),hash=createHash('sha256');headings.add(state.heading);alerts.add(state.alertWait);
 assert.deepEqual(plain(state.bodyBounds),test.bounds);assert.deepEqual(plain(state.blank),test.blank);assert.deepEqual(plain(state.cue),test.cue);
 for(let tick=0;tick<test.ticks;tick++){
  const now=tick*test.step,commands=[],threadState=sim.commsSubspaceTick(state,now,event=>commands.push(plain(event)));
  hash.update(JSON.stringify(canonical({now,threadState,controller:snapshot(state),commands}))+'\n');compared++;
 }
 assert.equal(hash.digest('hex'),test.traceSHA256,test.name+' complete original trace');
 assert.ok(state.doneAt!==null,test.name+' completes real wrapped final line');
}
assert.equal(headings.size,5,'All five source classifications');assert.deepEqual([...alerts].sort((a,b)=>a-b),[0,1352]);
// The public wrapper must preserve source states across real display rates.
sim.mode='communications';sim.layer={};sim.w=640;sim.h=480;sim.index=0;sim.cue=()=>{};sim.commsSubspacePaint=()=>{};sim.drawCommsSubspace=()=>{};
sim.setting=(key,fallback)=>({'style':'Subspace 24','message':'Neutral Zone'}[key]??fallback);
const create=sim.commsSubspaceCreate.bind(sim),states=[];
for(const hz of [30,60,144]){
 sim.commsSubspaceScene=null;sim.commsSubspaceCreate=(w,h,text,id,now=0)=>create(w,h,text,id,now,random(1));
 sim.commsSubspace({},0);for(let frame=0;frame<hz*10;frame++)sim.commsSubspace({},1/hz);
 states.push(snapshot(sim.commsSubspaceScene));
}
assert.deepEqual(states[0],states[1]);assert.deepEqual(states[1],states[2]);
console.log(`ok — ${compared} original Subspace state/ordered-command frames, five classifications, both alert branches and30/60/144Hz production parity`);
