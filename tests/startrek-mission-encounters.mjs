import vm from 'node:vm';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url);
const window={addEventListener(){},AfterDark:{define(){},setting:(el,name)=>el.settings[name]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document:{}});
const sim=new window.AfterDarkStarTrek({settings:{module:'mission'}});
sim.loaded(JSON.parse(readFileSync(new URL('all/art/startrek/mission/index.json',root))),{});
const ids={nomad:0,romulan:3,amoeba:6,'green-face':8,'botany-bay':9,station:10,'planet-killer':11,balok:12,klingon:13};
let samples=0;
for(const trace of JSON.parse(readFileSync(new URL('tests/fixtures/mission-encounters-source.json',root)))){
  sim.firstMissionSeed=trace.seed;
  const id=ids[trace.encounter],description=sim.data.missionSource.encounterAudio.pools[id===3||id===13?'ships':'general'];
  const pool=sim.firstMissionPool(description.slots,description.weights);
  const state=sim.firstMissionEncounter(id,trace.bounds,pool,0);
  if(id===12)assert.deepEqual([state.x,state.y,state.x+state.width,state.y+state.height],trace.rasterRequests[0].destinationRect,'Original direct masked-canvas placement');
  for(const sample of trace.samples){
    if(sample.time)sim.firstMissionEncounterTick(state,sample.time);
    const label=`${trace.encounter}/${trace.seed}/${sample.time}`;
    if(id!==12&&id!==8)assert.deepEqual([state.x,state.y,state.x+state.width,state.y+state.height],sample.rect,`Original rectangle ${label}`);
    assert.equal(state.phase,sample.phase,`Original phase ${label}`);
    assert.equal(state.done,sample.done,`Original completion ${label}`);samples++;
  }
  assert.equal(JSON.stringify(state.events),JSON.stringify(trace.events),`Original sound events ${trace.encounter}/${trace.seed}`);
  if(id===8){
    assert.equal(JSON.stringify(state.stamps.map(stamp=>({time:stamp.time,frame:stamp.frame,rect:stamp.rect}))),
      JSON.stringify(trace.rasterRequests.map(row=>({time:row.time,frame:row.frame,rect:row.destinationRect}))),
      'Original permanent stamp frames, scales, positions and order');
    for(const stamp of state.stamps){const bitmap=sim.data.bitmaps[stamp.bitmap];assert.equal(bitmap.w,stamp.rect[2]-stamp.rect[0]);assert.equal(bitmap.h,stamp.rect[3]-stamp.rect[1]);}
  }
  if(trace.trajectory)assert.equal(JSON.stringify(state.path),JSON.stringify(trace.trajectory));
  if(trace.path)assert.equal(JSON.stringify(state.path),JSON.stringify(trace.path),'Original prepared image-bank path');
  if(id===6){assert.equal(state.sourceFlip,trace.sourceFlip);assert.equal(sim.firstMissionSeed,trace.finalRandom,'Original complete amoeba RNG state');}
  if(trace.flipped)assert.equal(state.flip,trace.flipped[0]);
  if(trace.beamRequests){
    assert.equal(JSON.stringify(state.target),JSON.stringify(trace.beamTargetRelative));
    assert.equal(JSON.stringify(state.beamRequests),JSON.stringify(trace.beamRequests));
  }
}
console.log(`ok — ${samples} executed-source encounter updates, complete cue timelines, clip phases and Done predicates`);

const canonical=value=>JSON.stringify(value,(_,item)=>item&&typeof item==='object'&&!Array.isArray(item)?Object.fromEntries(Object.keys(item).sort().map(k=>[k,item[k]])):item);
let motionStates=0;
for(const fixture of JSON.parse(readFileSync(new URL('tests/fixtures/mission-motion-source.json',root))).cases){
  const input=fixture.input;sim.firstMissionSeed=input.seed;
  const state=sim.firstMissionMotionCreate(input.bounds,0);if(input.fast)sim.firstMissionMotionFast(state);
  const withoutBounds=()=>Object.fromEntries(Object.entries(state).filter(([key])=>key!=='bounds'));
  assert.equal(JSON.stringify(withoutBounds()),JSON.stringify(fixture.initial));
  const samples=[];
  for(let now=0;now<=input.durationMs;now+=input.stepMs||20){
    const position=sim.firstMissionMotionTick(state,now).slice();
    samples.push(JSON.parse(JSON.stringify({time:now,position,state:withoutBounds(),finalRandom:sim.firstMissionSeed})));
  }
  const hash=createHash('sha256').update(canonical(samples)).digest('hex');
  assert.equal(hash,fixture.samplesSha256,'Original6 motion, filters and random consumption');motionStates+=samples.length;
}
console.log(`ok — ${motionStates} original integer motion/filter states and random draws`);
