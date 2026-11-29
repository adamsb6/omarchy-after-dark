import fs from 'node:fs';import assert from 'node:assert/strict';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null,desktop:()=>({})}};
vm.runInNewContext(fs.readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});
const rows=JSON.parse(fs.readFileSync(new URL('tests/fixtures/tholian-enterprise-source.json',root))).rows;
for(const profile of rows){
 const random={seed:profile.seed},state=sim.tholianEnterpriseCreate(random),normal=v=>JSON.parse(JSON.stringify(v));
 const snapshot=()=>normal({rect:state.rect,directions:state.directions,seed:random.seed});
 assert.deepEqual(snapshot(),profile.initial);state.rect=sim.tholianEnterprisePlace(state,profile.viewport);
 assert.deepEqual(normal(state.rect),profile.placement);assert.deepEqual(snapshot(),profile.afterPlacement);
 for(const frame of profile.frames){
  const events=[{kind:'draw-front',point:[0,0],phase:0},...normal(sim.tholianEnterpriseMove(state,frame.large,frame.due,profile.cache)),...normal(sim.tholianEnterpriseDraw(state,profile.cache))];
  assert.deepEqual({at:frame.at,large:frame.large,due:frame.due,...snapshot(),nextAt:sim.tholianEnterpriseDeadline(state,frame.at),events},frame);
 }
}
console.log('ok —',rows.length*501,'original Tholian Enterprise placement/jitter/cache-overlay/deadline callbacks');
