import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),plain=v=>JSON.parse(JSON.stringify(v));
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document:{createElement:()=>({getContext:()=>({})})},console});
const sim=new window.AfterDarkStarTrek({});sim.data=read('all/art/startrek/communications/index.json');
const digest=value=>createHash('sha256').update(JSON.stringify(value)).digest('hex');
const arithmetic=read('tests/fixtures/comms-beam-arithmetic.json');
for(const a of arithmetic.stencil){
 const s={rect:[3,5,11,11],count:a.n,start:4,offset:10,random:sim.commsBorlandRandom(a.before)};
 assert.equal(sim.commsBeamStencil(s,...a.point),a.value);assert.equal(s.random.seed,a.after);
}
for(const a of arithmetic.biased){const random=sim.commsBorlandRandom(a.before);assert.equal(sim.commsBeamBiased(random,a.bias),a.value);assert.equal(random.seed,a.after);}
const coreSnapshot=s=>({rng:s.random.seed,pending:s.pending,clock:s.clock,threshold:s.threshold,count:s.count,start:s.start,offset:s.offset,
 perGroup:s.perGroup,groups:s.groups,reveal:s.reveal,frames:s.frames});
let compared=0;
for(const c of read('tests/fixtures/comms-beam-palette.json').cases){
 const values=c.initial.palette,palette=Array.from({length:values.length/3},(_,i)=>values.slice(i*3,i*3+3));
 const s=sim.commsBeamCoreCreate(...c.size,c.seed,c.reveal,palette,[3,5,3+c.size[0],5+c.size[1]]);
 assert.deepEqual(plain(coreSnapshot(s)),c.initial.state);assert.deepEqual(plain(s.pixels),c.initial.pixels);
 for(const frame of c.frames){
  const result=sim.commsBeamCoreTick(s,frame.now);assert.equal(result.result,frame.result);
  assert.deepEqual(plain(coreSnapshot(s)),frame.state);assert.equal(result.updates.length,frame.palettes);assert.equal(digest(result.updates),frame.paletteSHA256);compared++;
 }
}
const pageSnapshot=s=>({rng:s.random.seed,main:s.main,char:0,point:s.point,phase:s.phase,clocks:[s.start,s.interval,s.started]});
const commands=events=>events.filter(e=>['text','cue'].includes(e.kind)).map(({canvas,...e})=>e);
for(const path of ['tests/fixtures/comms-beam-page.json','tests/fixtures/comms-beam-page10.json']){
 const page=read(path),fontId=page.style==='beam10'?'101':'103',s=sim.commsBeamCreate(...page.size,page.message,fontId,1);
 assert.deepEqual(plain(s.bounds),page.bounds);assert.deepEqual(plain(commands(s.commands)),commands(page.cue));assert.equal(page.idleMilliseconds,3000);
 for(const frame of page.frames){
  const result=sim.commsBeamTick(s,frame.now);assert.equal(result.threadState,frame.threadState);
  assert.deepEqual(plain(pageSnapshot(s)),frame.controller);assert.deepEqual(plain(result.commands),commands(frame.commands));
  assert.equal(result.updates.length,frame.palettes);assert.equal(digest(result.updates),frame.paletteSHA256);compared++;
 }
 assert.equal(s.phase,4);assert.notEqual(s.doneAt,null);
 assert.deepEqual(plain(s.texturePixels),page.rasterProof.texturePixels,'original eight-row texture survives removal');
}
// The compatibility callback clock is independent of the monitor refresh rate,
// including the source3000ms restart and both exclusive-channel cue points.
sim.mode='communications';sim.layer={};sim.w=640;sim.h=480;sim.drawCommsBeam=()=>{};
sim.commsDirectorEpoch=()=>0;
sim.setting=(k,f)=>({'style':'Beam 24','message':'Neutral Zone'}[k]??f);
const create=sim.commsBeamCreate.bind(sim),states=[];
for(const hz of [30,60,144]){
 const cues=[],stops=[];window.AfterDarkAudio={stopChannel:key=>stops.push(key)};sim.cue=id=>cues.push(id);
 sim.index=0;sim.commsBeamScene=null;sim.commsBeamCreate=(w,h,text,font)=>create(w,h,text,font,1);
 sim.communications({},0);for(let frame=0;frame<hz*14;frame++)sim.communications({},1/hz);
 states.push(plain({index:sim.index,clock:sim.commsBeamScene.clock,state:pageSnapshot(sim.commsBeamScene),cues,stops}));
}
assert.deepEqual(states[0],states[1]);assert.deepEqual(states[1],states[2]);assert.equal(states[0].index,1);assert.equal(states[0].clock,1540);
assert.deepEqual(states[0].cues,[1900,1900,1900]);assert.deepEqual(states[0].stops,['star-trek:communications','star-trek:communications']);
console.log(`ok —520 original Beam stencil/cubic calls,${compared} complete palette/page states, both fonts, audio and30/60/144Hz restart parity`);
