import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';import{gunzipSync}from'node:zlib';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(p.endsWith('.gz')?gunzipSync(readFileSync(new URL(p,root))):readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=read('tests/fixtures/spock-lyre-graph-source.json.gz');sim.data=read('all/art/startrek/spock/index.json');
const pick=(state,output)=>Object.fromEntries(Object.entries(output).filter(([key])=>!['result','events'].includes(key)).map(([key,value])=>[key,value&&typeof value==='object'&&!Array.isArray(value)?pick(state[key],value):state[key]]));let count=0;
for(const profile of proof.trajectories){
 const state=structuredClone(profile.initial);state.prop.path=sim.spockPathCreate(state.prop.path.start,state.prop.path.end,state.prop.path.waves,10);
 for(const output of profile.callbacks){
  const events=[],result=sim.spockLyreGraphStep(state,state.now,events),actual={...pick(state,output),result,events};
  assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify({seed:profile.initial.seed,legacyDirection:state.legacyDirection,now:state.now}));count++;state.now+=25;
 }
 assert.equal(state.current,13,'Original complete Lyre graph must finish');
}
console.log(`ok — ${count} original combined Spock Lyre/flying-prop callbacks, ${proof.trajectories.length} completed trajectories, inline path/pass readiness, shared RNG and exact request/write order`);
