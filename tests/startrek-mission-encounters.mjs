import vm from 'node:vm';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url);
const window={addEventListener(){},AfterDark:{define(){},setting:(el,name)=>el.settings[name]??null}};
const document={};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document});
const sim=new window.AfterDarkStarTrek({settings:{module:'mission'}});
sim.loaded(JSON.parse(readFileSync(new URL('all/art/startrek/mission/index.json',root))),{});
const ids={nomad:0,plant:1,'red-humanoid':2,romulan:3,enterprise:4,'energy-hand':5,amoeba:6,tholian:7,'green-face':8,'botany-bay':9,station:10,'planet-killer':11,balok:12,klingon:13,battlecruiser:14};
let samples=0;
for(const trace of JSON.parse(readFileSync(new URL('tests/fixtures/mission-encounters-source.json',root)))){
  sim.firstMissionSeed=trace.seed;
  const id=ids[trace.encounter],description=sim.data.missionSource.encounterAudio.pools[id===3||id===13?'ships':'general'];
  const pool=sim.firstMissionPool(description.slots,description.weights);
  const state=sim.firstMissionEncounter(id,trace.bounds,pool,0);
  if(id===1)assert.equal(createHash('sha256').update(JSON.stringify(state.particles)).digest('hex'),trace.initialPlant.particlesSha256,'Original125 initial particle states and RNG order');
  if(id===12)assert.deepEqual([state.x,state.y,state.x+state.width,state.y+state.height],trace.rasterRequests[0].destinationRect,'Original direct masked-canvas placement');
  for(const sample of trace.samples){
    if(sample.time||id===1||id===4)sim.firstMissionEncounterTick(state,sample.time);
    const label=`${trace.encounter}/${trace.seed}/${sample.time}`;
    if(id!==12&&id!==8)assert.deepEqual([state.x,state.y,state.x+state.width,state.y+state.height],sample.rect,`Original rectangle ${label}`);
    assert.equal(state.phase,sample.phase,`Original phase ${label}`);
    assert.equal(state.done,sample.done,`Original completion ${label}`);samples++;
    if(id===4){
      for(const key of ['starfieldDivisor','phaseClock','phaseDuration','meltDuration'])assert.equal(state[key],sample[key],`Original Enterprise ${key} ${label}`);
      assert.equal(state.bankFrame,sample.imageFrame,`Original18-bank selection ${label}`);
      assert.equal(sim.firstMissionSeed,sample.random,`Original complete Enterprise RNG ${label}`);
    }
    if(id===1){
      assert.equal(createHash('sha256').update(JSON.stringify(state.particles)).digest('hex'),sample.plant.particlesSha256,`Original125 complete particle states ${label}`);
      assert.equal(createHash('sha256').update(state.sporeMask).digest('hex'),sample.plant.maskSha256,`Original49 persistent monochrome mask and pixel write order ${label}`);
      assert.equal(state.activeSpores,sample.plant.active,`Original spore decay count ${label}`);
      assert.equal(state.previousActiveSpores,sample.plant.previousActive,`Original previously active count ${label}`);
      assert.equal(JSON.stringify(state.sporeOrigin),JSON.stringify(sample.plant.origin),`Original mirrored spore origin ${label}`);
      assert.equal(JSON.stringify(state.sporeVelocity),JSON.stringify(sample.plant.velocityRect),`Original mirrored velocity limits ${label}`);
      const x=state.x+state.flower[0]-state.sporeOrigin[0],y=state.y+state.flower[1]-state.sporeOrigin[1];
      assert.deepEqual(state.sporeDeadline===undefined?[0,0,64,64]:[x,y,x+64,y+64],sample.plant.rect,`Original spore sprite placement ${label}`);
      assert.equal(sim.firstMissionSeed,sample.random,`Original complete random state ${label}`);
      for(const pose of trace.rasterRequests||[])if(pose.time===sample.time){
        const pixels=[],oldImages=sim.images;sim.images={4249:{id:4249}};
        sim.firstMissionPaintEncounter({save(){},restore(){},translate(){},scale(){},drawImage(){},fillRect:(x,y,w,h)=>pixels.push([x,y,w,h])},state);sim.images=oldImages;
        assert.deepEqual(pixels,pose.maskPixels.map(index=>[pose.rect[0]+index%64,pose.rect[1]+Math.floor(index/64),1,1]),'Production painter uses every original49 mask pixel, source placement and white1px size');
        assert.equal(state.flip,pose.flipped,'Original plant body orientation');
      }
    }
    if(id===2)assert.equal(state.starfieldDivisor,sample.starfieldDivisor,`Original signed starfield divisor ${label}`);
    if(id===5&&sample.imageFrame!==null){
      const controller=sim.data.missionSource.energyHandController;
      assert.equal(state.bitmap,sample.imageFrame<10?controller.imageBank[sample.imageFrame]:4239,`Original energy/hand image selection ${label}`);
    }
    if(id===14){
      assert.equal(JSON.stringify(state.projectiles.map(shot=>({index:shot.index,rect:[shot.x,shot.y,shot.x+32,shot.y+34],phase:shot.phase,done:shot.done,soundPhase:shot.soundPhase,frame:shot.frame}))),
        JSON.stringify(sample.projectiles),`Original two-slot projectile lifecycle and shared sound clock ${label}`);
      if(sample.imageFrame!==null){
        const controller=sim.data.missionSource.battlecruiserController;
        assert.equal(state.bitmap,controller.imageBanks[sample.flipped?1:0][sample.imageFrame],`Original flip-before-stretch bank ${label}`);
      }
    }
  }
  assert.equal(JSON.stringify(state.events),JSON.stringify(trace.events),`Original sound events ${trace.encounter}/${trace.seed}`);
  if(id===4){
    assert.equal(state.shrinking,trace.initialEnterprise.shrinking,'Original growth/shrink draw');
    assert.equal(JSON.stringify(state.meltRequests),JSON.stringify(trace.meltRequests),'Original Melt-change strict256 threshold and every request');
  }
  if(id===8){
    assert.equal(JSON.stringify(state.stamps.map(stamp=>({time:stamp.time,frame:stamp.frame,rect:stamp.rect}))),
      JSON.stringify(trace.rasterRequests.map(row=>({time:row.time,frame:row.frame,rect:row.destinationRect}))),
      'Original permanent stamp frames, scales, positions and order');
    for(const stamp of state.stamps){const bitmap=sim.data.bitmaps[stamp.bitmap];assert.equal(bitmap.w,stamp.rect[2]-stamp.rect[0]);assert.equal(bitmap.h,stamp.rect[3]-stamp.rect[1]);}
  }
  if(trace.trajectory)assert.equal(JSON.stringify(state.path),JSON.stringify(trace.trajectory));
  if(trace.path)assert.equal(JSON.stringify(state.path),JSON.stringify(trace.path),'Original prepared image-bank path');
  if(id===6){assert.equal(state.sourceFlip,trace.sourceFlip);assert.equal(sim.firstMissionSeed,trace.finalRandom,'Original complete amoeba RNG state');}
  if(id===2){
    assert.equal(state.sourceFlip,trace.flips.length>0,'Original red-only horizontal flip');
    assert.equal(state.bitmap,4230,'Growth ends on the separate, unflipped normal image');
    assert.equal(state.flip,false,'4230 does not inherit the red image orientation');
    assert.equal(sim.firstMissionSeed,trace.finalRandom,'Original complete humanoid RNG state');
  }
  if(id===5){
    assert.equal(state.bitmap,4239,'Original energy banks transition to the separate full hand image');
    assert.equal(state.removed,false,'Original hand remains until the camera changes');
    assert.equal(sim.firstMissionSeed,trace.finalRandom,'Original complete energy-hand RNG state');
  }
  if(id===7){
    assert.equal(state.doubleFlip,trace.flips.length>0,'Original conditional double-flip branch');
    assert.equal(sim.firstMissionSeed,trace.finalRandom,'Original complete Tholian RNG state');
    assert.equal(state.flip,false,'Two identical source horizontal flips preserve orientation');
  }
  if(id===14){
    assert.equal(sim.firstMissionSeed,trace.finalRandom,'Original complete battlecruiser RNG state');
    assert.equal(state.shots,trace.projectileRequests.length,'Original at-most-two projectile constructions');
    assert.ok(state.projectiles.every(shot=>shot.done),'Done waits for both projectile slots to empty');
  }
  if(trace.flipped)assert.equal(state.flip,trace.flipped[0]);
  if(trace.beamRequests){
    assert.equal(JSON.stringify(state.target),JSON.stringify(trace.beamTargetRelative));
    assert.equal(JSON.stringify(state.beamRequests),JSON.stringify(trace.beamRequests));
  }
}
console.log(`ok — ${samples} executed-source encounter updates, complete cue timelines, clip phases and Done predicates`);
const melt=JSON.parse(readFileSync(new URL('tests/fixtures/mission-melt-source.json',root))),
  masks=JSON.parse(readFileSync(new URL('tests/fixtures/mission-gdi-masks.json',root)));
