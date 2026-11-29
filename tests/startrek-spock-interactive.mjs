import assert from'node:assert/strict';import{readFileSync}from'node:fs';import{gunzipSync}from'node:zlib';import vm from'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});const sim=new window.AfterDarkStarTrek({});sim.data=JSON.parse(readFileSync(new URL('all/art/startrek/spock/index.json',root)));const proof=JSON.parse(gunzipSync(readFileSync(new URL('tests/fixtures/spock-interactive-source.json.gz',root))));
for(const{input,output}of proof.rows){const state=structuredClone(input),events=[],result=sim.spockDirectorChoose(state,input.now,events),actual={result,events};for(const key of Object.keys(output))if(!['result','events'].includes(key))actual[key]=state[key];assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify(input));}
// A departure can complete its actor while the dissolve still excludes choice.
{
 const services={cleanup:()=>{throw Error('Premature cleanup during source departure');}},scene=sim.spockSceneCreate(640,480,1992,services),actor={action:5};Object.assign(scene,{current:13,drawingBlocked:1,drawingDeadline:100000,deadline:0,actor});
 const seed=scene.seed,events=sim.spockSceneTick(scene,1000,services);assert.equal(scene.actor,actor);assert.equal(scene.current,13);assert.equal(scene.seed,seed);assert.ok(!events.includes('cleanup'));
}
// The existing global interactive-key service can enable mouse-gaze behavior.
{
 const services={interactive:true,cursor:()=>[400,200]},scene=sim.spockSceneCreate(640,480,42,services);scene.present=1;sim.spockSpritePose(scene.figure,0,0);const history=Array.from(scene.history),seed=scene.seed;
 const events=sim.spockSceneTick(scene,0,services);assert.ok(events.some(e=>Array.isArray(e)&&e[0]==='look'&&e[1]===400&&e[2]===200));assert.equal(scene.deadline,150);assert.equal(scene.current,13);assert.equal(scene.seed,seed);assert.deepEqual(Array.from(scene.history),history);assert.equal(scene.actor,null);
 const early=sim.spockSceneTick(scene,149,services);assert.ok(!early.some(e=>Array.isArray(e)&&e[0]==='look'));const due=sim.spockSceneTick(scene,150,services);assert.ok(due.some(e=>Array.isArray(e)&&e[0]==='look'));
}
console.log(`ok — ${proof.rows.length} original selector/CapsLock states, departure drawingBlocked regression, source150ms cursor gaze and unchanged interactive history/RNG`);
