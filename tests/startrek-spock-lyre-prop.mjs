import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=read('tests/fixtures/spock-lyre-prop-source.json');sim.data=read('all/art/startrek/spock/index.json');
const pick=(state,output)=>Object.fromEntries(Object.entries(output).filter(([key])=>!['result','events'].includes(key)).map(([key,value])=>[key,value&&typeof value==='object'&&!Array.isArray(value)?pick(state[key],value):state[key]]));let count=0;
const check=(state,output)=>{
 const events=[],random={seed:state.seed};let result;
 if(state.operation==='start')sim.spockLyrePropStart(state,state.start,state.target,state.passes,state.stackWords[0]<state.stackWords[1]?1:-1,random);
 else if(state.operation==='step')result=sim.spockLyrePropStep(state,state.now,random,events);
 else sim.spockLyrePropHide(state,events);
 state.seed=random.seed;const actual={...pick(state,output),events};if('result'in output)actual.result=result;
 assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify({seed:state.seed,now:state.now,remaining:state.remaining,index:state.index}));count++;
};
for(const {input,output}of proof.rows){const state=structuredClone(input);state.path=sim.spockPathCreate(state.path.start,state.path.end,state.path.waves);check(state,output);}
for(const profile of proof.trajectories){const state=structuredClone(profile.initial);state.path=sim.spockPathCreate(state.path.start,state.path.end,state.path.waves);for(const output of profile.callbacks){check(state,output);state.now+=20;}assert.equal(state.remaining,0);}
assert.throws(()=>sim.spockLyrePropStart({},[0,0],[1,1],2,undefined,{seed:0}),/explicit legacy start direction/);
console.log(`ok — ${count} original flying-lyre states, 18 completed trajectories, declared undefined-stack input, timer/pass/path/RNG and hiding`);
