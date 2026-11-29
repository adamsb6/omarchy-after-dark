import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),read=p=>JSON.parse(readFileSync(new URL(p,root))),proof=read('tests/fixtures/spock-effects-source.json');sim.data=read('all/art/startrek/spock/index.json');
for(const {input,output}of proof.rows){
 const state=structuredClone(input),events=[],op=state.operation;let result;
 if(op==='flower-create')sim.spockFlowerCreate(state,events);
 else if(op==='flower-release')sim.spockFlowerRelease(state);
 else{
  if(op!=='poof-create'){sim.spockPoofCreate(state,[]);Object.assign(state,structuredClone(input));}
  if(op==='poof-create')sim.spockPoofCreate(state,events);
  else if(op==='poof-step')result=sim.spockPoofStep(state,events);
  else if(op==='poof-next-symbols')sim.spockPoofNextSymbols(state,events);
  else if(op==='poof-hide')sim.spockPoofHide(state,events);
  else if(op==='poof-draw')sim.spockPoofDrawCommands(state,events);
  else sim.spockPoofSymbol(state,state.type,state.offset,events);
 }
 const actual={};for(const key of Object.keys(output))actual[key]=key==='result'?result:key==='events'?events:state[key];
 assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify(input));
}
console.log(`ok — ${proof.rows.length} original Spock Flower/Poof constructors, counters, symbol primitives, GDI requests and cloud initialization RNG`);
