// Integrate the shipped original planes/samplers with the actual typed renderer.
// Individual source/native fixtures qualify the inputs; this is a runtime smoke,
// not a historical whole-scene trajectory or audio/video synchronization proof.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=name=>readFileSync(new URL(name,root)),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(read('all/modules/startrek.js').toString(),{window,console});
const sim=new window.AfterDarkStarTrek({});sim.data=JSON.parse(read('all/art/startrek/spock/index.json'));sim.mode='spock';sim.cue=()=>{};
const profile=sim.spockPaletteCreate(sim.data.spockSource.raster.profile);let callbacks=0;
for(const action of [0,1,2,3,4,5,6,7,8,11,12]){
 const scene=sim.spockSceneCreate(640,480,42);scene.x=320;scene.y=160;scene.present=1;sim.spockSceneRefreshFigure(scene);sim.spockSpritePose(scene.figure,0);
 const screen=sim.spockRasterSurface(640,480,profile.paletteId),renderer=sim.spockRasterArena(scene,screen,profile),services=sim.spockRendererServices(renderer);renderer.services=services;scene.services=services;
 sim.spockSceneActorCreate(scene,action,0,services);let frames=0,visible=false;
 for(let now=0;now<=90000;now+=20){if(scene.current===13)break;sim.spockSceneTick(scene,now,services);frames++;if(!visible&&now%200===0)visible=screen.indices.some(value=>value!==0);}
 assert.equal(scene.current,13,'Native-artwork action completes '+action);assert.ok(frames>0);callbacks+=frames;
 assert.ok(visible,'Original artwork reached the retained screen before departure '+action);
}
// Resolve every shipped cached frame in both directions, including all five
// different-size mask uploads and the independently captured26px Nomad body.
for(const [id,original] of Object.entries(sim.data.spockSource.raster.frames))for(const flip of [false,true]){
 const image=sim.spockRasterBank(Number(id),profile,flip);assert.equal(image.indices.length,image.width*image.height);assert.equal(image.mask.length,image.indices.length);
 if(![1640,1641,1642,3006].includes(Number(id))){assert.equal(image.width,original.w);assert.equal(image.height,original.h);}
}
console.log(`ok — ${callbacks} typed-renderer callbacks through all11 original actions with shipped native-profile artwork, complete cache/mask uploads and mirrored banks`);
