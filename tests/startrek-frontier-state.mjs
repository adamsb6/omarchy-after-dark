// FRONTIER.AD Windows1992 scene transitions and Q16 flyby bounds. References
// are code offsets in docs/star-trek-frontier-state.json; no VM/audio required.
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),data=JSON.parse(readFileSync(new URL('all/art/startrek/final-frontier/index.json',root)));
const original=JSON.parse(readFileSync(new URL('tests/fixtures/frontier-original-motion.json',root)));
const draws=[],imageDraws=[];
const ctx=new Proxy({drawImage:(...args)=>imageDraws.push(args)}, {get:(object,key)=>key in object?object[key]:()=>{}});
const document={createElement:()=>({width:0,height:0,getContext:()=>ctx})};
const window={addEventListener(){},AfterDark:{define(){},desktop:()=>({}),setting:(el,key)=>el.settings[key]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console});
const settings={...data.defaults,module:'final-frontier'},sim=new window.AfterDarkStarTrek({settings});
sim.loaded(data,Object.fromEntries(Object.entries(data.bitmaps).map(([id,meta])=>[id,{...meta,id}])));sim.resize(640,480);
sim.cue=()=>{};sim.draw=(_g,...args)=>draws.push(args);
sim.firstFrontierGlobe=(id)=>({id,width:256,height:id===2010?50:256});
sim.final_frontier(ctx,11.14);
assert.equal(sim.firstFrontierState.kind,'stars','Constructor9:0a9a adds11150ms before the opening flyby');
sim.final_frontier(ctx,.02);
assert.equal(sim.firstFrontierState.kind,'flyby');
assert.ok(imageDraws.some(args=>args[0].id==='1800'));
assert.equal(sim.firstFrontierState.duration,.84,'30 source frames,28ms each');
const frames=sim.firstFrontierFlybyFrames();
assert.equal(frames.length,30);
assert.deepEqual(JSON.parse(JSON.stringify(frames[0])),{id:1800,w:1,h:7});
assert.deepEqual(JSON.parse(JSON.stringify(frames[7])),{id:1801,w:106,h:48});
assert.deepEqual(JSON.parse(JSON.stringify(frames[14])),{id:1802,w:240,h:94});
assert.deepEqual(JSON.parse(JSON.stringify(frames[15])),{id:1803,w:276,h:143});
assert.deepEqual(JSON.parse(JSON.stringify(frames[29])),{id:1804,w:26,h:27});
const stars=[];sim.firstFrontierStarfield({fillRect:(...rect)=>stars.push(rect)});
assert.equal(stars.length,51,'One background and50 original star slots');
assert.ok(stars.slice(1).every(rect=>rect[2]===1&&rect[3]===1));
for(let previous=0;previous<5;previous++){
  sim.firstFrontierSeed=1;
  const modes=new Set(Array.from({length:500},()=>sim.firstFrontierChoose(previous)));
  assert.ok(!modes.has(previous),'Chooser rejects its immediately previous mode');
  assert.equal(modes.size,4);
}
settings['show-title']='no';
for(let previous=0;previous<5;previous++)for(let i=0;i<500;i++)assert.notEqual(sim.firstFrontierChoose(previous),4);
settings['show-title']='yes';
for(const selection of [0,1]){
  const state=sim.firstFrontierEnter(selection);
  assert.equal(state.kind,'stars');assert.equal(state.duration,6.15);
}
sim.firstFrontierEnter(2,false,()=>.75);
const red=sim.firstFrontierState;assert.equal(red.kind,'partial');assert.equal(red.duration,Infinity,'The side rectangle leaving the screen ends the mode');
assert.equal(red.y,430);assert.ok(red.x>=0 && red.x<96);
assert.ok(red.shipY>=177 && red.shipY<354);
draws.length=0;sim.final_frontier(ctx,10);
assert.equal(draws.at(-1)[0],1810);assert.equal(draws.at(-1)[1],-118,'Bounded logical catch-up cannot teleport the ship after a long pause');
red.lastMove=0;red.age=0;red.shipLeft=0;red.sideSpeed=1;red.lateMoves=0;
for(let frame=1;frame<=10;frame++){red.age=frame*.11;sim.firstFrontierMoveSide(red);}
assert.equal(red.sideSpeed,2,'Ten repeatedly late frames increase speed');
red.age=red.lastMove+.11;sim.firstFrontierMoveSide(red);assert.equal(red.lateMoves,0,'Lateness threshold rises with movement speed');
for(let frame=11;frame<=40;frame++){red.age+=.21;sim.firstFrontierMoveSide(red);}
assert.equal(red.sideSpeed,3,'Original lateness adjustment caps at3pixels/update');
red.age=red.lastMove+.051;sim.firstFrontierMoveSide(red);assert.equal(red.lateMoves,0,'Timely frame clears the late counter');
const star={x:420,y:240,dx:100,dy:0,z:800,speed:1};sim.firstFrontierMoveStar(star,800);
assert.equal(star.z,799);assert.equal(star.x,420);
star.z=400;sim.firstFrontierMoveStar(star,800);assert.equal(star.x,520,'Integer perspective divides by remaining depth');
for(const sample of original.radial){
  const point={dx:sample.dx,dy:sample.dy,z:sample.z,speed:sample.speed};
  sim.firstFrontierMoveStar(point,800);
  assert.deepEqual([point.x,point.y,point.z],[sample.nextX,sample.nextY,sample.nextZ],'Original7:0298 integer perspective');
}
for(const sample of original.lateness){
  const state={age:1+sample.milliseconds/1000,lastMove:1,sideSpeed:sample.speed,lateMoves:sample.initialCounter,shipLeft:0,flip:false};
  sim.firstFrontierMoveSide(state);
  assert.deepEqual([state.sideSpeed,state.lateMoves],[sample.nextSpeed,sample.nextCounter],'Original11:08ec timing boundaries');
}
sim.firstFrontierSeed=original.randomSeed;
assert.deepEqual(Array.from({length:32},()=>sim.firstFrontierRandom()),original.random,'Original1:03fb random sequence and modulo draw consumption');
for(const value of [.25,.75]){
  const state=sim.firstFrontierEnter(3,false,()=>value);
  assert.equal(state.duration,15);assert.equal(state.y,200);assert.equal(state.shipY,138);
  assert.equal(state.shipX,state.flip?state.x+176:state.x-100);
}
draws.length=0;sim.final_frontier(ctx,.05);assert.equal(draws.at(-1)[0],1811,'Original crescent uses shared XEnterprise front art, not blurry flyby rear1803');
sim.firstFrontierEnter(4);assert.equal(sim.firstFrontierState.duration,20);
draws.length=0;sim.final_frontier(ctx,1);assert.deepEqual(draws.at(-1).slice(0,3),[1880,320,360]);
sim.resize(640,480);sim.final_frontier(ctx,0);assert.equal(sim.firstFrontierState.kind,'stars','New canvas restarts source startup state');
for(const selection of [0,2,3,4]){
  const runs=[30,60,144].map(rate=>{
    const other=new window.AfterDarkStarTrek({settings:{...settings,'spin-planets':'yes'}});
    other.loaded(data,Object.fromEntries(Object.entries(data.bitmaps).map(([id,meta])=>[id,{...meta,id}])));other.resize(640,480);
    other.cue=()=>{};other.draw=()=>{};other.firstFrontierGlobe=()=>null;
    other.firstFrontierSeed=1;other.firstFrontierEnter(selection);other.firstFrontierState.duration=Infinity;
    for(let frame=0;frame<rate*5;frame++)other.final_frontier(ctx,1/rate);
    const state=other.firstFrontierState;
    return JSON.stringify({angle:state.angle,shipLeft:state.shipLeft,stars:other.firstFrontierStars});
  });
  assert.equal(runs[0],runs[1],'30Hz and60Hz have equal normalized motion at5seconds');
  assert.equal(runs[0],runs[2],'30Hz and144Hz have equal normalized motion at5seconds');
}
console.log('ok — Frontier original chooser, startup/scene clocks, Q16 flyby bounds and planet/Enterprise placement');
