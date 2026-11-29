import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url);
const window={addEventListener(){},AfterDark:{define(){},setting:(el,name)=>el.settings[name]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document:{}});
const sim=new window.AfterDarkStarTrek({settings:{module:'mission'}});
sim.loaded(JSON.parse(readFileSync(new URL('all/art/startrek/mission/index.json',root))),{});
sim.w=640;sim.h=480;
let geometry=sim.firstMissionViewGeometry();
assert.equal(JSON.stringify(geometry),JSON.stringify({x:0,y:0,scale:1,fittedRect:[0,0,640,480],contentRect:[106,75,536,318]}));
const paths=[],colours=[];
const g={save(){},restore(){},translate(){},scale(){},beginPath(){paths.push([])},moveTo(x,y){paths.at(-1).push([x,y])},lineTo(x,y){paths.at(-1).push([x,y])},closePath(){},fill(){colours.push(this.fillStyle)}};
sim.firstMissionViewFrame(g,geometry);
assert.equal(paths.length,14,'Four source frame polygons plus two five-polygon console assemblies');
assert.deepEqual(colours.slice(0,4),['rgb(31,31,31)','rgb(31,31,31)','rgb(31,31,31)','rgb(63,63,63)']);
assert.deepEqual(paths[0],[[0,0],[72,45],[572,45],[640,0],[0,0]]);
sim.w=640;sim.h=360;geometry=sim.firstMissionViewGeometry();
assert.equal(geometry.x,80);assert.equal(geometry.y,0);assert.equal(geometry.scale,.75);
assert.equal(JSON.stringify(geometry.contentRect),JSON.stringify([159.5,56.25,482,238.5]));
console.log('ok — Mission source frame geometry, depth colors, original console polygons and aspect fit');

const traces=JSON.parse(readFileSync(new URL('tests/fixtures/mission-nomad-source.json',root)));
sim.w=640;sim.h=480;
for(const trace of traces){
  assert.deepEqual(trace.bounds,[0,0,640,480],'Factory0 uses the foreground frame rather than the viewscreen rectangle');
  sim.nomadSourceState=null;sim.images={3006:{width:54,height:208}};sim.stateTime=28;
  const expected=new Map(trace.samples.map(row=>[row.time,row]));
  for(let now=0;now<=trace.durationMilliseconds;now+=trace.clockStepMilliseconds){
    const state=sim.firstMissionNomadState(now/1000,()=>trace.seed===1992?.75:.25);
    const sample=expected.get(now);if(!sample)continue;
    assert.equal(state.phase,sample.phase,`Original phase at ${trace.seed}/${now}`);
    assert.deepEqual([state.x,state.y,state.x+54,state.y+208],sample.rect,`Original rectangle at ${trace.seed}/${now}`);
  }
}
console.log('ok — Nomad movement, both entry directions, strict timer gates and source clip phases match original-code oracles');

sim.w=640;sim.h=360;sim.nomadSourceState=null;
const nativeSize=sim.firstMissionNomadState(0,()=>.75);
assert.equal(nativeSize.x,614);assert.equal(nativeSize.y,126,'Foreground actor remains native size as vector frame fits a wide canvas');

for(const curve of JSON.parse(readFileSync(new URL('tests/fixtures/mission-curves-source.json',root)))){
  if(curve.count!==sim.data.missionSource.curveGenerator.weights.count)continue;
  assert.equal(JSON.stringify(sim.firstMissionCurve(curve.controls)),JSON.stringify(curve.points),'Original Q16 flight curve, including endpoint and quantization');
}
console.log('ok — original Q16 Bézier flight path matches every executed-source point');

for(const row of JSON.parse(readFileSync(new URL('tests/fixtures/mission-ranges-source.json',root))).values){
  sim.firstMissionSeed=row.seed;
  assert.equal(sim.firstMissionRange(row.bound),row.value,'Original high-word timer modulo');
  assert.equal(sim.firstMissionSeed,row.seedAfter,'Nonpositive bounds consume no draw');
}
console.log('ok — original timer RNG, modulo quirks and draw consumption');
