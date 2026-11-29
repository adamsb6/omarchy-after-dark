import assert from 'node:assert/strict';
import {readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),fixture=JSON.parse(readFileSync(new URL('tests/fixtures/spock-director-source.json',root))),plain=v=>JSON.parse(JSON.stringify(v));
for(const {input,output}of fixture.rows){
 const state=structuredClone(input),events=[],result=sim.spockDirectorChoose(state,input.now,events);
 const actual=plain({result,previous:state.previous,current:state.current,deadline:state.deadline,seed:state.seed,history:state.history,events});
 assert.deepEqual(actual,output,JSON.stringify(input));
}
console.log(`ok — ${fixture.rows.length} original Spock selection/history/readiness-contract/deadline cases`);
