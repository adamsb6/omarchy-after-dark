import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=read('tests/fixtures/spock-meld-source.json');sim.data=read('all/art/startrek/spock/index.json');
const cases=[...proof.rows,...proof.trajectories.flat()],pick=(state,output)=>Object.fromEntries(Object.entries(output).filter(([key])=>!['result','events'].includes(key)).map(([key,value])=>[key,value&&typeof value==='object'&&!Array.isArray(value)?pick(state[key],value):state[key]]));
for(const {input,output}of cases){
 const state=structuredClone(input),events=[],result=sim.spockMeldStep(state,input.now,events),actual={...pick(state,output),result:output.result===null?null:result,events};
 assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify(input));
}
console.log(`ok — ${cases.length} original Spock mind-meld callbacks, original Horta/nested-scan graph, independent deadlines, RNG, mode changes, pose columns and departures`);
