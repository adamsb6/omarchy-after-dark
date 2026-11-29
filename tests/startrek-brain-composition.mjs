import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url);
const data=JSON.parse(readFileSync(new URL('all/art/startrek/brain-cells/index.json',root)));
const window={addEventListener(){},AfterDark:{define(){},desktop:()=>({}),setting:(el,key)=>el.settings[key]??null}};
const g=new Proxy({},{get:(_target,key)=>(...args)=>calls.push([key,...args])}),calls=[];
const document={createElement:()=>({getContext:()=>g})};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console});
const images=Object.fromEntries(Object.entries(data.bitmaps).map(([id,meta])=>[id,{id,width:meta.w,height:meta.h}]));
const sim=new window.AfterDarkStarTrek({settings:{module:'brain-cells'}});sim.loaded(data,images);sim.resize(640,360);
const cell={a:0,x:300,y:200,vx:10,brainVariant:0};
sim.drawBrainCell(g,cell,4);
let draws=calls.filter(([name])=>name==='drawImage');
assert.deepEqual(draws.map(([,image])=>image.id),['1400','1402'],'A complete cell uses two different original halves');
assert.deepEqual(draws.map(call=>call.slice(2)),[[0,0,46,81,0,0,46,81],[0,0,39,72,0,0,39,72]]);
assert.ok(calls.some(call=>call[0]==='translate'&&call[1]===-46&&call[2]===-40));
assert.ok(calls.some(call=>call[0]==='translate'&&call[1]===0&&call[2]===-31));
calls.length=0;sim.drawBrainCell(g,cell,8);
draws=calls.filter(([name])=>name==='drawImage');
assert.deepEqual(draws.map(call=>call.slice(2)),[[0,0,54,92,0,0,54,92],[0,0,43,80,0,0,43,80],[0,0,54,48,0,0,54,48]],'Precomputed Windows bank sampling reaches the browser without another resampling pass');
calls.length=0;sim.drawBrainCell(g,cell,13);
draws=calls.filter(([name])=>name==='drawImage');
assert.ok(draws.every(([,image])=>image.id.startsWith('brain-stretch-')),'Edge pose selects precomputed runtime GDI stretch');
assert.ok(draws.some(([,image])=>image.id.endsWith('-flip1')),'Original bank flip is included in the exported pixels');
assert.ok(calls.filter(([name])=>name==='scale').every(([,x,y])=>x===1&&y===1),'Preflipped runtime banks are not flipped a second time');
for(let variant=0;variant<4;variant++)for(let state=0;state<22;state++){
  calls.length=0;cell.brainVariant=variant;sim.drawBrainCell(g,cell,state);
  draws=calls.filter(([name])=>name==='drawImage');assert.ok(draws.length>=1&&draws.length<=4);
  for(const [,image,sx,sy,sw,sh,dx,dy,dw,dh] of draws){
    assert.ok(sx>=0&&sy>=0&&sw>0&&sh>0&&dw>0&&dh>0);
    assert.ok(sx+sw<=image.width&&sy+sh<=image.height,'Browser source crop stays inside original DIB');
  }
}
for(let frame=0;frame<100;frame++){
  cell.a=frame/4;const parts=sim.brainCellParts(cell);
  assert.ok(parts.length>=2,'Ordinary animation never mistakes an isolated half for a complete cell');
}
console.log('ok — all 88 Brain Cells state/variant combinations, resized breathing banks and bounded browser crops');
