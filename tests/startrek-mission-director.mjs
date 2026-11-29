import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),data=JSON.parse(readFileSync(new URL('all/art/startrek/mission/index.json',root)));
const cameras=new Set(),encounters=new Set();let scenes=0,extended=0,cues=0;
for(const seed of [.01,.25,.72,.48,.9,.66]){
  const math=Object.create(Math);math.random=()=>seed;
  const window={addEventListener(){},AfterDark:{define(){},setting:(el,name)=>el.settings[name]??null}};
  vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document:{},Math:math});
  const sim=new window.AfterDarkStarTrek({settings:{module:'mission',sound:'yes'}});
  sim.loaded(data,{});sim.w=640;sim.h=480;
  sim.cue=id=>{assert.ok(Object.hasOwn(data.missionSource.soundLengths.milliseconds,String(id)),'Director emits only original cue identities');cues++;};
  let previousScene=null,previousCamera=null;
  for(let now=0;now<=600000;now+=20){
    const before=sim.missionDirector,scene=before?.scene;
    const waiting=before?.phase===4&&!((now-scene.actor.start>>>0)>(scene.actor.duration>>>0));
    const current=sim.firstMissionDirectorTick(now);
    if(waiting)assert.equal(current.phase,4,'A waiting close-up never cuts at an old fixed movie timestamp');
    if(current.scene!==previousScene&&current.scene){
      if(previousCamera!==null)assert.notEqual(current.camera,previousCamera,'Original chooser rejects the preceding camera');
      previousScene=current.scene;previousCamera=current.camera;cameras.add(current.camera);scenes++;
      if(current.scene.encounter){
        assert.ok(current.supportedEncounters.includes(current.scene.encounter.id),'Unsupported source episodes are omitted explicitly, never replaced with guessed art');
        encounters.add(current.scene.encounter.id);
        if(current.scene.encounter.id===1)assert.deepEqual(Array.from(current.scene.encounter.bounds),[0,0,640,480],'Factory1 uses the full fitted frame, like Nomad');
        if(current.scene.encounter.id===5)assert.equal(current.scene.encounter.bounds[3],268,'Factory5 subtracts the original50-pixel bottom inset');
      }
    }
    if(current.scene?.plan){
      const plan=current.scene.plan;
      if([1,2,3].includes(plan.phase))assert.equal(plan.duration,0xffffffff,'Actor readiness temporarily suspends camera completion');
      if(plan.phase===0&&plan.savedDuration>0)extended++;
    }
  }
  sim.layer={};const restarted=sim.firstMissionDirectorTick(600020);
  assert.equal(restarted.camera,2,'A resized stage starts with the source Kirk camera');
  assert.equal(restarted.scene.actor.start,600020);
  const beforeDiagnostic=cues;
  restarted.phase=1;restarted.camera=0;restarted.scene={encounter:{events:[{kind:'load',cue:1301},{kind:'play',cue:1304}]},sent:0};
  sim.firstMissionEncounterTick=()=>{};sim.firstMissionDirectorTick(600040);
  assert.equal(cues,beforeDiagnostic+1,'Source diagnostic load events never play as audio cues');
}
assert.deepEqual([...cameras].sort(),[0,2,3]);
assert.deepEqual([...encounters].sort((a,b)=>a-b),Array.from({length:15},(_,i)=>i));
assert.ok(scenes>50&&cues>80&&extended>100,'Long runs exercise camera changes, genuine cues and pose-duration restoration');
console.log(`ok — ${scenes} source-directed scenes over 60 simulated minutes, all three cameras, all fifteen source encounters, audio identities and resize restart`);
