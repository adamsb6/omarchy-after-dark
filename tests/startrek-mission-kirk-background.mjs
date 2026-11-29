import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),read=path=>JSON.parse(readFileSync(new URL(path,root)));
const window={addEventListener(){},AfterDark:{define(){},setting:(el,name)=>el.settings[name]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document:{}});
const data=read('all/art/startrek/mission/index.json'),reference=read('tests/fixtures/startrek-mission-kirk-background.json');
let total=0;
for(const profile of reference.profiles){
  assert.equal(profile.sourceSha256,data.actorData.sourceSha256);
  const sim=new window.AfterDarkStarTrek({settings:{module:'mission'}});sim.loaded(data,{});
  sim.w=profile.viewport[2];sim.h=profile.viewport[3];sim.firstMissionSeed=profile.seed;
  let randomCalls=0;const random=()=>{randomCalls++;return sim.firstMissionRandom();};
  const actor={backgroundEffect:profile.rare};
  actor.background=sim.firstMissionKirkBackgroundCreate(sim.firstMissionKirkConsoles(random),profile.rare?sim.firstMissionKirkRareDisplay(random):null);
  const normalized=()=>{
    const b=actor.background,m=b.moving;
    let sourceRect=null;
    if(m){
      const ids=data.actorData.kirk.background.tribbles.bitmaps;
      const top=ids.slice(0,ids.indexOf(m.rid)).reduce((n,id)=>n+data.bitmaps[id].h,0),meta=data.bitmaps[m.rid];
      sourceRect=[0,top,meta.w,top+meta.h];
    }
    return [randomCalls,sim.firstMissionSeed,b.consoles.map(p=>p.grid),b.previous,b.lamps.map(Number),b.meterFlip,+b.star,+b.enterprise,b.slots,
      m?[+m.phase,m.target,sourceRect,m.rect]:null,b.deadlines,+b.toggle];
  };
  const check=(expected,label)=>assert.equal(createHash('sha256').update(JSON.stringify(normalized())).digest('hex'),expected,
    `Original15/17 ${profile.seed}/${+profile.rare} ${label}`);
  check(profile.initial,'constructor');total++;
  for(const {input,sha256} of profile.rows){
    Object.assign(actor,{pose:1,baseMode:0,blink:0,subphase:1,chance:0},input);
    if(input.method==='initialize')sim.firstMissionKirkBackgroundInitialize(actor,input.time,random);
    else if(input.method==='clock')sim.firstMissionKirkBackgroundTick(actor,input.time,random);
    else sim.firstMissionKirkBackgroundUpdate(actor,input.method,random);
    check(sha256,input.method+'@'+input.time);total++;
  }
}
// Scope the full actor integration: background updates occur after pose work
//and before the embedded Nomad update, with no hidden rendering-time RNG.
const sim=new window.AfterDarkStarTrek({settings:{module:'mission'}});sim.loaded(data,{});sim.w=640;sim.h=480;
const actor=sim.firstMissionKirkCreate('integration',0);sim.firstMissionKirkConstructor(actor,()=>32767);
sim.firstMissionKirkTick(actor,0,()=>32767);
const order=[];sim.firstMissionKirkBackgroundTick=()=>order.push('background');sim.firstMissionKirkNomadTick=()=>order.push('nomad');
actor.nomadPresent=true;sim.firstMissionKirkTick(actor,1,()=>32767);assert.deepEqual(order,['background','nomad']);
const lamp=sim.firstMissionKirkBackgroundCreate([],null),pose={background:lamp,pose:21,effect:0,baseMode:2};
sim.firstMissionKirkInitializePose(pose,1,()=>0);assert.deepEqual(Array.from(lamp.lamps),[true,false]);
pose.pose=1;sim.firstMissionKirkInitializePose(pose,2,()=>0);assert.deepEqual(Array.from(lamp.lamps),[false,false]);
const sounds=[];sim.cue=id=>sounds.push(id);
const tribble={background:sim.firstMissionKirkBackgroundCreate([],Array(12).fill(-1))};
sim.firstMissionKirkTribbleSpawn(tribble.background,()=>0);
sim.firstMissionKirkBackgroundUpdate(tribble,'tribble',()=>0);sim.firstMissionKirkBackgroundUpdate(tribble,'tribble',()=>0);
assert.deepEqual(sounds,[1600,1601]);
sim.el.settings.sound=false;
sim.firstMissionKirkBackgroundUpdate(tribble,'tribble',()=>0);assert.deepEqual(sounds,[1600,1601]);
console.log(`ok — ${total} executed-source Kirk17 constructors/background states, full RNG state and conditional15 timer ordering`);
