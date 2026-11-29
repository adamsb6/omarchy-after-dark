import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=read('tests/fixtures/spock-walk-phaser-source.json');sim.data=read('all/art/startrek/spock/index.json');
const pick=(state,output)=>Object.fromEntries(Object.entries(output).filter(([key])=>!['result','events'].includes(key)).map(([key,value])=>[key,value&&typeof value==='object'&&!Array.isArray(value)?pick(state[key],value):state[key]]));let count=0;
const check=(state,output)=>{const events=[],result=sim.spockWalkPhaserGraphStep(state,state.now,events),actual={...pick(state,output),result,events};assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify({seed:state.seed,now:state.now,phase:state.phase,frame:state.frame}));count++;};
for(const {input,output}of proof.rows)check(structuredClone(input),output);
for(const profile of proof.trajectories){const state=structuredClone(profile.initial);for(const output of profile.callbacks){check(state,output);state.now+=25;}assert.equal(state.current,13);}
console.log(`ok — ${count} original Spock phaser-walk callbacks with actual ten-part poses, direct arm/phaser rectangles, one-time quote gate and ${proof.trajectories.length} completed trajectories`);
