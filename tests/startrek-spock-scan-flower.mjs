import assert from'node:assert/strict';import{readFileSync}from'node:fs';import{gunzipSync}from'node:zlib';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(p.endsWith('.gz')?gunzipSync(readFileSync(new URL(p,root))):readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});const sim=new window.AfterDarkStarTrek({});sim.data=read('all/art/startrek/spock/index.json');
const proof=read('tests/fixtures/spock-scan-flower-source.json.gz');let count=0;
function create(input){
 const services={asyncCapable:!!input.asyncCapable,soundAvailable:input.soundAvailable,bankAlignment:false,transport:scene=>{scene.present=1;}},scene=sim.spockSceneCreate(640,480,input.seed,services);Object.assign(scene,{x:input.x,y:input.y,direction:input.facing,present:input.present});const events=sim.spockSceneEvents(scene,input.now,services),actor=sim.spockSceneActorCreate(scene,2,input.now,services,events);return{scene,actor,events,services};
}
function compare(actor,events,result,output,context){
 const pick=(value,ref)=>ref&&typeof ref==='object'&&!Array.isArray(ref)?Object.fromEntries(Object.entries(ref).map(([k,v])=>[k,pick(value[k],v)])):value,actual={events};
 for(const[k,v]of Object.entries(output))if(!['events','result'].includes(k))actual[k]=pick(actor[k],v);if('result'in output)actual.result=result;
 assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify(context));count++;
}
for(const{input,output}of proof.constructors){const{actor,events}=create(input);compare(actor,events,undefined,output,input);}
for(const profile of proof.profiles){
 const{scene,actor,events,services}=create(profile.input);compare(actor,events,undefined,profile.constructor,profile.input);
 for(const step of profile.steps){const events=sim.spockSceneEvents(scene,step.now,services),result=sim.spockSceneActorStep(scene,step.now,services,events);compare(actor,events,result,step.output,{seed:profile.input.seed,async:scene.asyncCapable,now:step.now});}
 assert.equal(scene.current,13);assert.equal(actor.propActive,0,'Growing flower must grow, release, shrink and become inactive before scan exits');
}
console.log(`ok — ${count} original Scan+Flower constructor/update states,6 completed source-selected flower paths, actual readiness/release, shared RNG and PCM quote deadlines`);
