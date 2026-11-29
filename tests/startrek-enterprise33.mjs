import vm from'node:vm';import{readFileSync}from'node:fs';import assert from'node:assert/strict';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),data=read('all/art/startrek/space/index.json'),fixture=read('tests/fixtures/enterprise33-source.json');
const document={createElement:()=>({width:0,height:0,getContext:()=>new Proxy({},{get:()=>()=>{}})})};
const window={addEventListener(){},AfterDark:{define(){},setting:(e,k)=>e.settings[k]??null,desktop:()=>({})}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console});
const sim=new window.AfterDarkStarTrek({settings:{module:'space'}});sim.loaded(data,{});sim.resize(640,480);
const plain=x=>JSON.parse(JSON.stringify(x));let count=0;
assert.deepEqual(data.enterprise33Source.sourceHashes,fixture.sourceHashes);
for(const profile of fixture.profiles){
 const state=sim.enterprise33Create(profile.kind,profile.flip);
 for(const row of profile.rows){
  const commands=sim.enterprise33Commands(state,row.at,...row.xy,row.mode);
  assert.deepEqual(plain(commands),row.commands,`${profile.kind}/${profile.flip}/${row.at}: original ordered copies`);
  const {phase,offPhase,deadline,position}=state;assert.deepEqual(plain({phase,offPhase,deadline,position}),row.state,`${profile.kind}/${profile.flip}/${row.at}: original clock and phases`);count++;
 }
}
// Strict unsigned comparison, no catch-up loop, and a flip invalidates the
// position even when the external caller remains at the origin.
const state=sim.enterprise33Create();assert.equal(sim.enterprise33Commands(state,0).length,0);
assert.equal(sim.enterprise33Commands(state,1).length,4);assert.equal(state.phase,0);
assert.equal(sim.enterprise33Commands(state,334).length,0);assert.equal(sim.enterprise33Commands(state,335).length,4);assert.equal(state.phase,1);
sim.enterprise33Flip(state);assert.equal(state.position[0],-8000);assert.equal(state.flip,true);
assert.equal(sim.enterprise33Commands(state,335).at(-1).sourceCanvas,'body');
const before=state.phase;sim.enterprise33Commands(state,100000);assert.equal(state.phase,(before+1)%3,'One phase per callback after long delay');
const tholian=read('all/art/startrek/tholian-web/index.json');assert.deepEqual(tholian.enterprise33Source,data.enterprise33Source,'Both callers use the same shared source banks');
for(let id=1810;id<=1820;id++)assert.equal(data.bitmaps['enterprise33-'+id].monochrome,false);
console.log(`Original AD_MOD33: ${count} front/side normal/masked/moved/flipped drawing callbacks and phase clocks match`);
