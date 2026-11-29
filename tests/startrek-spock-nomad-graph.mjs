import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),read=p=>JSON.parse(readFileSync(new URL(p,root))),proof=read('tests/fixtures/spock-nomad-graph-source.json');
sim.data=read('all/art/startrek/spock/index.json');let count=0;
for(const profile of proof.trajectories){
 let state=structuredClone(profile.initial);
 for(const callback of profile.callbacks){
  state.draw=callback.draw;const events=[],result=sim.spockNomadGraphStep(state,state.now,events),actual={result};
  for(const key of Object.keys(callback.output))if(!['events','result'].includes(key))actual[key]=state[key];actual.events=events;
  assert.deepEqual(JSON.parse(JSON.stringify(actual)),callback.output,JSON.stringify({seed:profile.initial.seed,async:state.asyncCapable,depth:state.depth,now:state.now}));
  count++;state.now+=50;
 }
 assert.equal(state.current,13,'Combined source graph must finish the encounter');
}
console.log(`ok — ${count} original combined Spock Nomad/scan/motion/drawing states across ${proof.trajectories.length} completed source trajectories, shared RNG and inline readiness`);
