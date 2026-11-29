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

for(const row of JSON.parse(readFileSync(new URL('tests/fixtures/mission-cameras-source.json',root))).values){
  sim.firstMissionSeed=row.seed;
  assert.equal(sim.firstMissionChooseCamera(row.previous,row.forcedReturn),row.nextCamera,'Source camera weights, previous-camera retry and forced return');
  assert.equal(sim.firstMissionSeed,row.seedAfter,'Source camera chooser draw consumption');
}
for(const row of JSON.parse(readFileSync(new URL('tests/fixtures/mission-rectangles-source.json',root))).values){
  assert.equal(JSON.stringify(sim.firstMissionRectangles(row.start,row.end,row.count)),JSON.stringify(row.rectangles),'Original image-bank rectangles, signed differences and truncation');
}
console.log('ok — original camera chooser and image-bank rectangles match executed-source oracles');

for(const row of JSON.parse(readFileSync(new URL('tests/fixtures/mission-pool-source.json',root))).values){
  sim.firstMissionSeed=row.seed;
  const pool=sim.firstMissionPool(row.slots,row.weights);
  assert.equal(JSON.stringify(pool.values),JSON.stringify(row.initialValues),'Original initial weighted pool shuffle');
  assert.deepEqual(Array.from({length:row.count},()=>sim.firstMissionNext(pool)),row.draws,'Repeated source pool epochs and cue flags');
  assert.equal(JSON.stringify(pool.values),JSON.stringify(row.finalValues));
  assert.equal(pool.index,row.index);assert.equal(pool.history,row.history);assert.equal(sim.firstMissionSeed,row.seedAfter);
}
const voice=JSON.parse(readFileSync(new URL('tests/fixtures/mission-voice-source.json',root)));
for(const row of voice.values){
  sim.firstMissionSeed=row.seed;
  const description=voice.pools[row.camera],pool=sim.firstMissionPool(description.slots,description.weights);
  const actual=sim.firstMissionVoiceTimeline(pool,voice.lengthsMilliseconds,row.forcedReturn,row.soundDevice);
  assert.equal(JSON.stringify(actual),JSON.stringify(Object.fromEntries(Object.keys(actual).map(key=>[key,row[key]]))),'Original26 initial voice plan');
  assert.equal(sim.firstMissionSeed,row.seedAfter,'Voice-plan draw consumption');
}
console.log('ok — 540 original pool draws and 15 close-up voice plans, including no-device and forced-return branches');

const ticks=JSON.parse(readFileSync(new URL('tests/fixtures/mission-voice-ticks-source.json',root)));
for(const row of ticks.values){
  const {phase,mode,now,kind,quiet}=row.input;
  const actor={baseMode:mode},plan={start:0,phase,index:phase===3?1:0,cues:[1303,1304],times:[500,3000],
    duration:[1,2,3].includes(phase)?0xffffffff:10000,savedDuration:10000,voiceEnd:1000,kinds:[kind,0],quiet:[quiet,false],events:[]};
  sim.firstMissionVoiceTick(plan,actor,now);
  const actual={phase:plan.phase,mode:actor.baseMode,index:plan.index,times:plan.times,duration:plan.duration,
    voiceEnd:plan.voiceEnd,savedDuration:plan.savedDuration,events:plan.events};
  assert.equal(JSON.stringify(actual),JSON.stringify(Object.fromEntries(Object.keys(actual).map(key=>[key,row[key]]))),`Original26 tick ${JSON.stringify(row.input)}`);
}
console.log(`ok — ${ticks.values.length} original26 voice tick branches, strict timer boundaries, actor waits and duration restoration`);

for(const row of JSON.parse(readFileSync(new URL('tests/fixtures/mission-beams-source.json',root))).values){
  assert.equal(JSON.stringify(sim.firstMissionBeamLines(row.input.origin,row.input.target,row.input.alignTarget)),JSON.stringify(row.lines),'Original31 line endpoint offsets, alignment and four RGB bands');
}
console.log('ok — original31 phaser geometry, alignment and four source RGB bands');

const beamSource=sim.data.missionSource.beams,drawn=[];
sim.images={3005:{id:3005,width:213,height:53},...Object.fromEntries(beamSource.impactBitmaps.map(id=>[id,{id,width:22,height:26}]))};
const beamCanvas={save(){},restore(){},translate(){},scale(){},fillRect(){},drawImage(image,...coordinates){drawn.push({id:image.id,coordinates});}};
for(const row of JSON.parse(readFileSync(new URL('tests/fixtures/mission-beam-ticks-source.json',root))).values){
  for(const tick of row.timing){
    drawn.length=0;
    sim.firstMissionPaintEncounter(beamCanvas,{id:11,bitmap:3005,width:213,height:53,x:0,y:0,target:row.input.target,
      bounds:row.input.clip,beamActive:true,beamStart:0,last:tick.time});
    assert.equal(drawn.at(-1).id,beamSource.impactBitmaps[tick.impactFrame],'Original31 impact frame at exact150ms boundaries');
    assert.deepEqual(drawn.at(-1).coordinates,[row.input.target[0]-11,row.input.target[1]-13],'Impact sprite centered at source target');
  }
}
console.log('ok — 104 original31 impact-frame updates and native22×26 sprite placement');
