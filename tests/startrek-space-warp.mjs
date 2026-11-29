import vm from'node:vm';import{readFileSync}from'node:fs';import{gunzipSync}from'node:zlib';import{createHash}from'node:crypto';import assert from'node:assert/strict';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),data=read('all/art/startrek/space/index.json'),fixture=JSON.parse(gunzipSync(readFileSync(new URL('tests/fixtures/space-warp-source.json.gz',root)))),sampler=read('tools/data/space-warp-sampling.json');
const window={addEventListener(){},AfterDark:{define(){},setting(){}}};vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window});const sim=new window.AfterDarkStarTrek({});sim.data=data;
const one=s=>[...s.rect,...s.bounds,s.ready,s.active,s.vx,s.vy,s.ax,s.ay,s.period,s.deadline,s.flip];let states=0,attempts=0;
assert.deepEqual(fixture.sourceHashes,data.spaceSource.ships.sourceHashes);
for(const profile of fixture.profiles){
 const s=sim.spaceWarpCreate(...profile.viewport),random={seed:profile.initial[0]};let candidates=0;
 const compare=expected=>assert.deepEqual([random.seed,one(s),...s.children.map(one)],expected);
 compare(profile.initial);
 for(const[at,attempt,...expected]of profile.rows){
  if(attempt){sim.spaceWarpSpawn(random,s,at,()=>++candidates>profile.reject);attempts++;}
  sim.spaceWarpTick(s,at);compare(expected);states+=3;
  for(const child of s.children)assert.equal(child.paintFlip,s.flip,'Original parent Flip reverses both cached child canvases');
 }
}
// Every native primitive color/mask pixel remains byte-identical. The parent
// adds only its separately declared two transparent padding columns.
let pixels=0,hidden=0;
for(let part=0;part<3;part++){
 const raster=sim.spaceWarpRaster({warpPart:part}),w=part?sampler.maps.find(r=>r.frame===part).width:238;
 for(const plane of[0,1]){
  const rgb=[];for(let y=0;y<raster.height;y++)for(let x=0;x<w;x++){
   const i=y*raster.width+x;rgb.push(...(plane?[raster.mask[i],raster.mask[i],raster.mask[i]]:raster.palette[raster.indices[i]]));pixels++;
  }
  assert.equal(createHash('sha256').update(Uint8Array.from(rgb)).digest('hex'),sampler.nativeBanks.find(r=>r.frame===part&&r.mask===plane).rgbSha256);
 }
 for(let i=0;i<raster.indices.length;i++)hidden+=raster.mask[i]===255&&raster.indices[i]!==0;
}
assert.equal(pixels,36920);assert.ok(hidden>0);assert.ok(data.spaceSource.ships.definitions[3].warp);
// Source child Time must keep running after the parent leaves.
const s=sim.spaceWarpCreate(640,480);s.active=0;Object.assign(s.children[0],{active:1,vx:65536,rect:[100,100,180,116]});
const order=[];sim.spaceWarpTick(s,50,(child,moved)=>order.push([child.warpPart||0,moved]));assert.deepEqual(order.map(r=>r[0]),[1,2,0]);assert.equal(s.children[0].rect[0],101);
console.log(`ok —${fixture.profiles.length} original Warp profiles,${states} three-actor states,${attempts} admissions;${pixels} native bank pixels,${hidden} hidden colors; source retry quirks, clocks, mirroring and companion lifetimes`);
