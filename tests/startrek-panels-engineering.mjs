import vm from'node:vm';import{readFileSync}from'node:fs';import{createHash}from'node:crypto';import assert from'node:assert/strict';
const root=new URL('../',import.meta.url),read=name=>JSON.parse(readFileSync(new URL(name,root)));
const window={addEventListener(){},AfterDark:{define(){},setting:(el,name)=>el.settings[name]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document:{}});
const data=read('all/art/startrek/ship-panels/index.json'),reference=read('tests/fixtures/panels-engineering-controller.json');
const hash=value=>createHash('sha256').update(JSON.stringify(value)).digest('hex');
let total=0,primitives=0;const cuesSeen=new Set();
for(const profile of reference.profiles){
 const sim=new window.AfterDarkStarTrek({settings:{module:'ship-panels'}});sim.loaded(data,{});
 const commands=[],observe=(...args)=>commands.push(args),cues=[];sim.cue=id=>{cues.push(id);cuesSeen.add(id);};
 const state=sim.engineeringCreate(0,profile.seed,profile.asyncCapable,observe);
 const normalized=()=>[state.seed,state.next,state.soundNext,state.row,state.phase,state.strip,state.stripActive,state.quotes,state.quoteIndex];
 assert.equal(hash(normalized()),profile.initialSha256);assert.equal(hash(commands),hash(profile.initialRandomCommands));
 for(const frame of profile.frames){
  commands.length=0;cues.length=0;sim.engineeringTick(state,frame.at,observe);
  const name=`Original6 seed${profile.seed} async${+profile.asyncCapable}@${frame.at}`;
  assert.equal(hash(normalized()),frame.sha256,name+' state');assert.equal(hash(commands),frame.commandsSha256,name+' primitives');
  assert.deepEqual(cues,frame.cues,name+' voices');total++;primitives+=commands.length;
 }
}
assert.ok(primitives>40000);assert.deepEqual(Array.from(cuesSeen).sort((a,b)=>a-b),[1002,1204,1305,1400,1401,1402,1403,1404,1913]);
const sim=new window.AfterDarkStarTrek({settings:{module:'ship-panels',sound:false}});sim.loaded(data,{});
sim.cue=()=>assert.fail('Muted Engineering emitted audio');const silent=sim.engineeringCreate(0,42);
for(let t=0;t<15000;t+=20)sim.engineeringTick(silent,t);
const state=sim.engineeringCreate(0,1);sim.engineeringTick(state,49);assert.equal(state.next,50);
sim.engineeringTick(state,50);assert.equal(state.next,100);sim.engineeringTick(state,50);assert.equal(state.next,100);
console.log(`ok — ${total} original Engineering ticks,8 constructors,${primitives} drawing primitives,full RNG/timers,strip and seven-voice/async paths`);
