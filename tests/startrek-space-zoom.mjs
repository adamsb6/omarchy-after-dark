import vm from'node:vm';import{readFileSync}from'node:fs';import assert from'node:assert/strict';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),data=read('all/art/startrek/space/index.json'),fixture=read('tests/fixtures/space-zoom-source.json');
const window={addEventListener(){},AfterDark:{define(){},setting:(e,k)=>e.settings?.[k]??null,desktop:()=>({})}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({settings:{module:'space'}});sim.data=data;
const plain=x=>JSON.parse(JSON.stringify(x)),vector=(s,r)=>[r.seed,s.ready,s.active,s.frame,s.deadline,s.offset,s.pendingFlip,s.flipLoading,s.loaded,s.progress,s.direction,...s.rect];
assert.deepEqual(data.spaceSource.ships.sourceHashes,fixture.sourceHashes);let callbacks=0,admissions=0;
for(const profile of fixture.profiles){const s=sim.spaceZoomCreate(profile.factory,profile.memory,...profile.viewport),r={seed:profile.initial[0]};
 const compare=expected=>{assert.deepEqual(vector(s,r),expected.slice(0,-1));assert.deepEqual(plain(s.frames),profile.geometries[expected.at(-1)]);};compare(profile.initial);
 for(const[at,spawnActive,...expected]of profile.rows){sim.spaceZoomLoad(s);
  if(spawnActive!==null){sim.spaceZoomSpawn(r,s,at);assert.equal(s.active,spawnActive);admissions++;}
  sim.spaceZoomTick(s,at);compare(expected);callbacks++;
 }
}
// Pending original GDI sampling is explicit: controllers qualify independently
// without enabling these factories or substituting a generic scale animation.
assert.ok(data.spaceSource.ships.definitions[0].pending);assert.ok(data.spaceSource.ships.definitions[1].pending);
console.log(`ok —${fixture.profiles.length} original zoom profiles,${callbacks} Load/Time and${admissions} admissions; exact14-step geometry, flip/reload, RNG and completion; raster remains separate`);
