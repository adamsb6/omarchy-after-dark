import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=read('tests/fixtures/spock-path-source.json');sim.data=read('all/art/startrek/spock/index.json');
assert.deepEqual(sim.data.spockSource.path.sineHalf,proof.sine);let cases=0;
for(const profile of proof.rows){
 const path=sim.spockPathCreate(profile.start,profile.end,profile.waves);assert.equal(path.steps,profile.steps);
 for(const row of profile.rows){
  const out=[-1234,-5678],done=sim.spockPathPoint(path,row.index,row.mode,out);cases++;
  assert.equal(done,row.done);assert.deepEqual(out,row.point,JSON.stringify({start:profile.start,end:profile.end,row}));
 }
}
console.log(`ok — ${cases} original Spock prop-path points, three easing modes, fixed-point sine, signed overflow and completed-output preservation`);
