import assert from'node:assert/strict';import{readFileSync}from'node:fs';import{createHash}from'node:crypto';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=read('tests/fixtures/spock-walk-ctor-source.json');sim.data=read('all/art/startrek/spock/index.json');
const data=sim.data.actorData,words=[...data.sequences.walk.groups,...data.sequences.walk.images,...data.sequences.walk.centers.flat(),...data.walkIntro.flat()],bytes=Buffer.alloc(words.length*2);words.forEach((w,i)=>bytes.writeInt16LE(w,i*2));const tableSha256=createHash('sha256').update(bytes).digest('hex');
for(const {input,output}of proof.rows){const state=structuredClone(input),events=[];sim.spockWalkCreate(state,input.now,events);const actual={};for(const key of Object.keys(output))actual[key]=key==='tableSha256'?tableSha256:key==='events'?events:state[key];assert.deepEqual(JSON.parse(JSON.stringify(actual)),output,JSON.stringify(input));}
console.log(`ok — ${proof.rows.length} original Spock walk6/11 constructors, copied tables, placement/rounds/quote RNG, literal source quirks and nonzero caller stacks`);
