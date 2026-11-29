import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),read=p=>JSON.parse(readFileSync(new URL(p,root))),proof=read('tests/fixtures/spock-nomad-source.json');
sim.data=read('all/art/startrek/spock/index.json');
for(const {input,output}of proof.rows){
 const state=structuredClone(input),events=[],actual={};let result;
 if(input.operation==='start'){sim.spockNomadPathStart(state,state.start,state.end);state.steps=state.path.steps;}
 else if(input.operation==='step'){state.path=sim.spockPathCreate(state.start,state.end,1,5);result=sim.spockNomadMotionStep(state,state.mode,events);}
 else if(input.operation==='spin')sim.spockNomadSpin(state,events);
 else if(input.operation==='draw')sim.spockNomadDrawStep(state,input.now,events);
 else result=sim.spockFlowerStep(state,input.now,events);
 for(const key of Object.keys(output))actual[key]=key==='result'?result:key==='events'?JSON.parse(JSON.stringify(events)):state[key];
 assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify(input));
}
console.log(`ok — ${proof.rows.length} original Spock Nomad path/spin/draw and growing-prop states, drawing RNG, lamp geometry, easing and growth boundaries`);
