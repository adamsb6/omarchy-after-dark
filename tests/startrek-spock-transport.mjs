import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=read('tests/fixtures/spock-transport-source.json');
for(const {input,output}of proof.rows){
 const state=structuredClone(input),events=[];state.figure={banks:state.banks};sim.spockTransport(state,input.operation,input.now,events);
 const actual={events};for(const key of Object.keys(output))if(key!=='events')actual[key]=key==='banks'?state.figure.banks:state[key];
 assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify(input));
}
console.log(`ok — ${proof.rows.length} original Spock transport setup/completion states, backing-store commands, sound gate,500ms wait and actor exclusion`);
