import assert from'node:assert/strict';import{readFileSync}from'node:fs';import{gunzipSync}from'node:zlib';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});sim.data=read('all/art/startrek/spock/index.json');const proof=JSON.parse(gunzipSync(readFileSync(new URL('tests/fixtures/spock-phaser-source.json.gz',root))));let callbacks=0;
const compare=(state,events,output,context)=>{const actual={events};for(const key of Object.keys(output))if(key!=='events')actual[key]=state[key];assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify(context));};
for(const {input,output}of proof.constructors){const state=structuredClone(input),events=[];sim.spockPhaserCreate(state,input.now,events);compare(state,events,output,input);}
for(const profile of proof.profiles){
 const state=structuredClone(profile.input);let events=[];sim.spockPhaserCreate(state,state.now,events);compare(state,events,profile.constructor,profile.input);
 for(const step of profile.steps){events=[];sim.spockPhaserStep(state,step.now,events);compare(state,events,step.output,{input:profile.input,now:step.now});callbacks++;}
 assert.equal(state.current,13);
}
console.log(`ok — ${proof.constructors.length+proof.profiles.length} original Spock phaser constructors and ${callbacks} callbacks across ${proof.profiles.length} complete paths, exact aiming/bursts/cloud RNG and ordered graphics under declared palette/raster contracts`);
