import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=path=>JSON.parse(readFileSync(new URL(path,root)));
const data=read('all/art/startrek/ship-panels/index.json');
const window={addEventListener(){},AfterDark:{define(){},desktop:()=>({}),setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});sim.data=data;
const plain=value=>JSON.parse(JSON.stringify(value));
const fixture=read('tests/fixtures/panels-intercom-controller.json');let count=0;
for(const profile of fixture.profiles){
  const cues=[];sim.cue=id=>cues.push(id);
  const state=sim.intercomCreate(0,profile.seed);
  assert.deepEqual(plain(state),profile.initial);assert.deepEqual(cues,profile.initialCues);
  for(const frame of profile.frames){
    cues.length=0;sim.intercomTick(state,frame.at);
    assert.deepEqual(plain(state),frame.expected,`${profile.seed} at${frame.at}ms`);
    assert.deepEqual(cues,frame.cues);count++;
  }
}
sim.images=Object.fromEntries(Object.entries(data.bitmaps).map(([id,b])=>[id,{width:b.w,height:b.h}]));
const ids=new Map(Object.entries(sim.images).map(([id,image])=>[image,id]));
for(const mode of [0,1]){
  const draws=[];sim.drawIntercom({drawImage:(image,...xy)=>draws.push({id:ids.get(image),xy})},{switch:mode});
  assert.deepEqual(draws,[{id:'intercom',xy:[0,0]},{id:'intercom-switch-'+mode,xy:[170,165]}]);
}
console.log(`ok — ${count} original Intercom ticks,5 initializers,100ms switch clock and shuffled original voices`);
