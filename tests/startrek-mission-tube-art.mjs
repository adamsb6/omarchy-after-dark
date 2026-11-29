import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),read=path=>JSON.parse(readFileSync(new URL(path,root)));
const window={addEventListener(){},AfterDark:{define(){},setting:(el,name)=>el.settings[name]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document:{}});
const sim=new window.AfterDarkStarTrek({settings:{module:'mission'}}),data=read('all/art/startrek/mission/index.json');
sim.loaded(data,Object.fromEntries(Object.entries(data.bitmaps).map(([id,meta])=>[id,{id,width:meta.w,height:meta.h}])));
sim.w=640;sim.h=360;
const plain=value=>JSON.parse(JSON.stringify(value));
const art=read('tests/fixtures/startrek-mission-tube-art.json'),palette=read('tests/fixtures/startrek-mission-tube-palette.json');
assert.equal(art.sourceSha256,data.actorData.sourceSha256);assert.equal(palette.sourceSha256,data.actorData.sourceSha256);
for(const expected of art.states){
  const rects=[],polygons=[];let points=[],ellipse=false;
  const rgb=context=>context.fillStyle.match(/\d+/g).map(Number);
  const context=new Proxy({
    beginPath(){points=[];ellipse=false;},moveTo(x,y){points.push([x-320,y-180]);},lineTo(x,y){points.push([x-320,y-180]);},
    ellipse(){ellipse=true;},fill(){if(!ellipse)polygons.push({kind:'polygon',rgb:rgb(this),points});},
    fillRect(x,y,w,h){rects.push({kind:'rect',rect:[x,y,x+w,y+h],rgb:rgb(this)});},drawImage(){}
  },{get:(target,key)=>target[key]??(()=>{})});
  const raster=sim.firstMissionTubeSurfaceSpans;
  // Check original46 drawing contracts independently of rasterization, whose
  //integer pixels are checked against native hashes in test_tube_electrical.
  sim.firstMissionTubeSurfaceSpans=points=>{polygons.push({kind:'polygon',rgb:rgb(context),points:plain(points)});return [];};
  sim.firstMissionTube(context,{head:0,arm:0,sleeve:0,electricalOn:!!expected.lamps,lightningOn:!!expected.surfaces});
  sim.firstMissionTubeSurfaceSpans=raster;
  assert.deepEqual([...rects,...polygons.slice(-3)],expected.events,'Original46 lamp and surface drawing contracts');
}
for(const expected of palette.palettes){
  const state={originalPalette:expected.initialRGB.map(color=>color.slice())};
  const current=expected.initialRGB.map(color=>color.slice());
  for(const tick of expected.states){
    sim.firstMissionTubePaletteSwap(state);
    for(const change of tick.changes){
      assert.deepEqual(current[change.index],change.before.map(value=>value/256),'Original palette before mutation');
      current[change.index]=change.after.map(value=>value/256);
    }
    assert.deepEqual(plain(state.palette),current,'Original45 + AD_MOD23 copy/nearest/set execution');
    const bytes=new Uint8ClampedArray(expected.initialRGB.flatMap(color=>[...color,173]));
    sim.firstMissionTubePalettePixels(bytes,state);
    assert.deepEqual(Array.from(bytes),current.flatMap(color=>[...color,173]),'Only corresponding original indexed pixels change; alpha survives');
  }
}
const state={initialized:true,head:0,arm:0,sleeve:0,headPhase:2,armPhase:2,headSteps:0,armSteps:0,
  headDeadline:99999,armDeadline:99999,flashPhase:1,flashSteps:2,flashDeadline:0,paletteSwapped:true,
  baseMode:0,start:0,duration:99999};
sim.firstMissionTubePaletteSwap(state);
assert.deepEqual(plain(state.palette[35]),[255,0,255]);
sim.firstMissionTubeTick(state,1000,()=>16384);
assert.equal(state.paletteSwapped,false);assert.equal(state.paletteCalls,1);
assert.deepEqual(plain(state.palette[35]),[255,0,255],'Resetting the timer flag does not restore the old palette');
assert.deepEqual(plain(sim.firstMissionTubeColor([191,63,0],state)),[255,0,255],'Literal hot-plate orange shares the mutated source index');
assert.deepEqual(plain(sim.firstMissionTubeColor([0,0,0],state)),[0,0,0]);
assert.deepEqual(plain(sim.firstMissionTubeColor([255,255,255],state)),[255,255,255],'Reserved black/white are preserved');
console.log('ok — original46 electrical drawing states and16 original45/AD_MOD23 palette mutations, persistent colors and pixel alpha');
