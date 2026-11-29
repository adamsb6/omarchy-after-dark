import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root)));
const data=read('all/art/startrek/sickbay/index.json');
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document:{},console});
const sim=new window.AfterDarkStarTrek({});sim.data=data;
const fixture=read('tests/fixtures/sickbay-original-controller.json');
for(const [n,test] of fixture.cases.entries()){
 const state={main:1,phase:2,treatment:0,pulsePreset:4,respirationEnabled:1,pulseInterval:1000,respirationInterval:3000,pulseNext:2000,respirationNext:2000,phaseNext:6100,caseNext:0,treatmentNext:0,...test.input};
 const commands=sim.firstSickbayControl(state,test.input.now,data.medicalProfiles[fixture.profile],()=>test.choice??0);
 const actual=Object.fromEntries(Object.keys(test.output).filter(k=>k!=='gauges').map(k=>[k,state[k]]));
 actual.gauges=Array.from(commands,([i,y,spring,damping])=>[i,y+[54,51,49,49,47,47][i],spring,damping]);
 assert.deepEqual(actual,test.output,`original branch${n}: ${JSON.stringify(test.input)}`);
}
for(const test of fixture.quoteCases){
 const history=[...test.previous];let draws=0;
 const profile=test.weights?{pattern:[[],[],[],[],test.weights.slice(0,5),test.weights.slice(5)]}:data.medicalProfiles[fixture.profile];
 const cue=sim.firstSickbayQuote(profile,history,()=>test.indices[Math.min(draws++,test.indices.length-1)]);
 assert.equal(cue,test.cue);assert.deepEqual(history,test.history);assert.equal(draws,test.draws.length);
}
const audio=[];
window.AfterDarkAudio={catalog:()=>[{id:'1904',duration:.5128},{id:'1206',duration:.8835}],effect:id=>audio.push([sim.t,id])};
Object.assign(sim,{w:640,h:480,layer:{},images:Object.fromEntries(Object.entries(data.bitmaps).map(([id,m])=>[id,{width:m.w,height:m.h}])),draw(){},sickbayText(){}});
sim.sickbayRandom=count=>count===22?6:0;
const phases=new Set();
const g={fillRect(){}};
for(let frame=0;frame<60*60;frame++){
 sim.t=frame/60;sim.sickbay(g,1/60);phases.add(sim.sickbayScene.control.phase);
 assert.ok(sim.sickbayScene.gauges.every(g=>Number.isFinite(g.pos)&&g.pos>=g.min&&g.pos<=g.max));
}
assert.deepEqual([...phases].sort(),[2,3,4,5,6,7]);
assert.ok(audio.some(([,id])=>id==='1904'),'Original1904 heartbeat is active');
assert.ok(audio.some(([,id])=>id==='1206'),'Pattern-selected quote plays during treatment');
assert.ok(!audio.some(([,id])=>id==='1200'),'Zero lookup is excluded by original positive-ID check');
const before=sim.sickbayScene;sim.layer={};sim.sickbay(g,0);
assert.notEqual(sim.sickbayScene,before,'New layer resets source controller and pointer clocks');
const carets=[],textScene={textAt:0,textClock:{last:[0,0,0,0]}},textLayout=sim.sickbayLayout(0,4),textCanvas={fillRect:(...rect)=>carets.push(rect)};
sim.sickbayDiagnostics(textCanvas,data.medicalProfiles['112'],textLayout,0,textScene);
assert.equal(carets.length,1);assert.deepEqual(carets[0].slice(2),[7,8],'Original half-max-width caret matches native56 white pixels');
for(let now=20;now<=25000;now+=20)sim.sickbayDiagnostics(textCanvas,data.medicalProfiles['112'],textLayout,now,textScene);
carets.length=0;sim.sickbayDiagnostics(textCanvas,data.medicalProfiles['112'],textLayout,25020,textScene);
assert.equal(carets.length,0,'Completed text releases the original caret');
console.log(`ok — ${fixture.cases.length} original Sickbay branches, ${fixture.quoteCases.length} original quote selections,60s renderer lifecycle`);
