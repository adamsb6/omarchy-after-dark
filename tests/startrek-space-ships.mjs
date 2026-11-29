import vm from'node:vm';import{readFileSync}from'node:fs';import assert from'node:assert/strict';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),data=read('all/art/startrek/space/index.json'),fixture=read('tests/fixtures/space-ships-source.json');
const document={createElement:()=>({width:0,height:0,getContext:()=>new Proxy({},{get:()=>()=>{}})})};
const window={addEventListener(){},AfterDark:{define(){},setting:(e,k)=>e.settings?.[k]??null,desktop:()=>({})}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console});
const sim=new window.AfterDarkStarTrek({settings:{module:'space'}});sim.loaded(data,{});sim.resize(640,480);sim.cue=()=>{};
const plain=x=>JSON.parse(JSON.stringify(x)),pick=(s,keys)=>Object.fromEntries(keys.map(k=>[k,s[k]]));
assert.deepEqual(data.spaceSource.ships.sourceHashes,fixture.sourceHashes);
for(const row of fixture.constructors){const d=data.spaceSource.ships.definitions[row.factory];
 assert.equal(d.segment,row.segment);assert.equal(d.weight,row.weight);if(!d.pending)assert.equal(d.order,row.order);
}
assert.deepEqual(data.spaceSource.ships.spriteMaximum,fixture.maximum);
for(const row of fixture.spawns){const s=sim.spaceShipCreate(row.factory),random={seed:row.seed};Object.assign(s,row.initial);
 assert.equal(sim.spaceShipSpawn(random,s,0,640,480),true);assert.deepEqual(plain(pick(s,Object.keys(row.expected))),row.expected);assert.equal(random.seed,row.afterSeed);
}
for(const row of fixture.rejected){const s=sim.spaceShipCreate(row.factory),random={seed:row.seed};Object.assign(s,row.initial);let attempts=0;
 assert.equal(sim.spaceShipSpawn(random,s,0,640,480,()=>++attempts>row.reject),!!row.expected.active);
 assert.deepEqual(plain(pick(s,Object.keys(row.expected))),row.expected,`Original retry${row.factory}/${row.reject}`);assert.equal(random.seed,row.afterSeed);
}
let motion=0;
for(const profile of fixture.motions){const s=sim.spaceShipCreate(profile.factory);Object.assign(s,profile.initial);
 for(const row of profile.rows){sim.spaceShipTick(s,row.at,640,480);assert.deepEqual(plain(pick(s,Object.keys(row.state))),row.state,`${profile.factory}/${row.at}`);motion++;}
}
for(const [input,expected]of fixture.sine.rows)assert.equal(sim.spaceFixedSine(input),expected,'Original FSINF'+input);
let nomad=0,draws=0;const colors=[[0,0,0],[65535,0,0],[0,65535,0],[0,0,65535],[45056,45056,0]];
for(const p of fixture.nomad){const s=sim.spaceShipCreate(11),random={seed:p.seed};s.rect=p.initialRect.slice();
 assert.equal(sim.spaceShipSpawn(random,s,0,640,480),true);assert.equal(random.seed,p.spawnSeed);assert.deepEqual(plain(s.rect),p.spawnRect);assert.deepEqual(plain(s.path),p.path);
 for(const row of p.rows){sim.spaceShipTick(s,row.at,640,480);if(s.active){sim.spaceNomadLamps(random,s,row.at);draws++;}
  assert.equal(s.active,row.active);assert.equal(s.step,row.step);assert.deepEqual(plain(s.rect),row.rect);assert.deepEqual(plain(s.lamps.map(i=>colors[i])),row.lamps);assert.equal(s.lampDeadline,row.deadline);assert.equal(random.seed,row.seed);nomad++;
 }
}
for(const p of fixture.chooser){const random={seed:p.seed},actors=p.before.map(s=>({...s})),chosen=sim.spaceChooseShip(random,actors,p.control,1000,0);
 const events=chosen<0?[]:[{kind:'spawn',index:chosen}],next=chosen<0?0:p.control<40?1000+5000+sim.spaceRandom(random)%20000:1000;
 assert.deepEqual(events,p.events);assert.equal(random.seed,p.rng);assert.equal(next,p.next);
}
// Actual Windows frame coordinates independently qualify the fixed-sine path.
for(const r of fixture.nativeNomad){const [x,y]=sim.spaceNomadPoint({start:[694,312],end:[-54,312],steps:375},r.step);assert.deepEqual([x-27,y-104],r.xy);}
// A collision admission failure never fabricates an on-screen placement.
for(const id of[4,5,6,7,9,10,11]){const s=sim.spaceShipCreate(id);let attempts=0;assert.equal(sim.spaceShipSpawn({seed:1992},s,50,640,480,()=>++attempts===5),false);assert.equal(attempts,5);assert.equal(s.active,0);}
const comet=sim.spaceShipCreate(10);Object.assign(comet,{active:1,flip:1,rect:[-96,0,120,53]});assert.equal(sim.spaceCometSound(comet,640),false);comet.rect[2]++;assert.equal(sim.spaceCometSound(comet,640),true);assert.equal(sim.spaceCometSound(comet,640),false);
const sky=sim.spaceGenerateSky(1992,640,480,0),scene=sim.spaceShipsCreate(sky);
for(let t=50;t<=120000;t+=50)sim.spaceShipsTick(scene,t,100);
// Isolate the companion branch from changes to the enabled-factory weights.
const warpScene=sim.spaceShipsCreate({seed:6,customSeed:0,width:640,height:480,order:[3]});sim.spaceShipsTick(warpScene,50,100);
assert.deepEqual(plain(warpScene.background.sprites.map(s=>s.id)),[3,301,302]);
assert.ok(sim.spaceShipModels(warpScene).every(s=>s.active),'Original parent and both companions join the live background');
assert.deepEqual(plain(scene.actors.filter(s=>s.ready&&s.factory!==0).map(s=>s.factory).sort((a,b)=>a-b)),[1,2,3,4,5,6,7,8,9,10,11,12]);
const zoom=scene.actors.find(s=>s.factory===0);assert.ok(zoom.ready||zoom.flipLoading,'Original Klingon may be reloading its mirrored bank');
assert.ok(scene.actors.some(s=>s.active));assert.ok(scene.background.sprites.every(s=>sim.spaceShipModels(scene).find(a=>sim.spaceShipId(a)===s.id)?.active));
console.log(`ok —13 constructors,30 original spawns,21 retry cases,${motion} generic motion,${nomad} Nomad Time/${draws} Draw,4136 FSINF,240 chooser and515 native trajectory cases`);
