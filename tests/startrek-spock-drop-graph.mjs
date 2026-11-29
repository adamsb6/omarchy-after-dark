import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=read('tests/fixtures/spock-drop-graph-source.json');sim.data=read('all/art/startrek/spock/index.json');
const pick=(state,output)=>Object.fromEntries(Object.entries(output).filter(([key])=>!['result','events'].includes(key)).map(([key,value])=>[key,value&&typeof value==='object'&&!Array.isArray(value)?pick(state[key],value):state[key]]));let count=0;
for(const profile of proof.trajectories){
 const state=structuredClone(profile.initial);
 for(const output of profile.callbacks){
  const events=[],result=sim.spockDropGraphStep(state,state.now,events),actual={...pick(state,output),result,events};
  assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify({seed:profile.initial.seed,async:state.asyncCapable,now:state.now}));count++;state.now+=25;
 }
 assert.equal(state.current,13,'Original complete drop graph must finish');
}
console.log(`ok — ${count} original combined Spock Drop/Scan/Flower/Poof callbacks, ${proof.trajectories.length} completed trajectories, inline readiness and exact request/write order`);
