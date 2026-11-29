import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=path=>JSON.parse(readFileSync(new URL(path,root)));
const data=read('all/art/startrek/ship-panels/index.json');
const window={addEventListener(){},AfterDark:{define(){},desktop:()=>({}),setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});sim.data=data;
const plain=value=>JSON.parse(JSON.stringify(value));
if(process.argv.includes('--paint-native')){
  const proof=read('tools/startrek-panels-coolant.json'),frames=[];sim.images={coolant:{}};
  for(const frame of proof.frames.filter(row=>row.differentPixels===0)){
    const commands=[];
    const g={drawImage:()=>commands.push({image:'coolant',x:0,y:0}),fillRect:(...rect)=>commands.push({rect,colour:g.fillStyle})};
    sim.drawCoolant(g,frame);frames.push({frame:frame.frame,commands,expected:frame.pixelsSha256});
  }
  writeFileSync(1,JSON.stringify(frames));process.exit(0);
}
const fixture=read('tests/fixtures/panels-coolant-controller.json');let count=0;const observed=new Set();
for(const profile of fixture.profiles){
  const state=sim.coolantCreate(0,profile.seed,profile.asyncCapable);
  if(profile.forcedBoundaryState){state.positions=[1,143,38,84];state.velocities=[-1,1,-1,1];}
  assert.deepEqual(plain(state),profile.initial);
  for(const frame of profile.frames){
    const cues=[];sim.cue=id=>cues.push(id);sim.coolantTick(state,frame.at);
    assert.deepEqual(plain(state),frame.expected,`${profile.seed}/${profile.asyncCapable} at${frame.at}ms`);
    assert.deepEqual(cues,frame.cues);cues.forEach(id=>observed.add(id));count++;
  }
}
assert.deepEqual([...observed].sort(),[1108,1110,1906]);
console.log(`ok — ${count} original Coolant ticks,12 profiles,bounded bars,alarm threshold and both audio-capability branches`);
