import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=JSON.parse(readFileSync(new URL('tests/fixtures/spock-cloud-source.json',root)));
for(const {input,output}of proof.rows){const state={seed:input.seed},events=[];sim.spockCloudMaskCommands(input.bounds,input.canvasBounds,state,events);assert.deepEqual({seed:state.seed,events:JSON.parse(JSON.stringify(events))},output,JSON.stringify(input));}
console.log(`ok — ${proof.rows.length} original Spock cloud-mask profiles, x87 silhouette, every line and all shared RNG draws`);
