import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),plain=v=>JSON.parse(JSON.stringify(v));
// A tiny pixel-backed canvas supplies the real screenshot/output factory
// operations. Sprite banks remain explicitly synthetic; native sampling and
// triangle coverage are separate qualifications, not inferred from this test.
function canvas(){
 const image={width:0,height:0,pixels:null,puts:0},storage=()=>{if(image.pixels?.length!==image.width*image.height*4)image.pixels=new Uint8ClampedArray(image.width*image.height*4);return image.pixels;};
 const context={imageSmoothingEnabled:true,fillStyle:'#000',
  fillRect(x,y,w,h){const pixels=storage();for(let yy=y;yy<y+h;yy++)for(let xx=x;xx<x+w;xx++)pixels.set([0,0,0,255],(yy*image.width+xx)*4);},
  drawImage(source,x,y,w=source.width,h=source.height){const pixels=storage();for(let yy=0;yy<h;yy++)for(let xx=0;xx<w;xx++){const sx=Math.floor(xx*source.width/w),sy=Math.floor(yy*source.height/h);pixels.set(source.pixels.subarray((sy*source.width+sx)*4,(sy*source.width+sx)*4+4),((y+yy)*image.width+x+xx)*4);}},
  createImageData:(w,h)=>({width:w,height:h,data:new Uint8ClampedArray(w*h*4)}),
  getImageData:()=>({data:storage().slice()}),putImageData(value){storage().set(value.data);image.puts++;}};
 image.getContext=()=>context;return image;
}
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}},document={createElement:canvas};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console});
const native=read('tools/data/spock-device-palette.json');
function screenshot(w,h){const image={width:w,height:h,pixels:new Uint8ClampedArray(w*h*4)};for(let p=0;p<w*h;p++)image.pixels.set([(p*3+1)%256,(p*7+2)%256,(p*11+3)%256,255],p*4);return image;}
function make(){
 const sim=new window.AfterDarkStarTrek({getBoundingClientRect:()=>({left:10,top:30})});sim.data=read('all/art/startrek/spock/index.json');sim.mode='spock';sim.w=640;sim.h=480;sim.nativeW=1280;sim.nativeH=960;sim.scale=2;sim.layer={};sim.desktop=screenshot(640,480);sim.cue=()=>{};sim.setting=(_,fallback)=>fallback;sim.spockSourceEpoch=()=>0x1234002a;
 const frames=[];for(let i=0;i<=15;i++)frames.push({width:2*Math.trunc(44*i/30),height:Math.trunc(60*i/15)});
 sim.data.spockSource.raster={profile:native,samplers:{flower:{frames}}};
 sim.spockRasterBank=(id,profile,flip,sampling)=>{const horta=sim.data.spockSource.graphics.native.hortaFrames[id-1640];let size=id>=1640&&id<=1642?[horta.w,horta.h]:[sim.data.bitmaps[id].w,sim.data.bitmaps[id].h];if(sampling)size=[sampling.width,sampling.height];const source=sim.spockRasterSurface(...size,profile.paletteId,15);source.mask=new Uint8Array(source.indices.length);return source;};
 return sim;
}
const digest=bytes=>createHash('sha256').update(bytes).digest('hex'),runs=[];
for(const hz of[30,60,144]){
 const sim=make(),outputs=[],g={drawImage:output=>outputs.push(output)};sim.spockSourceFrame(g,0);
 const scene=sim.sourceSpockScene,output=scene.output,pixels=scene.outputPixels,context=scene.outputContext;
 assert.equal(scene.clock,0x1234002a);assert.ok(scene.actor,'dt0 performs the first source selector/constructor callback');
 assert.deepEqual(Buffer.from(scene.raster.surface('screen').rgba),Buffer.from(sim.desktop.pixels),'Screenshot RGBA captured without global quantization');
 assert.deepEqual(Array.from(output.pixels.slice(0,4)),Array.from(sim.desktop.pixels.slice(0,4)),'Unmodified screenshot corner survives the actual output path');
 for(let n=0;n<hz*10;n++)sim.spockSourceFrame(g,1/hz);
 assert.equal(sim.sourceSpockScene,scene);assert.equal(scene.output,output);assert.equal(scene.outputPixels,pixels);assert.equal(scene.outputContext,context);assert.ok(outputs.every(item=>item===output));
 assert.equal(scene.clock,(0x1234002a+10000)>>>0);
 runs.push({state:plain({clock:scene.clock,seed:scene.seed,x:scene.x,y:scene.y,direction:scene.direction,current:scene.current,history:scene.history,deadline:scene.deadline,blocked:scene.blocked,drawingBlocked:scene.drawingBlocked,present:scene.present,figure:scene.figure,phase:scene.actor?.phase,frame:scene.actor?.frame,sprites:scene.spriteBackground.sprites}),output:digest(output.pixels)});
}
assert.deepEqual(runs[0],runs[1]);assert.deepEqual(runs[1],runs[2]);
{
 const sim=make(),g={drawImage(){}};sim.spockSourceFrame(g,0);let previous=sim.sourceSpockScene;
 sim.layer={};sim.spockSourceFrame(g,0);assert.notEqual(sim.sourceSpockScene,previous);previous=sim.sourceSpockScene;
 sim.w=853;sim.h=360;sim.desktop=screenshot(853,360);sim.spockSourceFrame(g,0);assert.notEqual(sim.sourceSpockScene,previous);assert.equal(sim.sourceSpockScene.output.width,853);assert.equal(sim.sourceSpockScene.output.height,360);previous=sim.sourceSpockScene;
 sim.setting=(name,fallback)=>name==='clear-screen-first'?'yes':fallback;sim.spockSourceFrame(g,0);assert.notEqual(sim.sourceSpockScene,previous);assert.ok(sim.sourceSpockScene.clear);assert.deepEqual(Array.from(sim.sourceSpockScene.raster.surface('screen').rgba.slice(0,4)),[0,0,0,255]);
}
{
 const sim=make(),g={drawImage(){}};sim.spockSourceFrame(g,0);const scene=sim.sourceSpockScene;
 Object.assign(scene,{present:1,current:13,blocked:0,drawingBlocked:0,deadline:0});sim.spockSceneRefreshFigure(scene);sim.spockSpritePose(scene.figure,0);
 const events=[];scene.raster.event=event=>events.push(plain(event));sim.spockPointer=[810,430];window.AfterDarkInteraction={active:true};
 const seed=scene.seed,history=Array.from(scene.history);sim.spockSourceFrame(g,.02);
 assert.ok(events.some(e=>e[0]==='look'&&e[1]===400&&e[2]===200),'Global remappable interactive bridge reaches source gaze with scaled/window-relative cursor');
 assert.equal(scene.seed,seed);assert.deepEqual(Array.from(scene.history),history);assert.equal(scene.actor,null);assert.equal(scene.interactive,true);
 window.AfterDarkInteraction.active=false;sim.interactive=true;scene.deadline=0;sim.spockSourceFrame(g,.02);assert.equal(scene.interactive,false,'Global explicitfalse overrides the legacy localCaps flag');
 window.AfterDarkInteraction=undefined;
}
console.log('ok — inactive Spock factory dt0,10s30/60/144Hz source/RNG/pixel parity, reusable output, layer/resize/clear restart, screenshot RGBA and scaled interactive gaze');
