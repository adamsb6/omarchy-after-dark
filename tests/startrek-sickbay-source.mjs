// Constructor/pointer arithmetic recovered from the supplied Windows module.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=path=>JSON.parse(readFileSync(new URL(path,root)));
const data=read('all/art/startrek/sickbay/index.json');
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document:{},console});
const sim=new window.AfterDarkStarTrek({});sim.data=data;
sim.images=Object.fromEntries(Object.entries(data.bitmaps).map(([id,meta])=>[id,{width:meta.w,height:meta.h}]));
const layouts=read('tests/fixtures/startrek-sickbay-layouts.json');
for(const reference of layouts.cases){
 [sim.w,sim.h]=reference.viewport;
 const layout=sim.sickbayLayout(reference.bottom,reference.jitter);
 const [ox,oy]=reference.origin??[0,0],offset=([l,t,r,b])=>[l+ox,t+oy,r+ox,b+oy];
 assert.equal(layout.font,reference.font);
 assert.deepEqual(Array.from(layout.images,([id,x,y])=>({rid:String(id),rect:[x,y,x+data.bitmaps[id].w,y+data.bitmaps[id].h]})),reference.images.map(item=>({...item,rect:offset(item.rect)})));
 assert.deepEqual(Array.from(layout.lamps,([x,y])=>[x,y,x+42,y+42]),reference.lamps.map(offset));
 assert.deepEqual([layout.left,layout.textTop,layout.textRight,layout.textBottom],offset(reference.textRect));
}
const gauges=read('tests/fixtures/startrek-sickbay-gauges.json');
for(const reference of gauges.cases){
 const gauge={...reference};delete gauge.steps;
 for(const [pos,velocity] of reference.steps){sim.sickbayGaugeStep(gauge);assert.deepEqual([gauge.pos,gauge.velocity],[pos,velocity]);}
}
for(const {count,raw,value} of gauges.randomCases)assert.equal(sim.sickbayRandom(count,()=>raw/32768),value);
sim.sickbayRandom=()=>22;assert.equal(sim.sickbayChooseProfile(Array(10).fill(0)),127,'Maximum original scaled random word cannot select an absent profile128');
delete sim.sickbayRandom;
assert.equal(data.medicalProfiles['112'].diagnosticId,'22');
assert.equal(data.medicalProfiles['106'].diagnosticId,'15');
assert.equal(Object.values(data.medicalProfiles).filter(profile=>profile.diagnosticId).length,22);
const headings=[],text=[];sim.sickbayText=(_g,value,x,y,font)=>{text.push(value);headings.push({value,x,y,font});};
[sim.w,sim.h]=[640,480];const layout=sim.sickbayLayout(0,4);
const diagnostic=(profile)=>{
 const scene={textAt:0,textClock:{last:[0,0,0,0]}},draw=sim.sickbayText;
 sim.sickbayText=()=>{};
 for(let now=0;now<=25000;now+=20)sim.sickbayDiagnostics({fillRect(){}},profile,layout,now,scene);
 sim.sickbayText=draw;sim.sickbayDiagnostics({},profile,layout,25020,scene);
};
diagnostic(data.medicalProfiles['112']);
assert.equal(headings[0].value,'DIAGNOSIS: ');assert.deepEqual([headings[0].x,headings[0].y,headings[0].font],[72,352,'101']);
assert.equal(headings[1].value,'Zienite Poisoning');assert.equal(headings[1].x,172);
assert.ok(text.includes('NOTE:'));assert.ok(!text.some(value=>value.startsWith('Note: Zienite')));
text.length=0;diagnostic(data.medicalProfiles['106']);assert.ok(text.includes('CAUTION:'));
const history=Array.from({length:10},(_,i)=>i);
for(let i=0;i<100;i++){const old=[...history],profile=sim.sickbayChooseProfile(history);assert.ok(profile>=106&&profile<=127);if(profile!==106)assert.ok(!old.includes(profile-106));}
console.log(`ok — ${layouts.cases.length} original Sickbay layouts, ${gauges.cases.length*gauges.cases[0].steps.length} original integer pointer updates,22 named diagnostic associations and native text geometry`);
