import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),read=path=>JSON.parse(readFileSync(new URL(path,root)));
const window={addEventListener(){},AfterDark:{define(){},setting:(el,name)=>el.settings[name]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document:{}});
const sim=new window.AfterDarkStarTrek({settings:{module:'mission',sound:'true'}}),data=read('all/art/startrek/mission/index.json');
sim.loaded(data,{});sim.w=640;sim.h=480;
const reference=read('tests/fixtures/startrek-mission-kirk-rare.json');assert.equal(reference.sourceSha256,data.actorData.sourceSha256);
const tape=seed=>Array.from({length:200},()=>{seed=(Math.imul(seed,1103515245)+12345)>>>0;return seed>>>16&32767;});
const suites={construct:[],consoles:[],display:[],bounds:[],initialize:[],tick:[]};
for(const a of [0,1310,1311,32767])for(const b of [0,1310,1311,32767])suites.construct.push({randomValues:[a,b]});
for(const seed of [0,1,2,7,19,42,1992,65535])for(const name of ['consoles','display'])suites[name].push({randomValues:tape(seed)});
for(const bounds of [[0,0,640,480],[0,0,640,360],[10,20,810,620],[-640,0,0,480]])suites.bounds.push({bounds});
for(const a of [0,8192,16384,32767])for(const b of [0,8192,16384,32767])for(const sound of [0,1])for(const quoteLength of [0,1234,2700])suites.initialize.push({randomValues:[a,b],sound,quoteLength,now:1000});
for(const embeddedNomadDone of [0,1])for(const quotePlayed of [0,1])for(const postQuoteGate of [0,1])for(const backgroundEffect of [0,1])for(const nomadInside of [0,1])for(const soundDevice of [0,1])for(const baseMode of [0,3,4,8])for(const pose of [1,13,14])for(const now of [999,1000,1001,1999,2000,2001,3000,3001])suites.tick.push({nomadPresent:1,nomadPointer:1,embeddedNomadDone,quotePlayed,postQuoteGate,backgroundEffect,nomadInside,soundDevice,baseMode,pose,blink:0,chance:0,subphase:1,nomadDeadline:1000,nomadStart:2000,nomadEnd:3000,now});
let total=0;const quote=data.actorData.kirk.embeddedNomad.quote,originalLength=data.missionSource.soundLengths.milliseconds[quote];
const originalTick=sim.firstMissionEncounterTick;
for(const [name,inputs] of Object.entries(suites)){
  const expected=reference.suites[name],rows=[];
  for(const input of inputs){
    let randomCalls=0;const random=()=>{assert.ok(randomCalls<input.randomValues.length,'Declared RNG tape');return input.randomValues[randomCalls++];};
    let state={...input},events=[];
    if(name==='construct')Object.assign(state,sim.firstMissionKirkRareChoices(random));
    if(name==='consoles')state.consoles=sim.firstMissionKirkConsoles(random);
    if(name==='display')state.slots=sim.firstMissionKirkRareDisplay(random);
    if(name==='bounds')events.push(['nomadBounds',...sim.firstMissionKirkNomadBounds(input.bounds)]);
    if(name==='initialize'){
      sim.el.settings.sound=input.sound?'true':'false';data.missionSource.soundLengths.milliseconds[quote]=input.quoteLength;
      sim.firstMissionKirkNomadInitialize(state,input.now,random);
    }
    if(name==='tick'){
      sim.el.settings.sound=input.soundDevice?'true':'false';
      state.embeddedNomad={bounds:[0,0,640,370],x:input.nomadInside?100:-54,y:100,width:54,height:208,done:!!input.embeddedNomadDone};
      Object.defineProperty(state,'nomadSoundGate',{set:value=>events.push(['soundGate',+value])});
      sim.firstMissionEncounterTick=()=>events.push(['nomadTime']);sim.cue=cue=>{assert.equal(cue,1912);events.push(['quote']);};
      sim.firstMissionKirkNomadTick(state,input.now);
    }
    state.events=events;state.randomCalls=randomCalls;
    rows.push(expected.fields.map(field=>typeof state[field]==='boolean'?+state[field]:state[field]));
  }
  assert.equal(rows.length,expected.cases,name+' input count');
  assert.equal(createHash('sha256').update(JSON.stringify(rows)).digest('hex'),expected.sha256,name+' original15/17 branch results');total+=rows.length;
}
sim.firstMissionEncounterTick=originalTick;sim.el.settings.sound='true';data.missionSource.soundLengths.milliseconds[quote]=originalLength;
// Construction happens before26's cue plan; eager28 phase0 must wait until
//the first eligible15.Time. No background cache resizing moves visible panels.
const positions=JSON.stringify(data.actorData.consolePositions);
const actor=sim.firstMissionKirkCreate('rare-lazy',0);sim.firstMissionKirkConstructor(actor,()=>0);
assert.equal(actor.nomadPresent,true);assert.equal(actor.embeddedNomad,undefined);
assert.deepEqual(Array.from(actor.nomadBounds),[0,0,640,370]);
assert.equal(actor.scratchHeight,220);assert.equal(JSON.stringify(data.actorData.consolePositions),positions);
let created=0,ticked=0;sim.missionDirector={pools:{general:{identity:'general'}}};
sim.firstMissionEncounter=(id,bounds,pool,now)=>{created++;assert.equal(pool.identity,'general');return {id,bounds,width:54,height:208,x:-54,y:0,done:false,events:[],voice:{rows:[]}};};
sim.firstMissionEncounterTick=()=>ticked++;
Object.assign(actor,{pose:1,blink:false,nomadDeadline:1000,nomadStart:2000,nomadEnd:3000});
sim.firstMissionKirkNomadTick(actor,1000);assert.equal(created,0,'Strict arrival deadline');
sim.firstMissionKirkNomadTick(actor,1001);assert.equal(created,1);assert.equal(ticked,0,'First28.Time is its initializer');
assert.equal(actor.embeddedNomad.soundDevice,false,'Original embedded Init has null sound-device pointer');
sim.firstMissionKirkNomadTick(actor,1002);assert.equal(ticked,1);
const silent={soundDevice:false,voice:{rows:[{time:0,cue:1234}],phase:0,index:0,start:0},events:[]};
sim.firstMissionEncounterSound(silent,1000);assert.equal(silent.events.length,0,'A null device suppresses playback without deleting the source cue plan');
// Original Background.AddSprite(null) appends the rare actor after Kirk's
//arm; it does not clip the flight to the main viewscreen rectangle.
sim.images=Object.fromEntries(Object.entries(data.bitmaps).map(([id,meta])=>[id,{id,width:meta.w,height:meta.h}]));
const painted=[],context=new Proxy({drawImage:image=>painted.push(+image.id)}, {get:(target,key)=>target[key]??(()=>{})});
Object.assign(actor,{head:2,torso:0,arm:0,overlayPose:2,eyesVisible:false,mouthVisible:false});
Object.assign(actor.embeddedNomad,{bitmap:3006,last:1002,phase:1});
sim.firstMissionKirk(context,0,actor);
assert.equal(painted.at(-1),3006,'Nomad paints in front of all Kirk components');
console.log(`ok — ${total} original rare Kirk choices, console RNG, bounds, clocks and Nomad/quote guards; lazy initialization and null audio device`);
