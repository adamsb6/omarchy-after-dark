import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),read=p=>JSON.parse(readFileSync(new URL(p,root))),proof=read('tests/fixtures/spock-communicator-source.json');
sim.data=read('all/art/startrek/spock/index.json');
const cases=[...proof.rows,...proof.trajectories.flat()];
for(const {input,output}of cases){
 const state={...structuredClone(input)},events=[],result=sim.spockCommunicatorStep(state,input.now,events),actual={result};
 for(const key of Object.keys(output))if(key!=='result'&&key!=='events')actual[key]=state[key];actual.events=JSON.parse(JSON.stringify(events));
 assert.deepEqual(actual,output,JSON.stringify(input));
}
console.log(`ok — ${cases.length} original Spock communicator states, chirp/quote order, pose columns, deadlines and departure return values`);
