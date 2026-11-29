import vm from 'node:vm';
import {readFileSync}from'node:fs';
import {createHash}from'node:crypto';
import assert from'node:assert/strict';
const root=new URL('../',import.meta.url),read=name=>JSON.parse(readFileSync(new URL(name,root)));
const window={addEventListener(){},AfterDark:{define(){},setting:(el,name)=>el.settings[name]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document:{}});
const data=read('all/art/startrek/ship-panels/index.json'),reference=read('tests/fixtures/panels-spock-controller.json');
let total=0,directionChanges=0,voices=0;
for(const profile of reference.profiles){
  const sim=new window.AfterDarkStarTrek({settings:{module:'ship-panels'}});sim.loaded(data,{});
  const cues=[];sim.cue=id=>cues.push(id);
  const state=sim.spocksPanelCreate(0,profile.seed,profile.paletteMode,profile.asyncCapable);
  const normalized=()=>[state.seed,state.next,state.soundNext,state.voiceNext,state.phase,state.direction,state.quotes,state.quoteIndex,state.lamps,state.drawPhase];
  const check=(expected,label)=>assert.equal(createHash('sha256').update(JSON.stringify(normalized())).digest('hex'),expected,
    `Original PANELS12 seed${profile.seed} palette${+profile.paletteMode} async${+profile.asyncCapable} ${label}: ${JSON.stringify(normalized())}`);
  check(profile.initial,'constructor');
  for(const frame of profile.frames){
    cues.length=0;const previous=state.direction;
    sim.spocksPanelTick(state,frame.at);directionChanges+=Number(previous!==state.direction);voices+=cues.filter(c=>[1500,1501,1308].includes(c)).length;
    check(frame.sha256,'@'+frame.at);assert.deepEqual(cues,frame.cues);total++;
  }
}
assert.ok(directionChanges>10);assert.ok(voices>10);
const sim=new window.AfterDarkStarTrek({settings:{module:'ship-panels',sound:false}});sim.loaded(data,{});
sim.cue=()=>assert.fail('Muted SpockScreen emitted a cue');
const state=sim.spocksPanelCreate(0,1992);for(let t=0;t<20000;t+=20)sim.spocksPanelTick(state,t);
const draws=[],g={drawImage:(image,x,y)=>draws.push([image,x,y]),fillRect(){}};
for(const [key,meta]of Object.entries(data.bitmaps))sim.images[key]={key,...meta};
state.drawPhase=2;sim.drawSpocksPanel(g,state);
assert.deepEqual(draws.map(([image,x,y])=>[image.key,x,y]),[['spocks-screen',-1,-1],['spocks-screen-phase-2',38,28]]);
console.log(`ok — ${total} original SpockScreen ticks,12 constructors,full RNG/timers/lamps,palette/fallback and async sound paths; ${directionChanges} reversals,${voices} voices`);
