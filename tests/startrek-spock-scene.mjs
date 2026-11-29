import assert from'node:assert/strict';import{readFileSync}from'node:fs';import{gunzipSync}from'node:zlib';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(p.endsWith('.gz')?gunzipSync(readFileSync(new URL(p,root))):readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});sim.data=read('all/art/startrek/spock/index.json');let ctorCount=0;
const pick=(value,ref)=>Array.isArray(ref)?value.slice(0,ref.length).map((v,i)=>pick(v,ref[i])):ref&&typeof ref==='object'?Object.fromEntries(Object.entries(ref).map(([k,v])=>[k,pick(value[k],v)])):value;
function ctor(input,output,action,skip=[]){
 const viewport=input.viewport4??(input.viewport?.length===4?input.viewport:[input.left??0,0,input.width??640,input.height??480]),services={soundAvailable:input.soundAvailable!==false,asyncCapable:!!input.asyncCapable,depth:input.depth??8,lyreDirection:input.legacyDirection,bankAlignment:false},scene=sim.spockSceneCreate(viewport[2],viewport[3],input.seed,services);
 Object.assign(scene,{viewport,x:input.x,y:input.y,direction:input.direction??input.facing??-1,present:input.present,deadline:input.deadline??0,current:action,nomadSound:input.nomadSound??0});
 for(const name of['marginX','marginY'])if(name in input)scene[name]=input[name];
 if(input.images)scene.figure.images.splice(0,input.images.length,...input.images);if(input.banks)scene.figure.banks.splice(0,input.banks.length,...input.banks);
 const events=sim.spockSceneEvents(scene,input.now,services),actor=sim.spockSceneActorCreate(scene,action,input.now,services,events),actual={events};
 for(const[k,v]of Object.entries(output))if(!['events',...skip].includes(k))actual[k]=pick(actor[k],v);
 const expected=Object.fromEntries(Object.entries(output).filter(([k])=>!skip.includes(k)));
 assert.deepEqual(JSON.parse(JSON.stringify(actual)),expected,JSON.stringify({action,input}));ctorCount++;
}
for(const row of read('tests/fixtures/spock-remaining-ctors-source.json').rows)ctor(row.input,row.output,row.input.current);
for(const row of read('tests/fixtures/spock-lyre-ctor-source.json').rows)ctor(row.input,row.output,4);
for(const row of read('tests/fixtures/spock-walk-ctor-source.json').rows)ctor(row.input,row.output,row.input.current,['tableSha256']);
for(const row of read('tests/fixtures/spock-ctors-source.json').rows)if(row.input.kind==='meld')ctor(row.input,row.output,3);
for(const row of read('tests/fixtures/spock-greeting-source.json').constructors)if([0,1].includes(row.input.action)&&row.input.realMirror)ctor(row.input,row.output,row.input.action,['banks','images']);
for(const row of read('tests/fixtures/spock-phaser-source.json.gz').constructors)ctor(row.input,row.output,7);
// Constructor-to-update coverage catches a previously disconnected chirp handle.
{
 const services={soundAvailable:true},scene=sim.spockSceneCreate(640,480,1992,services);scene.present=1;sim.spockSceneActorCreate(scene,5,0,services);scene.actor.phase=0;scene.actor.frame=3;
 const events=sim.spockSceneEvents(scene,1500,services);sim.spockSceneActorStep(scene,1500,services,events);assert.ok(events.some(e=>Array.isArray(e)&&e[0]==='play'&&e[1]===1908));
}
// Spock figure edits apply immediately, once, before dependent arm coordinates.
{
 const row=read('tests/fixtures/spock-sprite-source.json').rows.find(r=>r.ops.some(o=>o.kind==='table'&&o.table==='lyre'&&o.column===1&&o.slot===4));assert.ok(row,'Original lyre table geometry fixture required');
 const at=row.ops.findIndex(o=>o.kind==='table'&&o.table==='lyre'&&o.column===1&&o.slot===4),source=row.outputs[at],services={},scene=sim.spockSceneCreate(640,480,1,services);scene.figure=structuredClone(row.input);Object.assign(scene,{x:row.input.x,y:row.input.y,direction:row.input.direction,current:4});scene.actor=sim.spockSceneActorState(scene,4);
 const events=sim.spockSceneEvents(scene,0,services);for(const op of row.ops.slice(0,at+1)){
  if(op.kind==='pose')events.push(['pose',op.selector,op.mirror]);else if(op.kind==='table')events.push(['table',op.table,op.column,op.slot,op.resolve]);else throw Error('Unexpected fixture operation');
 }
 events.push(['offset-arm',-scene.direction,3]);assert.deepEqual(JSON.parse(JSON.stringify(scene.actor.armRect)),source.rects[4].map((v,i)=>v+(i%2===0?-scene.direction:3)));
}
let ticks=0;const actions=new Set();
for(const seed of[0,42,1992]){
 const services={quantize:()=>[0,0,0],dissolve:()=>2,validate:(scene,events)=>sim.spockSceneNomadDraw(scene,scene.clock,events)},scene=sim.spockSceneCreate(640,480,seed,services);
 assert.equal(scene.current,13);assert.deepEqual(Array.from(scene.history),Array(20).fill(-2));
 for(let now=0;now<=1200000;now+=25){sim.spockSceneTick(scene,now,services);if(scene.current!==13)actions.add(scene.current);ticks++;assert.ok(Number.isFinite(scene.seed)&&Number.isFinite(scene.deadline));}
}
assert.deepEqual([...actions].sort((a,b)=>a-b),[0,1,2,3,4,5,6,7,8,11,12]);
console.log(`ok — ${ctorCount} original constructors through unified Spock binder, immediate figure ordering, chirp binding, and ${ticks} integration callbacks across all11actions; declared palette/dissolve/draw schedule, no whole-native-scene claim`);
