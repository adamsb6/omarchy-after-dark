import vm from'node:vm';import{readFileSync}from'node:fs';import{createHash}from'node:crypto';import assert from'node:assert/strict';
const root=new URL('../',import.meta.url),read=name=>JSON.parse(readFileSync(new URL(name,root)));
const g=new Proxy({measureText:()=>({width:1})},{get:(object,key)=>object[key]??(()=>{})});
const document={createElement:()=>({getContext:()=>g})};
const window={addEventListener(){},AfterDark:{define(){},desktop:()=>({}),setting:(el,name)=>el.settings[name]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console,document});
const data=read('all/art/startrek/ship-panels/index.json'),reference=read('tests/fixtures/panels-director.json');
const hash=value=>createHash('sha256').update(JSON.stringify(value)).digest('hex');
const make=()=>{const sim=new window.AfterDarkStarTrek({settings:{module:'ship-panels'}});sim.loaded(data,{});sim.w=640;sim.h=480;sim.cue=()=>{};return sim;};
let total=0;
for(const profile of reference.profiles){
 assert.equal(profile.sourceHashes['PANELS.AD'],data.panelsDirectorSource.sourceSha256);
 const sim=make(),state=sim.panelsCreate(profile.seed,profile.viewport),events=[];
 const callbacks={destroy:index=>events.push({kind:'destroy',index}),blank:()=>events.push({kind:'blank'}),
  construct:index=>events.push({kind:'construct',index}),
  initialize:(index,seed,now,point)=>{events.push({kind:'initialize',index,point,seed});return{seed};},
  tick:index=>events.push({kind:'tick',index})};
 const normalized=()=>({seed:state.seed,order:state.order,cursor:state.cursor,display:state.display,redraw:state.redraw,deadline:state.deadline,current:state.current});
 assert.equal(hash(normalized()),hash(profile.initial));let choice=0,redraw=5;
 for(const row of profile.rows){
  events.length=0;choice=row.input.choice??choice;redraw=row.input.redraw??redraw;
  sim.panelsTick(state,row.input.at,choice,redraw,row.input.caps??false,callbacks);
  const name=`Original10 seed${profile.seed} bounds${profile.viewport}@${row.input.at}`;
  assert.equal(hash(normalized()),hash(row.state),name+' state');assert.equal(hash(events),hash(row.events),name+' lifecycle');total++;
 }
}
// Integration complements the isolated no-RNG instrument contracts above.
//Use actual eight Init/Time controllers and assert each shared-stream handoff,
//including Food's real background callbacks and source timer redraw ordering.
const sim=make(),director=sim.panelsCreate(1992),calls=[];
const init=sim.panelsInitializeInstrument.bind(sim),tick=sim.panelsTickInstrument.bind(sim);
sim.panelsInitializeInstrument=(index,seed,now)=>{calls.push(['init',index,seed]);return init(index,seed,now);};
sim.panelsTickInstrument=(index,actor,now)=>{calls.push(['tick',index,actor.seed]);tick(index,actor,now);};
for(let index=0;index<8;index++){
 const oldSeed=director.seed;let expected=oldSeed;
 const random=()=>{expected=(Math.imul(expected,0x15a4e35)+1)>>>0;return(expected>>>16)&32767;};
 //Every positive axis consumes one original placement draw before Init.
 const [w,h]=data.panelsDirectorSource.sizes[index];if(640>w)random();if(480>h)random();
 calls.length=0;sim.panelsTick(director,index*100,index+1,5);
 assert.deepEqual(calls[0],['init',index,expected]);assert.equal(calls[1][0],'tick');assert.equal(calls[1][1],index);
 assert.equal(director.seed,director.actor.seed);assert.ok(Number.isInteger(director.seed));
}
calls.length=0;sim.panelsTick(director,director.deadline,8,5);assert.deepEqual(calls.map(c=>c[0]),['init']);
assert.equal(director.actor.drawPhase,0,'Indexed Spock Init already draws initial palette phase before its next Time callback');
const legacy={'10 sec.':0,'15 sec.':5,'1 min.':50,'2 min.':60,'4 min.':70,'10 min.':100};
for(const [value,raw]of Object.entries(legacy))assert.equal(sim.panelsRedrawValue(value),raw);
assert.equal(sim.panelsRedrawValue(0),0);assert.equal(sim.panelsRedrawValue(100),100);
console.log(`ok — ${total} original director frames,20 profiles,all101 slider values,all8 sizes/signed bounds,Caps transitions and real8-instrument shared RNG handoff`);
