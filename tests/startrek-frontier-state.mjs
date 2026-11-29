// FRONTIER.AD Windows1992 scene transitions and Q16 flyby bounds. References
// are code offsets in docs/star-trek-frontier-state.json; no VM/audio required.
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),data=JSON.parse(readFileSync(new URL('all/art/startrek/final-frontier/index.json',root)));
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
  const modes=new Set(Array.from({length:20},(_,i)=>sim.firstFrontierChoose(previous,()=>i/20)));
  assert.ok(!modes.has(previous),'Chooser rejects its immediately previous mode');
  assert.equal(modes.size,4);
}
settings['show-title']='no';
for(let previous=0;previous<5;previous++)for(let i=0;i<20;i++)assert.notEqual(sim.firstFrontierChoose(previous,()=>i/20),4);
settings['show-title']='yes';
for(const selection of [0,1]){
  const state=sim.firstFrontierEnter(selection);
  assert.equal(state.kind,'stars');assert.equal(state.duration,6.15);
}
sim.firstFrontierEnter(2,false,()=>.75);
const red=sim.firstFrontierState;assert.equal(red.kind,'partial');assert.equal(red.duration,44.35);
assert.equal(red.y,430);assert.ok(red.x>=0 && red.x<96);
assert.ok(red.shipY>=177 && red.shipY<354);
draws.length=0;sim.final_frontier(ctx,10);
assert.equal(draws.at(-1)[0],1810);assert.equal(draws.at(-1)[1],79,'10seconds=>200pixels from padded left edge−247, plus5padding+121center');
for(const value of [.25,.75]){
  const state=sim.firstFrontierEnter(3,false,()=>value);
  assert.equal(state.duration,15);assert.equal(state.y,200);assert.equal(state.shipY,110);
  assert.equal(state.shipX,state.flip?state.x+176:state.x-125);
}
sim.firstFrontierEnter(4);assert.equal(sim.firstFrontierState.duration,20);
draws.length=0;sim.final_frontier(ctx,1);assert.deepEqual(draws.at(-1).slice(0,3),[1880,320,360]);
sim.resize(640,480);sim.final_frontier(ctx,0);assert.equal(sim.firstFrontierState.kind,'stars','New canvas restarts source startup state');
console.log('ok — Frontier original chooser, startup/scene clocks, Q16 flyby bounds and planet/Enterprise placement');
