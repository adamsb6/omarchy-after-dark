import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=read('tests/fixtures/spock-phaser-ready-source.json');
for(const {input,output}of proof.rows)assert.equal(sim.spockPhaserPositionReady(input),output,JSON.stringify(input));
const director=read('tests/fixtures/spock-director-source.json');
for(const row of director.rows){const old=structuredClone(row.input),modern=structuredClone(row.input);modern.phaserPositionReady=modern.flowerReady;delete modern.flowerReady;const a=[],b=[];assert.equal(sim.spockDirectorChoose(modern,modern.now,a),sim.spockDirectorChoose(old,old.now,b));assert.deepEqual(modern.history,old.history);assert.equal(modern.seed,old.seed);assert.equal(modern.current,old.current);assert.deepEqual(JSON.parse(JSON.stringify(a)),JSON.parse(JSON.stringify(b)));}
console.log(`ok — ${proof.rows.length} original phaser-position predicates, signed bounds/equality, and ${director.rows.length} director readiness-name compatibility cases`);
