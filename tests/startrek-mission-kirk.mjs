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
const reference=read('tests/fixtures/startrek-mission-kirk.json'),parts=data.actorData.kirk.poseComponents;
assert.equal(reference.sourceSha256,data.actorData.sourceSha256);
const suites={next:[],initialize:[],effects:[],headReady:[],blocked:[],done:[],tick:[]};
for(let pose=1;pose<=21;pose++)for(let baseMode=0;baseMode<10;baseMode++)for(let previous=0;previous<22;previous++)for(const chance of [0,1])for(const rawRandom of [0,8192,16384,24576])suites.next.push({method:'next',pose,previous,baseMode,chance,rawRandom});
for(let pose=1;pose<=21;pose++)for(const previous of [0,1,2,4,10,12,13])for(const baseMode of [0,2,7])for(const chance of [0,1])suites.initialize.push({method:'initialize',pose,previous,baseMode,chance,rawRandom:16384});
for(const method of ['initialize','next'])for(const pose of [1,10,12,13,15,21])for(const baseMode of [0,2,7])for(let effect=0;effect<3;effect++)for(const nomadPresent of [0,1])for(const now of [999,1000,1001,1999,2000,2001])suites.effects.push({method,pose,previous:2,baseMode,effect,nomadPresent,nomadStart:1000,nomadEnd:2000,now,rawRandom:0});
for(let head=0;head<15;head++)suites.headReady.push({method:'headReady',head});
for(let pose=0;pose<22;pose++)for(let baseMode=0;baseMode<10;baseMode++)for(let subphase=0;subphase<3;subphase++)for(const chance of [0,1])for(const blink of [0,1])suites.blocked.push({method:'blocked',pose,baseMode,subphase,chance,blink});
for(const nomadPresent of [0,1])for(const nomadPointer of [0,1])for(const embeddedNomadDone of [0,1])for(const now of [499,500,501,999,1000,1001])suites.done.push({method:'done',nomadPresent,nomadPointer,embeddedNomadDone,now,duration:500,nomadDeadline:1000,start:0});
for(const now of [0,15,16,17,0xffffffef,0xfffffff0,0xffffffff])for(const duration of [0,31,32,0xffffffff])suites.done.push({method:'done',now,start:0xfffffff0,duration});
for(const [pose,previous] of [[1,0],[2,1],[4,1],[7,8],[10,2],[13,20],[17,4],[18,17],[19,18],[21,19],[20,21]])for(const baseMode of [0,1,2,3,4,5,6,7,8,9])for(let subphase=0;subphase<3;subphase++)for(const [deadline,blinkDeadline] of [[999,2000],[1000,2000],[1001,2000],[999,999],[999,1000]])for(const [blink,chance] of [[0,0],[1,1]])for(const rawRandom of [0,16384])suites.tick.push({method:'tick',pose,previous,baseMode,subphase,head:parts[pose-1][0],torso:parts[pose-1][1],arm:parts[pose-1][2],deadline,blinkDeadline,blink,chance,rawRandom});
let total=0;
for(const [name,inputs] of Object.entries(suites)){
  const expected=reference.suites[name];assert.ok(expected,'Missing original-code suite '+name);
  let accepted=0;
  const actual=inputs.map(input=>{
    const state={pose:0,previous:0,head:2,torso:0,arm:0,effect:0,baseMode:0,chance:0,blink:0,
      nomadPresent:0,nomadPointer:0,start:0,duration:0,nomadDeadline:0,eyesVisible:0,mouthVisible:0,
      deadline:2000,blinkDeadline:2000,overlayPose:input.head??2,...input};
    let randomCalls=0,value;const random=()=>{randomCalls++;return input.rawRandom??0;};
    try{
      if(input.method==='initialize')value=sim.firstMissionKirkInitializePose(state,input.now??1000,random);
      else if(input.method==='next')value=sim.firstMissionKirkNextPose(state,input.now??1000,random);
      else if(input.method==='headReady')value=+sim.firstMissionKirkHeadReady(state);
      else if(input.method==='blocked')value=+sim.firstMissionKirkBlocked(state);
      else if(input.method==='done')value=+sim.firstMissionKirkDone(state,input.now??1000);
      else sim.firstMissionKirkTick(state,input.now??1000,random);
    }catch(error){assert.match(error.message,/Invalid original Kirk/);return null;}
    accepted++;
    return expected.normalizedFields.map(field=>field==='value'?value:field==='randomCalls'?randomCalls:+state[field]);
  });
  assert.equal(inputs.length,expected.cases,name+' input count');assert.equal(accepted,expected.accepted,name+' source-rejected states');
  assert.equal(createHash('sha256').update(JSON.stringify(actual)).digest('hex'),expected.sha256,name+' original instruction results');
  total+=inputs.length;
}
const kirk=data.actorData.kirk;
assert.equal(kirk.head.frames.join(','),'0,1,2,3,4,5,0,1,3,2,6,7,8,6,7');
for(const name of ['head','torso','arm','eyes','mouth'])for(const frame of kirk[name].frames)assert.ok(sim.images[kirk[name].bitmap+frame],name+' resource');
const state={head:9,torso:1,arm:3,overlayPose:9,eyesVisible:true,mouthVisible:true},calls=[];
const context=new Proxy({drawImage:(image,...xy)=>calls.push([image.id,...xy])},{get:(target,key)=>target[key]??(()=>{})});
sim.firstMissionKirk(context,0,state);
assert.deepEqual(calls.find(row=>row[0]==='3452'),['3452',290,108]);
assert.deepEqual(calls.find(row=>row[0]==='3522'),['3522',295,136]);
assert.deepEqual(calls.find(row=>row[0]==='3552'),['3552',300,154]);
sim.firstMissionKirkSelectHead(state,14);assert.equal(state.overlayPose,9,'Turning preserves overlay selector');
sim.el.settings.sound='false';calls.length=0;sim.firstMissionKirk(context,0,state);
assert.ok(!calls.some(row=>+row[0]>=3550&&+row[0]<3560),'Original mouth overlay requires sound');
sim.el.settings.sound='true';
const cache=sim.firstMissionKirkState('test',0,{},()=>0);
assert.equal(sim.firstMissionKirkState('test',1,{},()=>0),cache);sim.w++;
assert.notEqual(sim.firstMissionKirkState('test',2,{},()=>0),cache,'Resize recreates actor state');
console.log(`ok — ${total} original Kirk pose/voice/blink/guard cases, logical images and overlay placement`);
