import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),read=p=>JSON.parse(readFileSync(new URL(p,root))),proof=read('tests/fixtures/spock-greeting-source.json');
sim.data=read('all/art/startrek/spock/index.json');
const cases=[...proof.constructors,...proof.rows,...proof.trajectories.flat()];
for(const {input,output}of cases){
 const state=structuredClone(input),events=[],name={0:'Greeting',1:'Salute',12:'Nomad'}[state.action],method=`spock${name}${state.constructor===true?'Create':'Step'}`;
 const result=sim[method](state,input.now,events),actual={};if(state.constructor!==true)actual.result=result;
 for(const key of Object.keys(output))if(key!=='result'&&key!=='events')actual[key]=state[key];actual.events=JSON.parse(JSON.stringify(events));
 assert.deepEqual(actual,output,`${method}: ${JSON.stringify(input)}`);
}
console.log(`ok — ${proof.constructors.length} original Spock constructors and ${cases.length-proof.constructors.length} greeting/salute/Nomad states with declared nested-actor contracts`);
