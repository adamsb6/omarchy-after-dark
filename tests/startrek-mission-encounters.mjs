import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url);
const window={addEventListener(){},AfterDark:{define(){},setting:(el,name)=>el.settings[name]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document:{}});
const sim=new window.AfterDarkStarTrek({settings:{module:'mission'}});
sim.loaded(JSON.parse(readFileSync(new URL('all/art/startrek/mission/index.json',root))),{});
const ids={nomad:0,romulan:3,'botany-bay':9,'planet-killer':11,balok:12,klingon:13};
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
    if(id!==12)assert.deepEqual([state.x,state.y,state.x+state.width,state.y+state.height],sample.rect,`Original rectangle ${label}`);
    assert.equal(state.phase,sample.phase,`Original phase ${label}`);
    assert.equal(state.done,sample.done,`Original completion ${label}`);samples++;
  }
  assert.equal(JSON.stringify(state.events),JSON.stringify(trace.events),`Original sound events ${trace.encounter}/${trace.seed}`);
  if(trace.trajectory)assert.equal(JSON.stringify(state.path),JSON.stringify(trace.trajectory));
  if(trace.flipped)assert.equal(state.flip,trace.flipped[0]);
  if(trace.beamRequests){
    assert.equal(JSON.stringify(state.target),JSON.stringify(trace.beamTargetRelative));
    assert.equal(JSON.stringify(state.beamRequests),JSON.stringify(trace.beamRequests));
  }
}
console.log(`ok — ${samples} executed-source encounter updates, complete cue timelines, clip phases and Done predicates`);
