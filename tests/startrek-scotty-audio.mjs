import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),plain=x=>JSON.parse(JSON.stringify(x));
const data=read('all/art/startrek/scottys-files/index.json'),gold=read('tests/fixtures/scotty-original-audio.json');
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
let seed=0x53434f54;const math=Object.create(Math);math.random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document:{},console,Math:math});
const sim=new window.AfterDarkStarTrek({});sim.data=data;
function preset(input){return {state:input.state??100,pending:input.pending??0,sound:input.sound??null,deadline:input.deadline??0,asyncCapable:input.asyncCapable??true,previous:input.previous??-1};}
const normalize=events=>events.filter(([kind])=>kind!=='load'&&kind!=='free');
function callbacks(input){const draws=[...(input.random||[])],events=[];return {random:()=>{assert.ok(draws.length,'Unexpected original RNG draw');return draws.shift();},emit:(kind,value)=>events.push(value===undefined?[kind]:[kind,value]),events};}
for(const test of gold.scheduler){
 const state=preset(test.input),{random,emit,events}=callbacks(test.input);
 if(test.input.selector)sim.scottyAudioRequest(state,random,emit);else sim.scottyAudioTick(state,test.input.now??1000,random,emit);
 assert.deepEqual(plain(state),test.expected,JSON.stringify(test.input));assert.deepEqual(events,normalize(test.events));
}
for(const test of gold.director){
 const state={audio:preset(test.input),stage:test.input.stage,finishAt:test.input.finishAt??0,pause:test.input.pause??0},input=test.input,{random,emit,events}=callbacks(input);
 sim.scottyDirectorTick(state,input.now??1000,input.widgets||{},random,emit);
 assert.deepEqual(plain({audio:state.audio,stage:state.stage,finishAt:state.finishAt}),test.expected,JSON.stringify(input));assert.deepEqual(events,normalize(test.events));
}
assert.deepEqual(data.scottySource.audio.pendingCues,[1100,1101,1109,1105,1106,1107,1108,1110,1102,1103,1104]);
assert.deepEqual(data.scottySource.audio.milliseconds,gold.lengths);
assert.deepEqual(plain(sim.scottyAudioCreate(1234)),{state:1,pending:1,sound:1110,deadline:1234,asyncCapable:true,previous:-1});
assert.deepEqual(plain(sim.scottyAudioCreate(1234,false,3)),{state:100,pending:0,sound:1110,deadline:1234,asyncCapable:false,previous:3});
// Production presentation calls the original director, one transition per frame;
// its documented normalized durations remain distinct from native Windows AV.
const cues=[],stops=[];sim.cue=id=>cues.push(id);window.AfterDarkAudio={stopChannel:id=>stops.push(id)};sim.mode='scottys-files';sim.layer={};sim.t=0;sim.duration=()=>0;
sim.scottyState={layer:sim.layer,deck:[0],views:Array(11).fill(0)};sim.scottyNextSource();
const painted=[];sim.drawScottySource=(_g,card,age,progress)=>painted.push({card,age,progress:plain(progress)});
// A fresh card may select the same card index again. The original director
// instance, rather than the subject index, identifies one complete cycle.
const slots=[],initial=sim.scottyState.director;let previous=-1;
for(let frame=0;frame<10000;frame++){
 sim.t=frame*.05;sim.scottys_files({},.05);const state=sim.scottyState;
 if(state.director!==initial)break;
 if(state.director.stage!==previous){if(state.director.stage<8)slots.push(data.scottySource.audio.stageSlots[state.director.stage]);previous=state.director.stage;}
}
assert.notEqual(sim.scottyState.director,initial,'Production completes the first director and starts its next card');
assert.deepEqual(slots,[0,4,5,3,6,7,1,2]);assert.ok(cues.length>3,'Title, diagram completions and text-line transitions all request original sounds');
assert.ok(cues.every(id=>id>=1100&&id<=1110));assert.ok(stops.length>1);assert.ok(painted.some(frame=>frame.progress[0]===null&&frame.age===0),'Completed title is retained while later nodes animate');
console.log(`ok — ${gold.scheduler.length} original Scotty sound cases, ${gold.director.length} annotation/director decisions and production stage hooks`);
