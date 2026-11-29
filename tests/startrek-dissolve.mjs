import fs from 'node:fs';import assert from 'node:assert/strict';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null,desktop:()=>({})}};
vm.runInNewContext(fs.readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});
const create=(...args)=>sim.dissolveCreate(...args),step=(...args)=>JSON.parse(JSON.stringify(sim.dissolveStep(...args)));
const pixel=(dc,x,y)=>(x+1)|((y+2)<<8)|(dc<<16);
const fixture=JSON.parse(fs.readFileSync(new URL('tests/fixtures/xdissolve-source.json',root))),data=fixture.cases;
function raster(c,x,y,forceRaster=false){
 const [dx,dy]=forceRaster&&(x>=c.size[0]||y>=c.size[1])?[0,0]:c.origin, set=()=>({kind:'set',dc:2,x:x+dx,y:y+dy,colour:c.fill?0x563412:pixel(1,x,y)}),
  copy=(fromDc,rop)=>({kind:'copy',dc:2,x:x+dx,y:y+dy,w:1,h:1,fromDc,sx:x,sy:y,rop});
 if(!c.slowMonitor&&!forceRaster)return [set()];
 if(c.fill&&!c.mask)return [set()];
 if(c.mask)return c.fill?[copy(3,0xee0086)]:[copy(3,0x8800c6),copy(1,0xee0086)];
 return [copy(1,0xcc0020)];
}
for(const c of data){
 const s=create(...c.size,c.chunk);
 for(const row of c.rows){
  const out=step(s,c.mask&&!c.slowMonitor?(x,y)=>(x+y)%3!==0:null),events=[];
  for(const [x,y] of out.points)events.push(...raster(c,x,y));
  if(out.result===2)events.push(...raster(c,...out.tail,true));
  try{assert.deepEqual({result:out.result,state:out.state,events},row);}catch(e){console.log('FAILED',c.size,c.chunk,c.mask,c.fill,c.slowMonitor);throw e;}
 }
}
for(const c of fixture.staticCases){
 // Static32:08c5 reads a mask on the GetPixel backend, but does not reject
 // white mask points as Time does. The final raster tail remains identical.
 const s=create(...c.size,2147483647),out=step(s),events=[];
 assert.equal(out.result,2);
 for(const [x,y] of out.points)events.push(...raster(c,x,y));
 events.push(...raster(c,...out.tail,true));assert.deepEqual(events,c.events);
}
console.log('Matched',data.length,'original XDissolve Time cases and',fixture.staticCases.length,'static/backend cases');

const empty=sim.dissolveCreate(0,10);assert.equal(step(empty).result,2);
const transparent=sim.dissolveCreate(640,480,400);let frames=0,total=0,final;
while(!transparent.done){
  final=step(transparent,()=>false,8192);assert.equal(final.points.length,0);assert.ok(final.iterations<=8192);
  total+=final.iterations;assert.ok(++frames<100);
}
assert.equal(total,2**19-1);assert.ok(frames>1);assert.ok(final.tail);
console.log('ok — transparent dissolve masks yield while preserving every original LFSR candidate');