for(const [i,fixture] of melt.cases.entries()){
  const result=sim.firstMissionMeltCommands(fixture.rect,fixture.level,fixture.resolution,fixture.seed);
  assert.equal(JSON.stringify(result.operations),JSON.stringify(fixture.operations),'Every original46 ring, gray and library RNG draw');
  assert.equal(result.finalRandom,fixture.finalRandom);
  const pixels=sim.firstMissionMeltMask(320,160,result.operations),packed=Buffer.alloc(6400);
  pixels.forEach((value,index)=>{if(value)packed[index>>3]|=128>>(index%8);});
  assert.equal(createHash('sha256').update(packed).digest('hex'),masks.cases[i].sourceMaskSha256,'Qualified native GDI brush phase and clipping');
}
for(const fixture of melt.grayCases){
  const result=sim.firstMissionMeltCommands([0,0,112,95],fixture.level,fixture.resolution);
  assert.equal(JSON.stringify(result.operations.slice(1).reverse().map(op=>op.color[0])),JSON.stringify(fixture.shades),'Original float32 Melt gray boundary cases');
}
console.log('ok — 670 original Melt paint commands,620 gray boundaries and50 native-qualified procedural masks');

// A native canvas stamp persists without replaying older stamps each frame.
// A dense original trace exercises thousands of stamps, not a two-second gate.
const sourceStamps=[],composites=[];
document.createElement=()=>({getContext:()=>({drawImage:(...args)=>sourceStamps.push(args)})});
sim.w=640;sim.h=480;sim.images={4240:{id:4240},4241:{id:4241}};
const stamped={id:8,stamps:[{bitmap:4240,rect:[10,20,45,69]},{bitmap:4241,rect:[50,60,82,109]}]};
const target={drawImage:(...args)=>composites.push(args)};
sim.firstMissionPaintEncounter(target,stamped);sim.firstMissionPaintEncounter(target,stamped);
assert.equal(sourceStamps.length,2,'Painting a second frame retains the existing canvas without replay');
stamped.stamps.push({bitmap:4240,rect:[1,2,36,51]});sim.firstMissionPaintEncounter(target,stamped);
assert.equal(sourceStamps.length,3,'Each new source stamp is rasterized exactly once');
assert.deepEqual(sourceStamps.map(args=>args.slice(1)),[[10,20],[50,60],[1,2]],'Original permanent stamp order and coordinates survive the cache');
assert.equal(composites.length,3);delete document.createElement;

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
