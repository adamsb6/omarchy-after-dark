// Independent execution of the supplied original3/6/7 chooser instructions.
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:(el,key)=>el.settings[key]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({settings:{}}),fixture=JSON.parse(readFileSync(new URL('tests/fixtures/horta-original-chooser.json',root)));
for(const [index,row] of fixture.rows.entries()){
 const paths=fixture.profiles[row.profile].map(p=>({...p,path:Array.from({length:p.length??200},(_,i)=>[(p.x??-30)+i,p.y??200])}));
 sim.firstHortaSeed=row.input.seed;
 const actual=sim.firstHortaChoose(paths,{...row.input,width:row.width});
 assert.deepEqual(JSON.parse(JSON.stringify({...actual,randomState:sim.firstHortaSeed})),row.output,'Original chooser case '+index+' '+JSON.stringify({profile:row.profile,...row.input}));
}
console.log('ok — '+fixture.rows.length+' original Horta chooser cases, nested rejection, retained previous slot, redshirt clearance and exact RNG');
// Failed choices mutate each actor's previous slot, including sparse slot maps.
sim.hortaSlots=[null,0,1];sim.hortaPaths=[{path:[[10,100],[11,100]],active:1},{path:[[20,200],[21,200]],active:1}];
const actor={path:0,choicePrevious:1};let prior;
const choose=sim.firstHortaChoose;
sim.firstHortaChoose=(_paths,options)=>{prior=options.previous;return {success:false,previous:2};};
assert.equal(sim.firstHortaJoinPath(0,actor),null);assert.equal(prior,1);assert.equal(actor.choicePrevious,2);
sim.firstHortaJoinPath(0,actor);assert.equal(prior,2);sim.firstHortaChoose=choose;
