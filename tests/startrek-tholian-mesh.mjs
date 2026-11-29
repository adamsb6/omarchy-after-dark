import fs from 'node:fs';import assert from 'node:assert/strict';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null,desktop:()=>({})}};
vm.runInNewContext(fs.readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});
const profiles=JSON.parse(fs.readFileSync(new URL('tests/fixtures/tholian-mesh-source.json',root))).rows;
for(const profile of profiles){
 const random={seed:profile.seed},mesh=sim.tholianMeshCreate(random);
 sim.tholianMeshConfigure(mesh,profile.mode,profile.large,profile.speed);
 assert.equal(mesh.bank,profile.bank);assert.equal(mesh.thickness,profile.thickness);assert.deepEqual(Array.from(mesh.sourceRect),profile.sourceRect);
 for(const frame of profile.frames){
  const rect=frame.input.slice(),commands=JSON.parse(JSON.stringify(sim.tholianMeshDraw(mesh,rect,[0,0,640,480],[240,200,400,280])));
  try{assert.deepEqual({rect,texture:[mesh.x,mesh.xCount,mesh.diagonal,mesh.diagonalCount],seed:random.seed,commands},frameWithoutInput(frame));}
  catch(e){console.log(profile.mode,profile.large,profile.speed,frame.input);throw e;}
 }
}
function frameWithoutInput({input,...frame}){return frame;}
console.log('ok —',profiles.length*80,'original Tholian mesh callbacks, six modes, two sizes, three speeds and shared RNG');
const paletteProfiles=JSON.parse(fs.readFileSync(new URL('tests/fixtures/tholian-mesh-source.json',root))).paletteRows;
for(const profile of paletteProfiles){
 const state={phase:profile.phase,direction:profile.direction,indices:[1,2]};
 for(const frame of profile.frames){
  const events=JSON.parse(JSON.stringify(sim.tholianPaletteStep(state,frame.at)));
  assert.deepEqual({at:frame.at,phase:state.phase,direction:state.direction,nextAt:state.nextAt,events},frame);
 }
}
console.log('ok — 156 original two-entry Tholian palette cycles and 32-bit deadlines');
