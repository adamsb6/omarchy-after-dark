import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=read('tests/fixtures/spock-nomad-ctor-source.json');sim.data=read('all/art/startrek/spock/index.json');
for(const {input,output}of proof.rows){
 // This older fixture explicitly supplies unrounded GetBounds services.
 const services={asyncCapable:!!input.asyncCapable,soundAvailable:input.soundAvailable,depth:input.depth,bankAlignment:false},scene=sim.spockSceneCreate(640,480,input.seed,services);Object.assign(scene,{x:input.x,y:input.y,direction:input.facing,present:input.present});
 const events=sim.spockSceneEvents(scene,input.now,services),state=sim.spockSceneActorCreate(scene,12,input.now,services,events),actual={events};
 const pick=(value,reference)=>reference&&typeof reference==='object'&&!Array.isArray(reference)?Object.fromEntries(Object.entries(reference).map(([key,child])=>[key,pick(value[key],child)])):value;
 for(const key of Object.keys(output))if(!['events','tables'].includes(key))actual[key]=pick(state[key],output[key]);assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify(input));
}
console.log(`ok — ${proof.rows.length} original Spock Nomad+Scan constructors, source intrinsic bounds/insets, shared RNG, zeroed jitter/lamp fields and path initialization`);
