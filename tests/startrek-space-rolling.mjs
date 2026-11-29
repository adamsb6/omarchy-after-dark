import vm from'node:vm';import{readFileSync}from'node:fs';import{gunzipSync}from'node:zlib';import assert from'node:assert/strict';
const root=new URL('../',import.meta.url),data=JSON.parse(readFileSync(new URL('all/art/startrek/space/index.json',root))),fixture=JSON.parse(gunzipSync(readFileSync(new URL('tests/fixtures/space-rolling-source.json.gz',root))));
const window={addEventListener(){},AfterDark:{define(){},setting(){}}};vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window});const sim=new window.AfterDarkStarTrek({});sim.data=data;
assert.deepEqual(data.spaceSource.ships.sourceHashes,fixture.sourceHashes);
const plain=x=>JSON.parse(JSON.stringify(x)),motion=s=>[...s.rect,s.distance,...s.direction,...s.target,!!s.follow,s.slow,...s.v,...s.rem,s.force,s.limit,s.drag];
const state=(r,s)=>[r.seed,r.customSeed,s.ready,s.active,s.heading,s.stage,s.wanted,s.targetDeadline,s.deadline,s.nextTick,s.lastTurn,0,0,s.removedState,motion(s.body),motion(s.target)];
let states=0,admissions=0,removals=0;
for(const p of fixture.profiles){
 const ship=sim.spaceShipCreate(2,...p.viewport),r={seed:p.initial[0],customSeed:p.initial[1]};assert.deepEqual(plain(state(r,ship)),p.initial);
 for(const [now,attempt,...expected]of p.rows){
  const was=ship.active;if(attempt!==null){const accepted=sim.spaceShipSpawn(r,ship,now,...p.viewport,()=>{throw Error('Original Rolling never asks for collision admission');});admissions+=+accepted;}
  sim.spaceShipTick(ship,now,...p.viewport,r);removals+=+(was&&!ship.active);
  assert.deepEqual(plain(state(r,ship)),expected,`${p.seed}/${p.viewport}/${p.period}/${now}`);assert.equal(ship.body.rect,ship.rect,'Steering and public Sprite share the same rectangle');states++;
 }
}
for(const [current,wanted,heading,customSeed,lastTurn,nextTick]of fixture.rotations){
 const ship=sim.spaceRollingCreate(640,480),r={seed:0,customSeed:1992};Object.assign(ship,{heading:current,wanted,stage:0});sim.spaceRollingTick(r,ship,1000);
 assert.equal(ship.heading,heading);assert.equal(r.customSeed,customSeed);assert.equal(ship.lastTurn,lastTurn);assert.equal(ship.nextTick,nextTick);
}
assert.ok(admissions>20&&removals>20,'Repeated complete original admissions and departures');
assert.equal(data.spaceSource.ships.definitions.filter(s=>!s.pending).length,13);
assert.equal(data.spaceSource.ships.rolling.frames.length,20);
for(const [input,integer,fixed]of fixture.math.roots){assert.equal(sim.spaceRollingSquareRoot(input),integer);assert.equal(sim.spaceRollingSquareRoot(input,true),fixed);}
for(const [numerator,denominator,result]of fixture.math.divisions)assert.equal(sim.spaceRollingDivide(numerator,denominator),result);
console.log(`ok —${fixture.profiles.length} original Rolling profiles,${states} complete lifecycle callbacks,${admissions} admissions/${removals} removals,400 heading/wrap/half-turn cases,3114 bounded arithmetic cases and original Q16 steering/target/RNG state`);
