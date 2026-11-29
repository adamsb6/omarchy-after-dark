import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=path=>JSON.parse(readFileSync(new URL(path,root)));
const data=read('all/art/startrek/ship-panels/index.json');
const window={addEventListener(){},AfterDark:{define(){},desktop:()=>({}),setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});sim.data=data;
const plain=value=>JSON.parse(JSON.stringify(value));
const fixture=read('tests/fixtures/panels-clock-controller.json');let count=0;
for(const profile of fixture.profiles){
  assert.deepEqual(plain(sim.clockCreate(...profile.time,profile.initial.last,profile.initial.seed)),profile.initial);
  const state=plain(profile.initial);
  for(const frame of profile.frames){
    const cues=[];sim.cue=id=>cues.push(id);sim.clockTick(state,frame.at);
    assert.deepEqual(state,frame.expected,`${profile.time} at ${frame.at}ms`);
    assert.deepEqual(cues,frame.cues);count++;
  }
}
sim.images=Object.fromEntries(Object.entries(data.bitmaps).map(([id,b])=>[id,{width:b.w,height:b.h}]));
const ids=new Map(Object.entries(sim.images).map(([id,image])=>[image,id]));const draws=[],clips=[];
const g=new Proxy({drawImage:(image,...xy)=>draws.push({id:ids.get(image),xy}),rect:(...r)=>clips.push(r)},
  {get:(o,k)=>o[k]||(()=>{})});
const state=sim.clockCreate(12,34,56);state.lamps=[1,2];sim.drawClock(g,state);
assert.deepEqual(draws.map(d=>d.id),['chronometer',...data.clockSource.wheels,'clock-lamp-1','clock-lamp-2']);
assert.deepEqual(clips,[[90,80,280,18]]);
for(let i=0;i<6;i++)assert.deepEqual(draws[i+1].xy,[data.clockSource.x[i],state.tops[i]]);
assert.equal(data.clockSource.cueMilliseconds,234);
console.log(`ok — ${count} original Chronometer ticks,8 initializers,12-hour carries and original wheel/lamp assets`);
