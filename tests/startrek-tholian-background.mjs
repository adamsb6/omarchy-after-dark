import fs from 'node:fs';import assert from 'node:assert/strict';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null,desktop:()=>({})}};
vm.runInNewContext(fs.readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});
const rows=JSON.parse(fs.readFileSync(new URL('tests/fixtures/tholian-background-source.json',root))).rows,normal=v=>JSON.parse(JSON.stringify(v));
for(const row of rows){
 const random={seed:row.seed},state=sim.tholianStarsCreate(random,row.viewport);
 assert.deepEqual(normal({seed:random.seed,small:state.small,active:state.active,large:state.large,events:state.events}),row.initial);
 for(const frame of row.frames){
  const before=state.active.slice(),events=normal(sim.tholianStarBlink(state,row.protected)),changed=[];
  for(let i=0;i<250;i++)if(state.active[i]!==before[i])changed.push([i,state.active[i]]);
  assert.deepEqual({seed:random.seed,changed,events},frame);
 }
 assert.deepEqual(normal(sim.tholianCacheDeparture(state,row.cache,row.spriteRect)),row.departure);
}
console.log('ok —',rows.length*501,'original blink callbacks and12 full800-draw star initializations/cache departures');
for(const row of JSON.parse(fs.readFileSync(new URL('tests/fixtures/tholian-background-source.json',root))).preparations){
 const state={captured:row.captured},events=normal(sim.tholianCachePrepare(state,row.clear,[170,130,410,272]));
 assert.deepEqual({clear:row.clear,captured:row.captured,after:state.captured,events},row);
}
console.log('matched all4 cache-clear/capture branches');
const native=JSON.parse(fs.readFileSync(new URL('docs/star-trek-tholian-native-stars.json',root))),
  scene=sim.tholianDirectorCreate(native.seed,native.viewport),stars=sim.tholianStarsCreate(scene.random,native.viewport),
  sorted=points=>normal(points).sort((a,b)=>a[1]-b[1]||a[0]-b[0]);
assert.deepEqual(sorted(stars.large),native.positions,'All25 original guest fixed-star positions match the production constructor/random stream');
console.log('matched25 native fixed stars and constructor random ordering');
