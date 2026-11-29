// Text programs and complete diagnostic timelines executed from the supplied
// pinned Windows SICKBAY and AD_MOD binaries. No original binaries are needed.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=path=>JSON.parse(readFileSync(new URL(path,root)));
const data=read('all/art/startrek/sickbay/index.json'),source=read('tests/fixtures/sickbay-original-text.json');
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document:{},console});
const sim=new window.AfterDarkStarTrek({});sim.data=data;
sim.images=Object.fromEntries(Object.entries(data.bitmaps).map(([id,meta])=>[id,{width:meta.w,height:meta.h}]));
const plain=value=>JSON.parse(JSON.stringify(value));
let programGlyphs=0,controllerGlyphs=0;
for(const c of [...source.programs,...source.boundsCases]){
 if(c.bottom===undefined)assert.deepEqual(plain(sim.firstSickbayTextWrap(c.text,c.font,c.width)),c.lines,`${c.font}: ${c.text}`);
 const state={font:c.font,layout:{left:0,textRight:c.width,textBottom:c.bottom??3000,compact:c.font==='100'},rows:[['',c.text]],last:[0],baseline:20,visible:[],startedAt:-1};
 const glyphs=[];sim.firstSickbayTextRow(state,0,0);
 let finished;
 for(let now=0;now<=22000;now+=50){sim.firstSickbayTextTick(state,now,(char,x,y,t)=>glyphs.push([t,char,x,y]));if(state.index===1){finished=now;break;}}
 assert.deepEqual(glyphs,c.glyphs,`original glyph clock: ${c.font}: ${c.text}`);
 assert.equal(finished,c.finished);programGlyphs+=glyphs.length;
}
for(const c of [...source.controllers,...source.cadenceCases]){
 const [left,textTop,textRight,textBottom]=c.rect,layout={left,textTop,textRight,textBottom,font:c.font,compact:c.font==='100'},state={last:[0,0,0,0]},glyphs=[];
 const emit=(char,x,y,t)=>glyphs.push([t,char,x,y]);
 sim.firstSickbayTextStart(state,data.diagnosticCases[c.diagnostic],layout,c.start,emit);
 for(let now=c.start+c.cadence;now<=22000;now+=c.cadence)sim.firstSickbayTextTick(state,now,emit);
 assert.deepEqual(glyphs,c.glyphs,`complete original diagnosis ${c.profile}, font${c.font}, ${c.cadence}ms caller`);
 assert.equal(state.index,4);controllerGlyphs+=glyphs.length;
}
// Rendering uses the same state machine, including its original solid caret.
const layout={left:52,textTop:328,textRight:564,textBottom:480,font:'101',compact:false};
const scene={textAt:40,textClock:{last:[0,0,0,0]}},profile=data.medicalProfiles['122'];
const drawn=[],rects=[],g={fillRect(...args){rects.push({colour:this.fillStyle,rect:args});}};
sim.sickbayText=(_g,text,x,y,font)=>drawn.push({text,x,y,font});
sim.sickbayDiagnostics(g,profile,layout,40,scene);
assert.deepEqual(rects.pop(),{colour:'#ffffff',rect:[172,340,7,8]});
sim.sickbayDiagnostics(g,profile,layout,60,scene);
assert.equal(scene.textClock.current.text,'C');
// A delayed frame emits one glyph rather than instantly filling a paragraph.
sim.sickbayDiagnostics(g,profile,layout,1060,scene);
assert.equal(scene.textClock.current.text,'Cr');
for(let now=1080;now<=22000;now+=20)sim.sickbayDiagnostics(g,profile,layout,now,scene);
assert.equal(scene.textClock.index,4);const count=rects.length;
sim.sickbayDiagnostics(g,profile,layout,23000,scene);assert.equal(rects.length,count,'completed text has no caret');
assert.ok(drawn.some(row=>row.text==='DIAGNOSIS: '&&row.x===72&&row.y===348));
// Starting another patient preserves the four independent original clocks.
const clocks=[...scene.textClock.last];scene.textAt=24000;
sim.sickbayDiagnostics(g,profile,layout,24000,scene);assert.deepEqual(Array.from(scene.textClock.last),clocks);
sim.sickbayDiagnostics(g,profile,layout,24020,scene);assert.equal(scene.textClock.current.text,'C');
console.log(`ok — ${source.programs.length} original wrapping/clock programs +${source.boundsCases.length} vertical bounds (${programGlyphs} glyphs), ${source.controllers.length} complete original diagnosis layouts +2 caller cadences (${controllerGlyphs} glyphs), production caret and no catchup`);
