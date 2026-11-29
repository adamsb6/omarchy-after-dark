import fs from 'node:fs';import assert from 'node:assert/strict';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null,desktop:()=>({})}};
vm.runInNewContext(fs.readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});
const create=(...args)=>sim.dissolveCreate(...args),step=(...args)=>JSON.parse(JSON.stringify(sim.dissolveStep(...args)));
const pixel=(dc,x,y)=>(x+1)|((y+2)<<8)|(dc<<16);
const data=JSON.parse(fs.readFileSync(new URL('tests/fixtures/xdissolve-source.json',root))).cases;
for(const c of data){
 const s=create(...c.size,c.chunk);
 for(const row of c.rows){
  const out=step(s,c.mask?(x,y)=>(x+y)%3!==0:null),events=[];
  for(const [x,y] of out.points)events.push({kind:'set',dc:2,x,y,colour:c.fill?0x563412:pixel(1,x,y)});
  if(out.result===2){
   const [x,y]=out.tail;
   if(c.fill&&c.mask)events.push({kind:'copy',dc:2,x,y,w:1,h:1,fromDc:3,sx:x,sy:y,rop:0xee0086});
   else if(c.fill)events.push({kind:'set',dc:2,x,y,colour:0x563412});
   else if(c.mask){events.push({kind:'copy',dc:2,x,y,w:1,h:1,fromDc:3,sx:x,sy:y,rop:0x8800c6});events.push({kind:'copy',dc:2,x,y,w:1,h:1,fromDc:1,sx:x,sy:y,rop:0xee0086});}
   else events.push({kind:'copy',dc:2,x,y,w:1,h:1,fromDc:1,sx:x,sy:y,rop:0xcc0020});
  }
  try{assert.deepEqual({result:out.result,state:out.state,events},row);}catch(e){console.log('FAILED',c.size,c.chunk,c.mask,c.fill);throw e;}
 }
}
console.log('Matched',data.length,'original XDissolve cases');

const empty=sim.dissolveCreate(0,10);assert.equal(step(empty).result,2);
const transparent=sim.dissolveCreate(640,480,400);let frames=0,total=0,final;
while(!transparent.done){
  final=step(transparent,()=>false,8192);assert.equal(final.points.length,0);assert.ok(final.iterations<=8192);
  total+=final.iterations;assert.ok(++frames<100);
}
assert.equal(total,2**19-1);assert.ok(frames>1);assert.ok(final.tail);
console.log('ok — transparent dissolve masks yield while preserving every original LFSR candidate');
