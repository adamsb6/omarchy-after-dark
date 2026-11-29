import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),plain=v=>JSON.parse(JSON.stringify(v));
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{
 window,document:{createElement:()=>({getContext:()=>({fillRect(){}})})},console});
const make=()=>{const sim=new window.AfterDarkStarTrek({});sim.data=read('all/art/startrek/communications/index.json');return sim;};
const sim=make(),selection=read('tests/fixtures/comms-director-selection.json');
for(const test of selection.styles){const random=sim.commsBorlandRandom(test.seed);assert.equal(sim.commsDirectorStyle(random),test.style);assert.equal(random.seed,test.after);}
for(const test of selection.messages){const random=sim.commsBorlandRandom(test.seed),m=sim.commsDirectorMessage(random,test.control,selection.custom,511);assert.equal(m.text,test.text);assert.equal(random.seed,test.after);}
let latchStates=0;
for(const test of read('tests/fixtures/comms-director-restart.json').cases){
 const state={latched:0,latchedAt:0,idle:test.idle};
 for(const frame of test.frames){assert.equal(sim.commsDirectorLatch(state,frame.now,frame.threadState),frame.events.some(e=>e[0]==='restart'));assert.equal(state.latched,frame.latched);assert.equal(state.latchedAt,frame.latchedAt);latchStates++;}
}
const snapshot=s=>s.style===4?{main:s.state.main,char:s.state.char,point:[s.state.x,s.state.y],phase:s.state.phase,direction:s.state.direction,gag:s.state.gag,gagStarted:s.state.gagStarted,hortaFrame:s.state.hortaFrame,redshirtFrame:s.state.redshirtFrame,horta:s.state.horta,redshirt:s.state.redshirt,clocks:[s.state.hortaInterval,s.state.redshirtInterval,s.state.hortaLast,s.state.redshirtLast,s.state.soundLast,s.state.soundWait]}:s.style>4?{main:s.state.main,char:0,point:s.state.point,phase:s.state.phase,clocks:[s.state.start,s.state.interval,s.state.started]}:{main:s.state.body.main,char:s.state.body.char,point:[s.state.body.x,s.state.body.y],clocks:[s.state.start,0,s.state.alertWait,s.state.typingWait],headerPhase:s.state.headerPhase};
const audio=events=>events.filter(e=>['cue','stop'].includes(e.kind)),digest=v=>createHash('sha256').update(JSON.stringify(v)).digest('hex');let coupledStates=0;
for(const fixture of read('tests/fixtures/comms-director-bootstrap.json').cases){
 const page=sim.commsDirectorCreate(...fixture.size,fixture.styleControl,fixture.messageControl,fixture.custom,fixture.seedTick);
 assert.equal(page.style,fixture.style,fixture.name);assert.equal(page.message,fixture.message);assert.equal(page.messageControl,fixture.resolvedMessageControl);assert.equal(page.legacyChoice,fixture.legacyChoice);assert.equal(page.idle,fixture.idleMilliseconds);
 assert.deepEqual(plain(page.state.bounds),fixture.bounds);assert.equal(page.state.random.seed,fixture.initial.rng);assert.deepEqual(plain(snapshot(page)),fixture.initial.state);
 assert.deepEqual(plain(audio(page.state.commands||[...(page.state.blank||[]),...(page.state.cue||[])])),audio(fixture.initialCommands));
 for(const frame of fixture.frames){const events=[],result=sim.commsDirectorTick(page,frame.now,e=>events.push(e));assert.equal(result.threadState,frame.threadState);assert.deepEqual(plain(snapshot(page)),frame.state,fixture.name+':'+frame.now);assert.equal(page.state.random.seed,frame.rng);assert.equal(page.latched,frame.latched);assert.equal(page.latchedAt,frame.latchedAt);assert.deepEqual(plain(audio(events)),audio(frame.commands));assert.equal(result.updates.length,frame.palettes);assert.equal(digest(result.updates),frame.paletteSHA256);coupledStates++;}
}
// Keep the existing modern storage limit while retaining the original decoder,
// byte encoding and source profile's narrower, separately qualified511-byte cap.
assert.equal(sim.commsDirectorMessage(()=>{throw Error('Unexpected RNG');},9,'A\\nB\0ignored').text,'A\nB');
assert.equal(sim.commsDirectorMessage(()=>0,9,'é'.repeat(2200)).text.length,2048);
assert.equal(sim.commsDirectorMessage(()=>0,9,'x'.repeat(2200),511).text.length,511);
for(let control=1;control<=6;control++)assert.equal(sim.commsDirectorStyle(()=>{throw Error('Explicit style consumed RNG');},control),control);
const metadata=sim.data.commsSource.director;
function run(style,hz){
 const s=make(),events=[],pages=[];s.mode='communications';s.layer={};s.w=640;s.h=480;s.index=0;s.commsDirectorEpoch=()=>0x12340005;
 s.setting=(key,fallback)=>({'style':style,'message':'Custom','custom-message':'Hi.'}[key]??fallback);
 s.cue=id=>events.push(['cue',id]);window.AfterDarkAudio={stopChannel:channel=>events.push(['stop',channel])};
 for(const name of ['commsSubspacePaint','commsKlingonPaint','drawCommsSubspace','drawCommsKlingon','drawCommsHorta','drawCommsBeam'])s[name]=()=>{};
 const create=s.commsDirectorCreate.bind(s);s.commsDirectorCreate=(...args)=>{const page=create(...args);pages.push([page.style,page.message,page.createdAt,page.state.random.seed]);return page;};
 s.communications({},0);for(let frame=0;frame<hz*60;frame++)s.communications({},1/hz);
 const p=s.commsDirectorRuntime.page;return {state:plain({index:s.index,clock:s.commsDirectorRuntime.clock,style:p.style,controller:snapshot(p),rng:p.state.random.seed,latched:p.latched,latchedAt:p.latchedAt}),pages,events,sim:s};
}
for(const style of metadata.styles){const runs=[30,60,144].map(hz=>run(style,hz));assert.deepEqual(runs[0].state,runs[1].state,style);assert.deepEqual(runs[1].state,runs[2].state,style);assert.deepEqual(runs[0].pages,runs[1].pages,style);assert.deepEqual(runs[1].pages,runs[2].pages,style);assert.deepEqual(runs[0].events,runs[1].events,style);assert.deepEqual(runs[1].events,runs[2].events,style);assert.ok(runs[0].pages.length>1,'Natural completion must restart '+style);}
const changed=run('Subspace 10',30).sim,old=changed.commsDirectorRuntime.page;
changed.setting=(key,fallback)=>({'style':'Beam 24','message':'Custom','custom-message':'New\\npage'}[key]??fallback);changed.communications({},0);
assert.notEqual(changed.commsDirectorRuntime.page,old);assert.equal(changed.commsDirectorRuntime.page.style,6);assert.equal(changed.commsDirectorRuntime.page.message,'New\npage');
const before=changed.commsDirectorRuntime.page;changed.w=853;changed.communications({},0);assert.notEqual(changed.commsDirectorRuntime.page,before);assert.equal(changed.commsDirectorRuntime.page.width,853);
console.log(`ok —5096 original selections,${latchStates} restart states,${coupledStates} coupled constructor/frame states; all7 choices, audio and30/60/144Hz parity`);
