// Expectations come from original arithmetic, not from the JS implementation.
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root)));
const data=read('all/art/startrek/brain-cells/index.json');
const ctx=new Proxy({},{get:()=>()=>{}}),document={createElement:()=>({getContext:()=>ctx})};
const window={addEventListener(){},AfterDark:{define(){},desktop:()=>({}),setting:(el,key)=>el.settings[key]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console});
const sim=new window.AfterDarkStarTrek({settings:{module:'brain-cells','clear-every':'Never'}});
sim.loaded(data,{});sim.resize(640,480);sim.cue=()=>{};sim.drawBrainCell=()=>{};
const original=read('tests/fixtures/startrek-brain-paths.json');
let commands=0;
for(const test of original.cases){
  const actual=sim.brainCommands(test.start,test.end,test.old,test.new,test.values,test.purge,false,test.step);
  assert.deepEqual(JSON.parse(JSON.stringify(actual.commands)),test.commands);
  assert.deepEqual(Array.from(actual.holding),[test.poseA,test.poseB]);commands+=test.commands.length;
}
// Native frames247–255 and260–265: every captured center is an original record.
const normal=[[64,187],[120,181],[177,176],[205,171],[261,158],[317,138],[374,111],[430,77],[458,57]];
const purge=[[487,50],[488,92],[498,177],[510,261],[515,346],[515,430]];
for(const [test,points] of [[original.cases.at(-2),normal],[original.cases.at(-1),purge]]){
  for(const [x,y] of points)assert.ok(test.commands.some(command=>command[1]===x&&command[2]===y));
}
sim.el.settings['max-cells']='Many';assert.equal(sim.brainPopulation(),5,'Native640x480 population at raw default51');
sim.el.settings['max-cells']='One';assert.equal(sim.brainPopulation(),1);
sim.el.settings['max-cells']=100;assert.equal(sim.brainPopulation(),8);
sim.el.settings['max-cells']=0;assert.equal(sim.brainPopulation(),1);
sim.el.settings['clear-every']=14;assert.equal(sim.brainClearInterval(),84,'Original raw slider uses6000ms units');
sim.el.settings['clear-every']=0;assert.equal(sim.brainClearInterval(),15,'Original minimum interval');
sim.el.settings['clear-every']='Never';sim.el.settings['max-cells']='Swarms';
for(let frame=0;frame<3000;frame++){
  sim.t+=.025;sim.brain_cells(ctx,.025);
  assert.ok(sim.brainController.active<=2);
  assert.equal(sim.brainController.active,sim.people.filter(cell=>cell.phase===1||cell.phase===4).length);
  for(const cell of sim.people)if(cell.phase===2||cell.phase===3){assert.equal(cell.x,cell.targetX);assert.equal(cell.y,cell.targetY);}
}
// A deterministic no-departure breath proves state7/8 intervals, not a fixed hold.
const cell={phase:2,holding:[8,7],targetX:247,targetY:290};
const random=sim.brainRandom;sim.brainRandom=()=>1;sim.advanceBrainCell(cell,100);
assert.equal(cell.poseState,8);assert.equal(cell.phase,3);assert.equal(cell.nextTick,100.301);
sim.advanceBrainCell(cell,cell.nextTick);assert.equal(cell.poseState,7);assert.equal(cell.phase,2);assert.equal(cell.nextTick,101.302);
sim.brainRandom=random;
sim.el.settings['clear-every']=0;sim.brainController.lastClear=sim.t-16;
for(let frame=0;frame<3000;frame++){
  sim.t+=.025;sim.brain_cells(ctx,.025);
  if(!sim.brainPurge&&sim.brainController.lastClear>75)break;
}
assert.equal(sim.brainPurge,null,'Purge completes after original controller detaches all cells');
assert.ok(sim.people.every(cell=>cell.phase===0));
console.log(`ok — ${original.cases.length} original Brain paths/${commands} commands,15 native centers, integer population, breathing and2-motion-slot purge`);
