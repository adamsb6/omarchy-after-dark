import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=read('tests/fixtures/spock-ctors-source.json');sim.data=read('all/art/startrek/spock/index.json');
for(const {input,output}of proof.rows){
 const state=structuredClone(input),events=[];if(input.kind==='meld')sim.spockMeldCreate(state,input.now,events);else if(input.kind==='lyre')sim.spockLyreCreate(state,input.now,events);else sim.spockScanCreate(state,input.now,events);const table=sim.data.actorData.sequences.scan,actual={events};if(!input.kind)actual.tables=[table.groups,table.images,table.centers.flat()];
 const pick=(value,reference)=>reference&&typeof reference==='object'&&!Array.isArray(reference)?Object.fromEntries(Object.entries(reference).map(([key,child])=>[key,pick(value[key],child)])):value;
 for(const key of Object.keys(output))if(!['events','tables'].includes(key))actual[key]=pick(state[key],output[key]);assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify(input));
}
console.log(`ok — ${proof.rows.length} original Spock scan/lyre/mind-meld constructors, placement, table copies, RNG, cue selection and declared prop creation`);
