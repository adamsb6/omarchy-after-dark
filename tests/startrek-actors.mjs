import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),read=path=>JSON.parse(readFileSync(new URL(path,root)));
const cues=[];
const window={addEventListener(){},AfterDarkAudio:{effect(id){cues.push(id)}},AfterDark:{define(){},setting:(el,name)=>el.settings[name]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document:{}});
const make=slug=>{const data=read(`all/art/startrek/${slug}/index.json`),sim=new window.AfterDarkStarTrek({settings:{module:slug}});sim.loaded(data,Object.fromEntries(Object.entries(data.bitmaps).map(([id,meta])=>[id,{id,width:meta.w,height:meta.h}])));sim.w=640;sim.h=480;return sim;};
const spock=make('spock');
for(const table of [spock.data.actorData.pose,spock.data.actorData.heads,spock.data.actorData.bending,...Object.values(spock.data.actorData.sequences)]){
 for(let frame=0;frame<table.frames;frame++)for(const part of spock.firstSpockParts(table,frame))if(part.bank>=0){
  const id=spock.data.actorData.banks[part.bank]+part.frame;
  assert.ok(spock.images[id],`${table.source} frame ${frame} references missing ${id}`);
  assert.ok(Number.isFinite(part.x)&&Number.isFinite(part.y));
 }
}
// A hidden limb must not silently resurrect on an unchanged (-1) frame.
const hidden=spock.firstSpockParts({parts:1,frames:3,groups:[5,-2,-1],images:[2,-2,-1],centers:[[13,37],[-100,-100],[-100,-100]]},2)[0];
assert.equal(hidden.bank,-1);assert.equal(hidden.x,13);assert.equal(hidden.y,37);
assert.ok(spock.firstSpockPose(10).every(part=>part.bank!==6),'A complete bending pose hides the separate standing legs; columns are independent');
const music=spock.firstSpockLyre(0,()=>0);
assert.equal(music.events.map(e=>e.id).join(','),'1508,1508,1506,1508,1506');
assert.equal(music.events[0].time,1.575);assert.equal(music.events[1].time,2.615);assert.ok(music.duration>12&&music.duration<13);
spock.firstSpockLyre(9.7,()=>0);assert.deepEqual(cues,['1508','1508']);
spock.firstSpockLyre(9.7,()=>0);assert.equal(cues.length,2,'Repeated render must not replay a phrase');
assert.ok(spock.firstSpockLyreParts(.54).some(part=>part.bank===2&&part.frame===2),'Original lyre pickup bends before playing');
assert.ok(spock.firstSpockLyreParts(.54).some(part=>part.bank===7&&part.frame===1&&part.y===85),'Lyre rests near the feet during the pickup');
const phaserCalls=[],phaserContext=new Proxy({drawImage:(image,...xy)=>phaserCalls.push([image.id,...xy])},{get:(target,key)=>target[key]??(()=>{})});
spock.stateTime=120.8;spock.lastSpockFigure(phaserContext,200,300,{pose:'phaser'});
assert.ok(phaserCalls.some(row=>row[0]==='3216'),'Actual source firing pose, not the dropped-tricorder sequence');
// Source actions select audio through the actual typed renderer services.
// Display age no longer chooses a canned phaser/flower scene.
function sourceAction(action,stopOnPhaser=false){
 cues.length=0;const scene=spock.spockSceneCreate(640,480,42);scene.x=320;scene.y=180;scene.present=1;spock.spockSceneRefreshFigure(scene);spock.spockSpritePose(scene.figure,0);
 const profile=spock.spockPaletteCreate(spock.data.spockSource.raster.profile),screen=spock.spockRasterSurface(640,480,profile.paletteId),renderer=spock.spockRasterArena(scene,screen,profile),services=spock.spockRendererServices(renderer);renderer.services=services;scene.services=services;
 spock.spockSceneActorCreate(scene,action,0,services);
 for(let now=0;now<60000&&scene.current!==13;now+=20){spock.spockSceneTick(scene,now,services);if(stopOnPhaser&&cues.includes('1902'))break;}
}
sourceAction(7,true);assert.deepEqual(cues,['1902'],'Actual phaser action binds its original1902 cue');
sourceAction(2);assert.ok(!cues.includes('1909'),'Drop sound is not associated with scanner/flower action');
const mission=make('mission'),calls=[];
const g=new Proxy({drawImage:(image,...xy)=>calls.push([image.id,...xy])},{get:(target,key)=>target[key]??(()=>{})});
mission.firstMissionKirk(g,15);
assert.deepEqual(calls.find(row=>row[0]==='mission-kirk-opaque-3480'),['mission-kirk-opaque-3480',135,9]);
assert.deepEqual(calls.find(row=>row[0]==='mission-kirk-opaque-3481'),['mission-kirk-opaque-3481',311,9]);
assert.deepEqual(calls.find(row=>row[0]==='mission-kirk-opaque-3490'),['mission-kirk-opaque-3490',541,21]);
assert.deepEqual(calls.find(row=>row[0]==='3560'),['3560',265,270]);
assert.deepEqual(calls.find(row=>row[0]==='3430'),['3430',283,155]);
mission.w=800;mission.h=600;calls.length=0;mission.firstMissionKirk(g,15);
assert.deepEqual(calls.find(row=>row[0]==='3560'),['3560',345,330],'Screen center shifts without enlarging the original character');
console.log('ok — source actor tables, hidden limbs, original lyre phrase events, exact Mission components');
