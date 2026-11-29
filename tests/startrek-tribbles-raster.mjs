// Modern retained painter contract. Native GDI stretch remains separately qualified.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),canvases=[],plays=[],math=Object.create(Math);math.random=()=>0;
const context=()=>({images:[],fills:[],drawImage(...args){this.images.push(args);},clearRect(){},fillRect(...args){this.fills.push(args);}});
const document={createElement(){const g=context(),c={width:0,height:0,getContext:()=>g};canvases.push(c);return c;}};
const window={addEventListener(){},AfterDark:{define(){},setting:(el,key)=>el.settings[key]??null,desktop:()=>({})},
 AfterDarkAudio:{effect:(cue,options)=>plays.push({cue,options}),stopChannel(){}}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console,Math:math});
const data=JSON.parse(readFileSync(new URL('all/art/startrek/tribbles/index.json',root))),plain=x=>JSON.parse(JSON.stringify(x));
function setup(clear='yes'){
 const sim=new window.AfterDarkStarTrek({settings:{module:'tribbles',reproduce:'Never',klingon:'Never',sound:'yes','clear-screen-first':clear}});
 sim.loaded(data,Object.fromEntries(Object.entries(data.bitmaps).map(([id,m])=>[id,{width:m.w,height:m.h}])));sim.resize(640,480);
 const g=context();sim.tribbles(g,0);return {sim,g};
}
const a=setup(),b=setup();
for(let i=0;i<100;i++)a.sim.tribbles(a.g,.01);
for(let i=0;i<40;i++)b.sim.tribbles(b.g,.025);
for(const key of ['clock','seed','actors','heights','order','minimum'])assert.deepEqual(plain(a.sim.tribblesScene[key]),plain(b.sim.tribblesScene[key]),'Display refresh must not accelerate original Time/RNG');
assert.equal(a.sim.tribblesScene.clock,1000);
const scene=a.sim.tribblesScene;
for(let i=0;i<380;i++)a.sim.tribbles(a.g,.05);
assert.ok(scene.context.images.length>0,'Source remove(keep=1) paints fallen adults into retained background');
assert.ok(scene.minimum<scene.floor,'The height field reflects retained pile deposits');
assert.ok(scene.actors.slice(5).every(actor=>actor.phase===0),'Never suppresses births while adults recycle');
assert.ok(plays.every(({options})=>options.exclusive&&options.channel==='star-trek:tribbles'),'Original cues replace the module channel');
const crop=context();a.sim.tribblesPaintActor(crop,{id:7,image:[108,0,135,71],rect:[200,20,227,91]});
assert.deepEqual(crop.images[0].slice(1),[108,0,27,71,200,20,27,71],'Klingon door reveals an original27px strip, without resizing the full window');
const desktop=setup('no'),pile=desktop.sim.tribblesScene;
assert.equal(pile.context.fills.length,0,'Clear off initially preserves the captured desktop');
pile.minimum=149;desktop.sim.tribbles(desktop.g,.05);
assert.deepEqual(pile.context.fills.at(-1),[0,0,640,480],'Original pile threshold clears the screen even when startup clear was off');
assert.equal(pile.minimum,pile.floor);assert.equal(pile.clear,1);
a.sim.resize(960,720);a.sim.tribbles(a.g,0);
assert.notEqual(a.sim.tribblesScene,scene,'Resize rebuilds source positions and retained pile');
assert.equal(a.sim.tribblesScene.minimum,a.sim.tribblesScene.floor);
console.log('ok — Tribbles refresh-independent Time, retained piles, original Klingon crop, threshold clear and resize');
