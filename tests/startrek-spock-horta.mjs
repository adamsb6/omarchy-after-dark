import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=read('tests/fixtures/spock-horta-source.json');sim.data=read('all/art/startrek/spock/index.json');
for(const frame of sim.data.spockSource.horta.frames){const image=sim.data.bitmaps[frame.id];assert.equal(frame.w,image.w);assert.equal(frame.h,image.h);}
for(let i=0;i<3;i++){const raw=sim.data.spockSource.horta.frames[i],expanded=sim.data.spockSource.horta.bankFrames[i];assert.equal(expanded.w,raw.w-2*sim.data.spockSource.horta.bankInsets[0]);assert.equal(expanded.h,raw.h-2*sim.data.spockSource.horta.bankInsets[1]);}
const cases=[...proof.rows,...proof.trajectories.flat()];
for(const {input,output}of cases){
 const state=structuredClone(input),events=[];sim.spockHortaStep(state,input.now,events);const actual={events};
 for(const key of Object.keys(output))if(key!=='events')actual[key]=state[key];
 assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify(input));
}
console.log(`ok — ${cases.length} original Spock Horta movement/animation states, alternating movement timers, word coordinates and sprite rectangles`);
