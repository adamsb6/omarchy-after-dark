import assert from 'node:assert/strict';
import{createHash}from 'node:crypto';
import{readFileSync}from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),plain=v=>JSON.parse(JSON.stringify(v));
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
const ctx={fillRect(){},imageSmoothingEnabled:false};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document:{createElement:()=>({getContext:()=>ctx})},console});
const sim=new window.AfterDarkStarTrek({});sim.data=read('all/art/startrek/communications/index.json');
const snapshot=s=>plain({main:s.body.main,char:s.body.char,point:[s.body.x,s.body.y],clocks:[s.start,0,s.alertWait,s.typingWait],headerPhase:s.headerPhase});
const canonical=v=>Array.isArray(v)?v.map(canonical):v&&typeof v==='object'?Object.fromEntries(Object.keys(v).sort().map(k=>[k,canonical(v[k])])):v;
const hash=read('tools/startrek-comms-klingon.json');
hash.hashByByte.forEach((expected,byte)=>assert.equal(sim.commsKlingonHash(String.fromCharCode(byte)),expected,'original signed-char input'+byte));
for(const test of hash.cases)assert.equal(sim.commsKlingonHash(test.text),test.hash,'original mixed/CP1252/max-length hash');
assert.equal(sim.commsKlingonHash('A\0B'),sim.commsKlingonHash('A'),'original C terminator');
assert.equal(sim.commsKlingonHash('AbC123'),sim.commsKlingonHash('aBc123'),'ASCII lowercase helper');
let compared=0;
for(const test of read('tests/fixtures/comms-original-threads.json').filter(t=>t.style==='klingon30')){
 const state=sim.commsKlingonCreate(...test.size,test.message,0,1);
 assert.deepEqual(plain(state.bodyBounds),test.bounds);assert.deepEqual(plain(state.blank),test.blank);assert.deepEqual(plain(state.cue),test.cue);
 for(const frame of test.frames){const commands=[],threadState=sim.commsKlingonTick(state,frame.now,e=>commands.push(plain(e)));
  assert.equal(threadState,frame.threadState);assert.deepEqual(snapshot(state),frame.controller);assert.deepEqual(commands,frame.commands);compared++;
 }
}
const headings=new Set(),views=new Set();
for(const test of read('tests/fixtures/comms-klingon-replays.json')){
 const state=sim.commsKlingonCreate(test.width,test.height,test.message,0,test.seed),digest=createHash('sha256');headings.add(state.heading);views.add(test.width+'x'+test.height);
 assert.deepEqual(plain(state.bodyBounds),test.bounds,test.name+' bounds');assert.deepEqual(plain(state.blank),test.blank,test.name+' blank');assert.deepEqual(plain(state.cue),test.cue,test.name+' cue');
 for(let tick=0;tick<test.ticks;tick++){
  const now=tick*test.step,commands=[],threadState=sim.commsKlingonTick(state,now,e=>commands.push(plain(e)));
  digest.update(JSON.stringify(canonical({now,threadState,controller:snapshot(state),commands}))+'\n');compared++;
 }
 assert.equal(digest.digest('hex'),test.traceSHA256,test.name+' complete source trace');assert.notEqual(state.doneAt,null);
 assert.equal(state.alertWait,0,'Zap skips the incoming alert');
}
assert.equal(headings.size,5);assert.ok(views.size>=5);
// Production normalization also covers the9-second restart boundary.
sim.mode='communications';sim.layer={};sim.w=640;sim.h=480;sim.cue=()=>{};sim.commsKlingonPaint=()=>{};sim.drawCommsKlingon=()=>{};
sim.commsDirectorEpoch=()=>0;
sim.setting=(k,f)=>({'style':'Zap Klingon 30','message':'Neutral Zone'}[k]??f);
const create=sim.commsKlingonCreate.bind(sim),states=[];
for(const hz of [30,60,144]){
 sim.index=0;sim.commsKlingonScene=null;sim.commsKlingonCreate=(w,h,text,now=0)=>create(w,h,text,now,1);
 sim.communications({},0);for(let frame=0;frame<hz*10;frame++)sim.communications({},1/hz);
 states.push({index:sim.index,clock:sim.commsKlingonScene.clock,state:snapshot(sim.commsKlingonScene)});
}
assert.deepEqual(states[0],states[1]);assert.deepEqual(states[1],states[2]);assert.equal(states[0].index,1);assert.equal(states[0].clock,920);
console.log(`ok — ${compared} original Klingon states/ordered commands,256 signed-byte hashes,CP1252,small views and30/60/144Hz restart parity`);
