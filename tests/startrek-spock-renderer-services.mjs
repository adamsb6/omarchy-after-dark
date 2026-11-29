import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),plain=v=>JSON.parse(JSON.stringify(v));
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});sim.data=read('all/art/startrek/spock/index.json');sim.mode='spock';sim.setting=(_,fallback)=>fallback;
function arena(){
 const calls=[],surfaces=new Map(),surface=name=>{if(!surfaces.has(name))surfaces.set(name,{mode:0});return surfaces.get(name);};
 return {calls,surface,primitive:command=>calls.push(['primitive',plain(command)]),
  copy:command=>calls.push(['copy',plain(command)]),origin:(name,point)=>calls.push(['origin',name,plain(point)]),
  mode:(name,value)=>{surface(name).mode=value;calls.push(['mode',name,value]);},
  draw:command=>calls.push(['draw',plain(command)]),move:command=>calls.push(['move',plain(command)]),validate:()=>calls.push(['validate'])};
}
let transports=0;
for(const {input,output}of read('tests/fixtures/spock-transport-source.json').rows){
 const renderer=arena(),services=sim.spockRendererServices(renderer),scene={...structuredClone(input),soundAvailable:true,
  figure:sim.spockSpriteCreate(320,120,0)};scene.figure.banks=scene.banks;
 const cues=[];sim.cue=id=>cues.push(id);
 sim.spockTransport(scene,input.operation,input.now,sim.spockSceneEvents(scene,input.now,services));
 const actual=renderer.calls.map(call=>call[0]==='primitive'?[call[1].kind,call[1].to,...call[1].args]:call);
 const expected=[];
 for(const event of output.events){
  const [kind,...args]=Array.isArray(event)?event:[event];
  if(['begin','end','suppress'].includes(kind))expected.push(kind==='suppress'?[kind,'screen',...args]:[kind,...args]);
  else if(kind==='mode'||kind==='origin')expected.push(event);
  else if(kind==='move')expected.push(['move',{id:args[0],rect:args[1]}]);
  else if(kind==='draw')expected.push(['draw',{id:args[0],to:args[1]}]);
  else if(kind==='copy')expected.push(['copy',{to:args[0],from:args[1],source:args[2],target:args[3],mode:0}]);
  else if(kind==='validate')expected.push(['validate']);
 }
 assert.deepEqual(plain(actual),expected,JSON.stringify(input));assert.deepEqual(cues,output.events.filter(e=>e[0]==='play').map(e=>e[1]));
 if(['in','out'].includes(input.operation)){assert.ok(services.runtime.transport);assert.equal(services.runtime.transport.state.chunk,50);}
 transports++;
}
// Independently source-executed XDissolve pixel operations qualify both the
// normal GetPixel/SetPixel and alternate BitBlt paths of the unmasked copy.
let dissolveStates=0;
for(const c of read('tests/fixtures/xdissolve-source.json').cases.filter(c=>!c.mask&&!c.fill)){
 const renderer=arena(),[w,h]=c.size,[x,y]=c.origin,job=sim.spockRendererDissolveCreate(['dissolve','screen','scratch',null,[x,y,x+w,y+h],[0,0,w,h],0,0,c.chunk,0]);
 for(const row of c.rows){renderer.calls.length=0;assert.equal(sim.spockRendererDissolve(renderer,job),row.result);
  const expected=row.events.map(e=>e.kind==='set'?{target:[e.x,e.y,e.x+1,e.y+1],source:[(e.colour&255)-1,((e.colour>>>8)&255)-2,(e.colour&255),((e.colour>>>8)&255)-1]}:{target:[e.x,e.y,e.x+1,e.y+1],source:[e.sx,e.sy,e.sx+1,e.sy+1]});
  assert.deepEqual(renderer.calls.map(([,c])=>{assert.equal(c.mode,0);assert.equal(c.to,'screen');assert.equal(c.from,'scratch');return{target:c.target,source:c.source};}),expected);
  dissolveStates++;
 }
}
{
 const renderer=arena(),services=sim.spockRendererServices(renderer),scene=sim.spockSceneCreate(640,480,42,services),row=read('tests/fixtures/spock-effects-source.json').rows.find(r=>r.input.operation==='poof-create');
 // Construction emits before actor.poof is assigned: no actor lookup allowed.
 services.emit(['construct-poof'],scene);for(const event of row.output.events)services.emit(event,scene);
 const primitive=renderer.calls.filter(c=>c[0]==='primitive').map(([,c])=>c),fills=primitive.filter(c=>c.kind==='fill');
 assert.deepEqual(primitive.filter(c=>c.kind==='canvas-init').map(c=>c.to),['poof:template','poof:scratch']);
 assert.deepEqual(fills.map(c=>c.to),['poof:template','white']);assert.equal(services.runtime.poof.state.chunk,100);
 const copied=renderer.calls.filter(c=>c[0]==='copy');assert.equal(copied.length,202,'Two original constructor steps of101 accepted pixels each');assert.ok(copied.every(([,c])=>c.to==='poof:template'&&c.from==='white'));
 renderer.calls.length=0;services.emit(['poof-step'],scene);services.emit(['begin'],scene);services.emit(['fill',[0,0,40,40],[65535,65535,65535]],scene);services.emit(['end'],scene);services.emit(['dissolve-step'],scene);
 assert.equal(renderer.calls.find(c=>c[0]==='primitive'&&c[1].kind==='fill')[1].to,'white');assert.equal(renderer.calls.filter(c=>c[0]==='copy').length,101);
 const word=services.runtime.poof.state.word;services.emit(['suppress',0],scene);services.emit(['dissolve-step'],scene);assert.equal(services.runtime.poof.state.word,word,'Master marker must not advance Poof');
 renderer.calls.length=0;
 services.withContext('poof','mix',()=>{
  services.emit(['bitblt',0x00cc0020,3,0,0,20,20,1,100,100],scene);
  services.emit(['bitblt',0x00b8074a,3,0,0,20,20,2,0,0],scene);
  services.emit(['bitblt',0x00cc0020,1,100,100,20,20,3,0,0],scene);
 });
 assert.deepEqual(renderer.calls.map(c=>c[0]==='copy'?[c[1].to,c[1].from]:[c[1].to,c[1].args[1]]),[['poof:scratch','mix'],['poof:scratch','poof:template'],['mix','poof:scratch']]);
 assert.throws(()=>services.withContext('nomad','mix',()=>{throw Error('test');}),/test/);assert.equal(services.runtime.effect,null);assert.equal(services.runtime.to,'screen');
}
{
 const renderer=arena(),services=sim.spockRendererServices(renderer),scene=sim.spockSceneCreate(640,480,42,services),events=[];
 sim.cue=id=>events.push(['cue',id]);window.AfterDarkAudio={stopChannel:channel=>events.push(['stop',channel])};
 services.emit(['play',0],scene);services.emit(['play',1900],scene);services.emit(['stop'],scene);
 sim.setting=()=> 'no';services.emit(['play',1902],scene);services.emit(['stop'],scene);
 assert.deepEqual(events,[['cue',1900],['stop','star-trek:spock'],['stop','star-trek:spock']]);sim.setting=(_,fallback)=>fallback;
 services.emit(['mode',1,6],scene);services.emit(['origin',3,[-10,-20]],scene);services.emit(['composite',1,0,[0,0,130,130],[20,20,150,150]],scene);
 assert.deepEqual(renderer.calls.slice(-3).map(c=>c[0]==='primitive'?[c[1].kind,c[1].to,...c[1].args]:c),[['mode','phaser:1',6],['origin','phaser:3',[-10,-20]],['composite','screen','phaser:1',[0,0,130,130],[20,20,150,150]]]);
}
// Exercise the real event adapter throughout the coupled source graph. The
// no-pixel arena declares successful allocations and dirty draws; it tests
// routing/cancellation, not native raster equality or historical frame speed.
let graphTicks=0;const actions=new Set(),moved=new Set();
for(const seed of[0,42,1992]){
 const surfaces=new Map(),renderer={surface:name=>{if(!surfaces.has(name))surfaces.set(name,{mode:0});return surfaces.get(name);},
  primitive:command=>{assert.ok(command.to);},copy:command=>{assert.equal(command.source.length,4);assert.equal(command.target.length,4);},
  origin(){},mode(name,value){this.surface(name).mode=value;},draw(){},move:command=>{assert.ok(command.rect.every(Number.isFinite));moved.add(command.id);},
  quantize:()=>[0,0,0],cleanup(){},validate(scene){if(scene.actor?.action===12)services.withContext('nomad','mix',()=>sim.spockSceneNomadDraw(scene,scene.clock));}};
 const services=sim.spockRendererServices(renderer),scene=sim.spockSceneCreate(640,480,seed,services);
 for(let now=0;now<=1200000;now+=20){sim.spockSceneTick(scene,now,services);if(scene.current!==13)actions.add(scene.current);graphTicks++;}
}
assert.deepEqual([...actions].sort((a,b)=>a-b),[0,1,2,3,4,5,6,7,8,11,12]);
assert.deepEqual([...moved].sort(),['figure','flower','horta','lyre','nomad','poof']);
console.log(`ok —${transports} source transport command streams,${dissolveStates} original dissolve callbacks, inline Poof construction/draw contexts, phaser canvases and ordered/muted audio; ${graphTicks} all11-action service callbacks; inactive renderer services`);
