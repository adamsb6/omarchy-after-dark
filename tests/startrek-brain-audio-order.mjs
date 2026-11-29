// Call-order goldens execute original DrawFrame and CellSprite.Time with one
// preset arrival. Pixel drawing and natural RNG seeds are separate evidence.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root)));
const data=read('all/art/startrek/brain-cells/index.json'),gold=read('tests/fixtures/startrek-brain-audio-order.json');
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document:{},console});
for(const c of gold.cases){
 const input=c.input,sim=new window.AfterDarkStarTrek({}),events=[],now=(input.now??1000)/1000,values=[...(input.random??[0,123])];
 sim.data=data;sim.w=640;sim.h=480;sim.layer={};sim.t=now;sim.drawBrainCell=()=>{};
 sim.brainPopulation=()=>1;sim.brainClearInterval=()=>Infinity;
 sim.brainController={layer:sim.layer,active:1,lastClear:now,nextSound:(input.deadline??0)/1000,lastAmbient:input.previous??-1};
 sim.brainPurge=input.purgeAtEntry?{layer:sim.layer,start:now-.1}:null;
 const [x,y]=input.point??[300,200];
 // A due original callback advances one travel command. Renderer catchup/CPU
 // normalization is outside this fixture, so place its one due tick at now.
 sim.people=[{phase:1,poseState:-1,commandIndex:input.commandIndex??1,commands:Array.from({length:3},()=>[3,x,y]),nextTick:Math.max(now,(input.cellDeadline??0)/1000)}];
 sim.brainRandom=()=>{assert.ok(values.length,'Original random stream exhausted');const value=values.shift();events.push(['random',value]);return value;};
 sim.cue=id=>events.push(['cue',id]);
 const advance=sim.advanceBrainCell.bind(sim),prefixStop={};let prefix,preCellDeadline;
 sim.advanceBrainCell=(...args)=>{prefix??=[...events];preCellDeadline??=sim.brainController.nextSound;if(input.purgeAtEntry)throw prefixStop;return advance(...args);};
 try{sim.brain_cells({},.02);}catch(error){if(error!==prefixStop)throw error;}
 if(c.stoppedAt==='3:13f6'){
  assert.deepEqual(prefix,c.events,'An active purge suppresses ambient before cell updates');
  assert.equal(Math.round(preCellDeadline*1000),c.nextSound);
 }else{
  assert.deepEqual(events,c.events,JSON.stringify(input));
  assert.equal(Math.round(sim.brainController.nextSound*1000),c.nextSound);
 }
 assert.equal(sim.brainController.lastAmbient&65535,c.lastAmbient);
}
// The completion frame entered with a purge and must not gain ambient audio;
// after completion, the existing shared sound deadline controls the next cue.
const sim=new window.AfterDarkStarTrek({}),cues=[];sim.data=data;sim.w=640;sim.h=480;sim.layer={};sim.t=10;
sim.brainPopulation=()=>1;sim.brainClearInterval=()=>Infinity;sim.drawBrainCell=()=>{};sim.cue=id=>cues.push(id);
sim.brainController={layer:sim.layer,active:0,lastClear:0,nextSound:10.01,lastAmbient:-1};
sim.brainPurge={layer:sim.layer,start:9};sim.people=[{phase:6,poseState:-1,nextTick:11}];
sim.brain_cells({},.02);assert.equal(sim.brainPurge,null);assert.deepEqual(cues,[]);
sim.brainRandom=()=>1;sim.advanceBrainCell=()=>{};sim.t=10.02;sim.brain_cells({},.02);
assert.deepEqual(cues,[1801],'First ambient after purge still waits for the original shared deadline');
console.log(`ok — ${gold.cases.length} original Brain audio-order scenarios, simultaneous ambient/arrival replacement, repeat rejection and purge completion`);
