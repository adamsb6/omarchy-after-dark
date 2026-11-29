import vm from'node:vm';import{readFileSync}from'node:fs';import{gunzipSync}from'node:zlib';import{createHash}from'node:crypto';import assert from'node:assert/strict';
const root=new URL('../',import.meta.url),data=JSON.parse(readFileSync(new URL('all/art/startrek/space/index.json',root))),fixture=JSON.parse(gunzipSync(readFileSync(new URL('tests/fixtures/space-melt-source.json.gz',root))));
const window={addEventListener(){},AfterDark:{define(){},setting(){}}};vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window});const sim=new window.AfterDarkStarTrek({});sim.data=data;
assert.deepEqual(data.spaceSource.ships.sourceHashes,fixture.sourceHashes);
const vector=(r,s)=>[r.seed,r.librarySeed,s.active,...s.rect,s.level,s.lastLevel,s.generated,s.step,s.start,s.flip,...(s.path?[...s.path.start,...s.path.end,s.path.steps,s.path.amplitude,s.path.span]:[0,0,0,0,0,0,0])];let states=0,programs=0;
for(const p of fixture.profiles){
 const s=sim.spaceMeltCreate(...p.viewport),r={seed:p.initial[0],librarySeed:1};let candidates=0;assert.deepEqual(vector(r,s),p.initial);
 for(const[at,attempt,...expected]of p.rows){
  const oldVersion=s.maskVersion;if(attempt)sim.spaceMeltSpawn(r,s,at,()=>++candidates>p.reject);sim.spaceMeltTick(r,s,at);
  const digest=expected.pop();assert.deepEqual(vector(r,s),expected,`${p.seed}/${p.reject}/${p.period}/${at}`);states++;
  assert.equal(s.maskVersion!==oldVersion,!!digest);
  if(digest){assert.equal(createHash('sha256').update(JSON.stringify(s.operations.map(op=>[...op.rect,...op.color]))).digest('hex'),digest);programs++;}
 }
}
const lookup=data.spaceSource.ships.melt.brushes;
for(const level of[0,65535]){
 const commands=sim.firstMissionMeltCommands([0,0,112,95],level,16,1),mask=sim.firstMissionMeltMask(112,95,commands.operations,lookup);
 assert.ok(Array.from(mask).every(v=>v===+(level===65535)),'Original binary materialization endpoints');
}
assert.equal(data.spaceSource.ships.melt.minimumChange,256);assert.equal(data.spaceSource.ships.melt.resolution,16);assert.ok(data.spaceSource.ships.definitions[12].melt);
console.log(`ok —${fixture.profiles.length} original Melt profiles,${states} lifecycle states,${programs} complete gray programs; independent DLL RNG, min-change guards, sine arcs, native brush data and exact binary endpoints`);
