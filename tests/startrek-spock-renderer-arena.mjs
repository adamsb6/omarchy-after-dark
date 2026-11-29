// Actual indexed arena/services/wrapper smoke with declared solid test banks.
// Native art selection, cached sampling and polygon coverage are separate proofs.
import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>readFileSync(new URL(p,root)),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};vm.runInNewContext(read('all/modules/startrek.js').toString(),{window,console});
const sim=new window.AfterDarkStarTrek({});sim.data=JSON.parse(read('all/art/startrek/spock/index.json'));sim.mode='spock';sim.cue=()=>{};
const profile=sim.spockPaletteCreate(JSON.parse(read('tools/data/spock-device-palette.json')));
const frames=[];for(let i=0;i<=15;i++){const width=2*Math.trunc(44*i/30),height=Math.trunc(60*i/15);frames.push({width,height});}
sim.data.spockSource.raster={samplers:{flower:{frames}}};
sim.spockRasterBank=(id,profile,flip,sampling)=>{const horta=sim.data.spockSource.graphics.native.hortaFrames[id-1640];let size=id>=1640&&id<=1642?[horta.w,horta.h]:[sim.data.bitmaps[id].w,sim.data.bitmaps[id].h];if(sampling)size=[sampling.width,sampling.height];const source=sim.spockRasterSurface(...size,profile.paletteId,15);source.mask=new Uint8Array(source.indices.length);return source;};
let callbacks=0;
for(const action of[0,1,2,3,4,5,6,7,8,11,12]){
 const scene=sim.spockSceneCreate(640,480,42);scene.x=320;scene.y=160;scene.present=1;sim.spockSceneRefreshFigure(scene);sim.spockSpritePose(scene.figure,0);
 const screen=sim.spockRasterSurface(640,480,profile.paletteId),renderer=sim.spockRasterArena(scene,screen,profile),services=sim.spockRendererServices(renderer);renderer.services=services;scene.services=services;
 sim.spockSceneActorCreate(scene,action,0,services);let n=0;
 for(let now=0;now<=90000;now+=20){if(scene.current===13)break;sim.spockSceneTick(scene,now,services);n++;}
 assert.equal(scene.current,13,'Natural completion of action'+action);assert.ok(n>0);callbacks+=n;
}
{
 const scene=sim.spockSceneCreate(640,480,42);scene.x=200;scene.y=140;sim.spockSceneRefreshFigure(scene);sim.spockSpritePose(scene.figure,0);
 const rgba=new Uint8ClampedArray(640*480*4);for(let i=0;i<rgba.length;i+=4){rgba[i]=(i/4*3)%256;rgba[i+1]=(i/4*7)%256;rgba[i+2]=(i/4*11)%256;rgba[i+3]=255;}
 const screen=sim.spockRasterFromRgba(640,480,rgba,profile),renderer=sim.spockRasterArena(scene,screen,profile),services=sim.spockRendererServices(renderer);renderer.services=services;
 let rect=sim.spockSpriteBounds(scene.figure);renderer.move({id:'figure',rect});renderer.validate();assert.notDeepEqual(Buffer.from(sim.spockRasterRgba(screen,profile)),Buffer.from(rgba));
 scene.x+=180;sim.spockSceneRefreshFigure(scene);sim.spockSpritePose(scene.figure,0);rect=sim.spockSpriteBounds(scene.figure);renderer.move({id:'figure',rect});renderer.validate();
 sim.spockGraphicsRemove(scene,'figure',renderer.callbacks);assert.deepEqual(Buffer.from(sim.spockRasterRgba(screen,profile)),Buffer.from(rgba),'Whole unquantized background restored after moving/removing figure');
}

{
 const scene=sim.spockSceneCreate(640,480,42),screen=sim.spockRasterSurface(640,480,profile.paletteId),renderer=sim.spockRasterArena(scene,screen,profile);
 const phaser=renderer.surface('phaser:1'),poof=renderer.surface('poof:template'),white=renderer.surface('white');
 phaser.mode=6;phaser.origin=[5,7];phaser.clip=[1,2,3,4];poof.pen=23;poof.mode=1;
 renderer.cleanup();
 assert.notEqual(renderer.surface('phaser:1'),phaser);assert.notEqual(renderer.surface('poof:template'),poof);
 assert.equal(renderer.surface('phaser:1').mode,0);assert.deepEqual(Array.from(renderer.surface('phaser:1').origin),[0,0]);assert.equal(renderer.surface('phaser:1').clip,undefined);
 assert.equal(renderer.surface('poof:template').pen,0);assert.equal(renderer.surface('poof:template').mode,0);assert.equal(renderer.surface('white'),white,'Module-globalwhite survives actor cleanup');
}
console.log(`ok —${callbacks} actual typed-raster callbacks across all11 source actions using synthetic banks; whole unquantized background restored and actor canvases recreated; polygon pixels not yet qualified`);
