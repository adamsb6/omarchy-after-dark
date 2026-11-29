import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url);
const read=path=>JSON.parse(readFileSync(new URL(path,root)));
const data=read('all/art/startrek/ship-panels/index.json');
const window={addEventListener(){},AfterDark:{define(){},desktop:()=>({}),setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});sim.data=data;
const traces=read('tests/fixtures/panels-shuttle-controller.json');
for(const {state,now,expected,cues} of traces.cases){
  const actual={...state},sounds=[];sim.cue=id=>sounds.push(id);sim.shuttleTick(actual,now);
  assert.deepEqual(actual,expected);assert.deepEqual(sounds,cues);
}
const native=read('tests/fixtures/panels-shuttle-rays.json');
for(const pose of native.positions){
  const pixels=new Set();
  sim.shuttleRay({fillRect(x,y,w,h){
    for(let yy=Math.max(50,y);yy<Math.min(250,y+h);yy++)
      for(let xx=Math.max(95,x);xx<Math.min(200,x+w);xx++)pixels.add(yy*300+xx);
  }},pose.position);
  const expected=new Set();
  pose.rows.forEach(([left,right],i)=>{for(let x=left;x<right;x++)expected.add((i+50)*300+x);});
  assert.deepEqual(pixels,expected,`Original ray position ${pose.position}`);
  assert.equal(pixels.size,pose.nativePixels);
}
assert.equal(native.exactFrames,58);assert.equal(native.positions.length,22);
assert.deepEqual(data.shuttleSource.cueMilliseconds,{'1104':401,'1108':502});
console.log(`ok — ${traces.cases.length} original Shuttle ticks and22 native ray masks; original panel background`);
