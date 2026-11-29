// Independent original7:0ac0/1015 fixtures, produced by the bounded research oracle.
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),data=JSON.parse(readFileSync(new URL('all/art/startrek/horta/index.json',root)));
const fixtures=JSON.parse(readFileSync(new URL('tests/fixtures/horta-original-openings.json',root)));
const calls=[],ctx=new Proxy({},{get:(_target,key)=>(...args)=>calls.push([key,...args])});
const document={createElement:()=>({width:0,height:0,getContext:()=>ctx})};
const window={addEventListener(){},AfterDark:{define(){},desktop:()=>({}),setting:(el,key)=>el.settings[key]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console});
const settings={...data.defaults,module:'horta',fertility:'Never','red-shirts':'0',horta:'3'};
const sim=new window.AfterDarkStarTrek({settings});
sim.loaded(data,Object.fromEntries(Object.entries(data.bitmaps).map(([id,b])=>[id,{width:b.w,height:b.h}])));sim.resize(640,480);
const hash=value=>createHash('sha256').update(JSON.stringify(value)).digest('hex');
for(const sample of fixtures.samples){
 sim.resize(sample.width,sample.height);sim.firstHortaSeed=sample.seed;
 const result=sim.firstHortaOpening(sample.index);
 assert.equal(result.commands.length,sample.commands);
 assert.equal(hash(result.commands),sample.commandsSha256,'Original cave tiles and embedded egg masks');
 assert.equal(result.path.length,sample.pathLength);
 assert.equal(hash(result.path),sample.pathSha256,'Original per-pixel walking path');
 assert.equal(result.randomState,sample.randomState,'Preserve original PRNG draw consumption');
}
const candidate=seed=>{sim.firstHortaSeed=seed;return sim.firstHortaCandidate();};
sim.resize(640,480);
for(const sample of JSON.parse(readFileSync(new URL('tests/fixtures/horta-original-candidates.json',root)))){
 const path=candidate(sample.seed);
 assert.equal(hash(path),sample.pathSha256,'Original variable integer centerline');
 assert.equal(sim.firstHortaSeed,sample.randomState);
}
const line=({x,y,length})=>Array.from({length},(_,i)=>[x+i,y]);
for(const sample of JSON.parse(readFileSync(new URL('tests/fixtures/horta-original-collisions.json',root)))){
 const path=sample.seed?candidate(sample.seed):line(sample.horizontal);
 const other=sample.seed?candidate(sample.otherSeed):line(sample.otherHorizontal);
 assert.equal(sim.firstHortaCollision(path,[other],sample.openingRects||[]),sample.invalid,'Original collision boundary predicates');
}
for(const sample of JSON.parse(readFileSync(new URL('tests/fixtures/horta-original-strips.json',root)))){
 assert.deepEqual(JSON.parse(JSON.stringify(sim.firstHortaStripCommands(candidate(sample.seed),sample.cursor,sample.reverse))),sample.commands,'Original progressive bitmap-strip copies');
}
for(const sample of JSON.parse(readFileSync(new URL('tests/fixtures/horta-original-transitions.json',root)))){
 assert.deepEqual(JSON.parse(JSON.stringify(sim.firstHortaTransition(candidate(sample.seed),sample.phase,sample.reverse,sample.digging))),sample.steps,'Original six-phase emergence/disappearance rectangles');
}
sim.resize(640,480);
const draws=[];sim.draw=(_g,id,x,y,options)=>draws.push({id,x,y,options});sim.cue=()=>{};
sim.horta(ctx,.1);
assert.equal(sim.hortaPaths.filter(path=>path.opening).length,2);assert.equal(sim.people.length,3);
assert.equal(sim.hortaSlots.length,11,'Original floor(area/32000)+opening slots');
for(const id of [1676,1670,1673,1674])assert.ok(draws.some(draw=>draw.id===id),'Original cave bank '+id);
assert.ok(!calls.some(call=>call[0]==='stroke'),'No invented green vector tubes');
const old=sim.hortaPaths;sim.resize(640,480);sim.horta(ctx,.1);assert.notEqual(sim.hortaPaths,old);
const sounds=[];sim.cue=id=>sounds.push(id);sim.hortaSound={pending:true,after:0};sim.t=0;sim.firstHortaSound();
assert.deepEqual(sounds,[1700],'Original startup requests1700 independently of fertility');
sim.hortaSound.pending=true;sim.t=3;sim.firstHortaSound();assert.equal(sounds.length,1,'Coalesce hole changes through clip length+3s');
sim.t=4;sim.firstHortaSound();assert.equal(sounds.length,2);
const path=Array.from({length:100},(_,i)=>[100+i,200]);
sim.hortaPaths=[{path,points:path.map(([x,y])=>({x,y})),active:1,built:false,visits:0}];
sim.hortaSound={pending:false,after:100};
const actor={path:0,direction:1,interval:.1,nextTick:0,cursor:0,frame:0,digging:false,phase:'entry',transitionIndex:0,transitions:[0,1].map(phase=>sim.firstHortaTransition(path,phase,false,false))};
for(let i=0;i<5;i++){sim.firstHortaAdvance(actor,ctx);assert.equal(actor.phase,'entry');}
assert.ok(sim.hortaSound.pending,'First-use emergence cap requests the original pending sound');
sim.firstHortaAdvance(actor,ctx);assert.equal(actor.phase,'walking');assert.equal(actor.cursor,8);assert.equal(actor.nextCursor,12);
while(actor.phase==='walking')sim.firstHortaAdvance(actor,ctx);
for(let i=0;i<6;i++)sim.firstHortaAdvance(actor,ctx);
assert.ok(actor.waiting);assert.equal(sim.hortaPaths[0].active,0);assert.equal(sim.hortaPaths[0].visits,1);assert.ok(sim.hortaPaths[0].built);
settings['clear-screen-first']='no';sim.resize(640,480);draws.length=0;sim.horta(ctx,.1);
assert.ok(!draws.some(draw=>draw.id===1676),'Desktop mode must not paint opaque black mineral rectangles');
assert.equal(sim.hortaPaths.filter(path=>path.opening).length,0);
for(const [value,period] of [['Never',0],['Seldom',148],['Explosive',1],['0',0],['1',298],['51',148],['100',1]]){
 settings.fertility=value;assert.equal(sim.firstHortaFertilityPeriod(),period,'Original full raw range and safe legacy labels');
}
const eggs=JSON.parse(readFileSync(new URL('tests/fixtures/horta-original-fertility.json',root)));
for(const {input,expected} of eggs.cases){
 sim.firstHortaSeed=input.seed;
 const actual=sim.firstHortaEggStep(eggs.path,input.cursor,input.visits,input.opening,input.reverse,input.planned,input.period,()=>input.success);
 assert.deepEqual(JSON.parse(JSON.stringify({...actual,randomState:sim.firstHortaSeed})),expected,'Original fertility decisions, egg positions, slot fallback and RNG order');
}
const babies=JSON.parse(readFileSync(new URL('tests/fixtures/horta-original-babies.json',root)));
sim.hortaPaths=[{path:babies.path}];
for(const sample of babies.cases){
 sim.firstHortaSeed=sample.seed;
 const baby=sim.firstHortaNewBaby(0,sample.cursor,sample.reverse,0),states=[];
 assert.equal(Math.round(baby.delay*1000),sample.initialDelay);assert.equal(sim.firstHortaSeed,sample.randomState);
 for(let i=0;i<sample.ticks;i++){
  sim.firstHortaAdvanceBaby(baby);
  states.push({phase:baby.phase,frame:baby.frame,cursor:baby.cursor,rect:[...baby.rect]});
 }
 assert.equal(hash(states),sample.statesSha256,'Original complete egg shake/hatch/walking/disappearance state sequence');
 assert.equal(baby.phase,0,'Original finite baby slots become reusable');
}
const spawnCase=eggs.cases.find(sample=>sample.input.success && sample.expected.commands.some(command=>command.hatch));
const birthInput=spawnCase.input;
settings.fertility=String(birthInput.period?Math.round((301-birthInput.period)/3):0);
sim.hortaPaths=[{path:eggs.path,visits:birthInput.visits,opening:birthInput.opening}];sim.hortaBabies=[];
const birthActor={path:0,phase:'walking',nextCursor:birthInput.cursor,direction:birthInput.reverse?-1:1};
const rectDraws=[],originalRect=sim.firstHortaDrawRect;sim.firstHortaDrawRect=(_g,id)=>rectDraws.push(id);
for(let i=0;i<4;i++){birthActor.brood=birthInput.planned;sim.firstHortaSeed=birthInput.seed;sim.firstHortaFertility(birthActor,ctx,0);}
assert.equal(sim.hortaBabies.length,3,'Only three original baby slots may be active');
assert.ok(rectDraws.includes(1600),'A full baby-slot pool leaves an original static egg instead');
sim.hortaBabies[0].phase=0;birthActor.brood=birthInput.planned;sim.firstHortaSeed=birthInput.seed;sim.firstHortaFertility(birthActor,ctx,0);
assert.equal(sim.hortaBabies.length,3);assert.ok(sim.hortaBabies.every(baby=>baby.phase));sim.firstHortaDrawRect=originalRect;
sim.hortaPaths=[{points:[{x:100,y:200}]}];draws.length=0;
sim.firstHortaDrawActor(ctx,{path:0,cursor:0,phase:'walking',direction:1,frame:0,digging:true});
assert.equal(draws.at(-1).y,184,'Original DrawPart raises a digging body four pixels above the normal floor');
const fields=JSON.parse(readFileSync(new URL('desktop/extra-modules.json',root))).modules.find(m=>m.id==='star-trek-horta').fields;
const fertility=fields.find(f=>f.name==='fertility');assert.equal(fertility.default,'51');assert.equal(fertility.type,'range');
assert.equal(fields.find(f=>f.name==='red-shirts').default,'5','Original raw50 yields five redshirts, rather than resource-caption index4');
assert.ok(fields.find(f=>f.name==='red-shirts').values.includes('0'));
assert.ok(Object.keys(fertility.legacyValues).every(value=>!/^\d+$/.test(value)),'Numeric count choices must not become ambiguous range migrations');
console.log('ok — Horta cave geometry,240 transition states,512 fertility cases,2370 baby states, raw controls and desktop privacy');
