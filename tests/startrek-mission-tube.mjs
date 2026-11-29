import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),read=path=>JSON.parse(readFileSync(new URL(path,root)));
const window={addEventListener(){},AfterDark:{define(){},setting:(el,name)=>el.settings[name]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document:{}});
const sim=new window.AfterDarkStarTrek({settings:{module:'mission'}}),data=read('all/art/startrek/mission/index.json');
sim.loaded(data,Object.fromEntries(Object.entries(data.bitmaps).map(([id,meta])=>[id,{id,width:meta.w,height:meta.h}])));
sim.w=640;sim.h=480;
const reference=read('tests/fixtures/startrek-mission-tube.json'),randoms=[0,8192,16384,24576,32767];
assert.equal(reference.sourceSha256,data.actorData.sourceSha256);
const suites={initialize:[],head:[],arm:[],flash:[],coupled:[]};
for(const initialized of [0,1])for(let baseMode=0;baseMode<10;baseMode++)for(const rawRandom of randoms)suites.initialize.push({initialized,baseMode,rawRandom});
for(let headPhase=0;headPhase<3;headPhase++)for(let head=0;head<5;head++)for(let headSteps=0;headSteps<5;headSteps++)for(const headDeadline of [999,1000,1001])for(const rawRandom of randoms)suites.head.push({headPhase,head,headSteps,headDeadline,rawRandom});
for(let armPhase=0;armPhase<3;armPhase++)for(let arm=0;arm<4;arm++)for(let armSteps=0;armSteps<7;armSteps++)for(const sleeve of [0,1])for(const armDeadline of [999,1000,1001])for(const rawRandom of randoms)suites.arm.push({armPhase,arm,armSteps,sleeve,armDeadline,rawRandom});
for(let flashPhase=0;flashPhase<3;flashPhase++)for(let flashSteps=0;flashSteps<7;flashSteps++)for(const paletteSwapped of [0,1])for(const flashDeadline of [999,1000,1001])for(const paletteDeadline of [999,1000,1001])for(const rawRandom of randoms)suites.flash.push({flashPhase,flashSteps,paletteSwapped,flashDeadline,paletteDeadline,rawRandom});
for(let headPhase=0;headPhase<3;headPhase++)for(let armPhase=0;armPhase<3;armPhase++)for(let flashPhase=0;flashPhase<3;flashPhase++)for(let head=0;head<5;head++)for(let arm=0;arm<4;arm++)for(const paletteSwapped of [0,1])for(const rawRandom of randoms)suites.coupled.push({headPhase,armPhase,flashPhase,head,arm,paletteSwapped,headSteps:2,armSteps:2,flashSteps:4,headDeadline:999,armDeadline:999,flashDeadline:999,paletteDeadline:999,rawRandom});
let total=0;
for(const [name,inputs] of Object.entries(suites)){
  const expected=reference.suites[name];
  const actual=inputs.map(input=>{
    const state={initialized:1,baseMode:0,head:0,arm:0,sleeve:0,headPhase:2,armPhase:2,headSteps:0,armSteps:0,
      flashPhase:0,flashSteps:0,paletteSwapped:0,headDeadline:2000,armDeadline:2000,flashDeadline:2000,paletteDeadline:2000,
      start:0,duration:0,...input};
    let randomCalls=0;sim.firstMissionTubeTick(state,1000,()=>{randomCalls++;return input.rawRandom;});
    return expected.fields.map(field=>field==='randomCalls'?randomCalls:+state[field]);
  });
  assert.equal(inputs.length,expected.cases,name+' source input count');
  assert.equal(createHash('sha256').update(JSON.stringify(actual)).digest('hex'),expected.sha256,name+' original45 state/timer/RNG results');
  total+=inputs.length;
}
// Arm selectors alternate two images at four independent source positions;
// the sleeve changes on crossing1/2, rather than alternating with the head.
const calls=[],order=[],ctx=new Proxy({drawImage:(image,...xy)=>{calls.push([image.id,...xy]);order.push(image.id);},
  ellipse:(...args)=>{order.push('ellipse');assert.deepEqual(args.slice(0,4),[323.5,241.5,61.5,41.5]);}},{get:(target,key)=>target[key]??(()=>{})});
sim.firstMissionTube(ctx,{head:4,arm:2,sleeve:1});
assert.ok(order.indexOf('ellipse')<order.indexOf('3330'),'Original backplate is behind the actor');
assert.deepEqual(calls.find(row=>row[0]==='3360'),['3360',309,229]);
assert.deepEqual(calls.find(row=>row[0]==='3350'),['3350',193,224]);
assert.deepEqual(calls.find(row=>row[0]==='3341'),['3341',250,261]);
const actor=sim.firstMissionTubeCreate('camera3',0);
assert.equal(actor.initialized,false,'Master constructs before45first update');actor.baseMode=2;
sim.firstMissionTubeTick(actor,20,()=>16384);assert.equal(actor.baseMode,4);assert.equal(actor.speechReady,true);
const same=sim.firstMissionTubeCreate('camera3',21);assert.equal(same,actor);
sim.h++;assert.notEqual(sim.firstMissionTubeCreate('camera3',22),actor,'Resize recreates camera actor');
console.log(`ok — ${total} original Scotty45 head/arm/sleeve/flash/timer/RNG cases and exact component selectors`);
