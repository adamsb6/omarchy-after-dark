// Behavioral regressions established from the original Windows recordings.
// See docs/star-trek-references.md for sources and fidelity limits.
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root)));
const log=[];
const ctx=new Proxy({measureText:s=>({width:String(s).length*8}),createRadialGradient:()=>({addColorStop(){}}),
  getImageData:(_x,_y,w,h)=>({width:w,height:h,data:new Uint8ClampedArray(w*h*4)})},
  {get:(o,k)=>k in o?o[k]:(...args)=>log.push([k,...args])});
const document={createElement:()=>({width:0,height:0,getContext:()=>ctx})};
const window={addEventListener(){},AfterDarkAudio:{effect(){}},AfterDark:{define(){},desktop:()=>({}),setting:(el,k)=>el.settings[k]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console});
function make(slug,extra={}){
  const data=read('all/art/startrek/'+slug+'/index.json');
  const settings={...data.defaults,...extra,module:slug};
  const sim=new window.AfterDarkStarTrek({settings});
  sim.loaded(data,Object.fromEntries(Object.entries(data.bitmaps).map(([id,b])=>[id,{width:b.w,height:b.h}])));sim.resize(640,480);
  sim.cue=()=>{};return sim;
}
const brain=make('brain-cells',{'max-cells':'Swarms','clear-every':'Never'});
brain.brain_cells(ctx,.1);
assert.equal(brain.people.filter(cell=>cell.phase===1).length,2,'The original admits at most2 initially moving cells');
assert.ok(brain.people.every(cell=>cell.poseState===-1),'Initial cells enter from offscreen corners');
for(let i=0;i<300;i++){brain.t+=.1;brain.brain_cells(ctx,.1);}
assert.ok(brain.people.length>0&&brain.brainController.active<=2);
brain.el.settings['clear-every']=0;brain.brainController.lastClear=brain.t-16;brain.brain_cells(ctx,.1);
assert.ok(brain.brainPurge&&brain.people.length,'Clear Every keeps cells until their original departure commands complete');
brain.t+=.3;brain.brain_cells(ctx,.3);
assert.ok(brain.people.some(cell=>cell.whiten>0),'The cell artwork still receives the palette flash');
assert.ok(!log.some(entry=>entry[0]==='fillRect'&&entry[1]===0&&entry[2]===0&&entry[3]===640&&entry[4]===480),'Palette changes never paint a white rectangle over the background');
for(let i=0;i<1000;i++){brain.t+=.05;brain.brain_cells(ctx,.05);if(!brain.brainPurge)break;}
assert.equal(brain.brainPurge,null,'The clear cycle finishes after all source controllers detach');
assert.ok(brain.people.every(cell=>cell.phase===0),'Original cell objects reset for a fresh arrival cycle');

const horta=make('horta',{horta:'3',fertility:'Never','red-shirts':'0'});
for(let i=0;i<1200;i++){horta.t+=.25;horta.horta(ctx,.25);}
assert.equal(horta.people.length,3);assert.equal(horta.marks.length,0);
assert.equal(horta.hortaPaths.filter(path=>path.opening).length,2,'Original opening cave count is independent of Horta population');
for(const path of horta.hortaPaths){
  assert.ok(path.points.length<=740,'Original per-pixel paths include50pixels beyond the viewport');
  if(path.opening)assert.ok(path.points.every(p=>p.y===path.y),'Opening walking paths retain original flat floors');
}
const old=horta.hortaPaths;horta.resize(640,480);horta.horta(ctx,.1);
assert.notEqual(horta.hortaPaths,old,'Same-size resize creates fresh original cave artwork');

const frontier=make('final-frontier',{'show-title':'yes'}),draws=[],texts=[];
frontier.draw=(_g,id,x,y,o)=>draws.push({id,x,y,o});frontier.text=(_g,text)=>texts.push(text);
frontier.firstFrontierEnter(4);frontier.final_frontier(ctx,.1);
assert.ok(draws.some(d=>d.id===1880&&d.y>350),'The title belongs at the bottom of the original scene');
assert.ok(!texts.length,'No unobserved actor credits');
const globes=[];
frontier.firstFrontierGlobe=(id,angle,crescent)=>{globes.push({id,angle,crescent});return {width:256,height:crescent?256:50};};
frontier.el.settings['spin-planets']='no';frontier.firstFrontierEnter(2);frontier.final_frontier(ctx,1);
assert.equal(globes.at(-1).id,2010,'The partial horizon uses original red frame 2010');
const fixedAngle=frontier.firstFrontierState.angle;
frontier.final_frontier(ctx,1);assert.equal(frontier.firstFrontierState.angle,fixedAngle,'Disabled spin freezes the texture, without hiding its planet');
frontier.el.settings['spin-planets']='yes';frontier.final_frontier(ctx,1);
assert.equal(frontier.firstFrontierState.angle,(fixedAngle-5+512)%512,'Compatibility clock caps stalled-frame catch-up to five original spin steps');
frontier.firstFrontierEnter(3,false,()=>.75);frontier.final_frontier(ctx,1);assert.equal(globes.at(-1).id,2011,'Crescent scene uses original blue frame 2011');
const crescentAngle=frontier.firstFrontierState.angle;frontier.final_frontier(ctx,1);
assert.equal(frontier.firstFrontierState.angle,(crescentAngle+5)%512,'Unmirrored crescent spins in the opposite direction');
frontier.el.settings['spin-planets']='no';frontier.final_frontier(ctx,1);const frozen=frontier.firstFrontierState.angle;
frontier.final_frontier(ctx,1);assert.equal(frontier.firstFrontierState.angle,frozen,'Live disabling spin preserves the current orientation');

const mission=make('mission'),sprites=[],missionImageIds=new Map(Object.entries(mission.images).map(([id,image])=>
  [image,Number(Object.entries(mission.data.actorData.kirk.background.opaque).find(([,key])=>key===id)?.[0]??id)]));
const missionContext=new Proxy({drawImage:(image,...xy)=>sprites.push({id:missionImageIds.get(image),xy})},{get:(target,key)=>target[key]??(()=>{})});
mission.draw=(_g,id)=>sprites.push({id});
mission.firstMissionKirk(missionContext,0);
// Original15 initializes logicalhead2/torso0/arm0. Calendar time does not
// select raw head images or arbitrarily put Kirk's hand against his face.
for(const id of [3430,3452,3400,3480,3481,3490,3560])assert.ok(sprites.some(draw=>draw.id===id),`Original Kirk component ${id}`);
assert.ok(!sprites.some(draw=>draw.id===3330),'Scotty is absent from the Kirk camera');
assert.deepEqual(sprites.find(draw=>draw.id===3560).xy,[265,270],'Original legs are drawn at native size and center-relative location');
sprites.length=0;mission.firstMissionTube(missionContext);
assert.ok(sprites.some(draw=>draw.id===3330));assert.ok(!sprites.some(draw=>draw.id===3430),'Kirk is absent from the Jefferies tube camera');
sprites.length=0;mission.firstMissionViewFrame(missionContext);
assert.ok(!sprites.some(draw=>[3430,3330].includes(draw.id)),'Viewscreen frame is a separate camera');

const comms=make('communications',{style:'Subspace 24'}),commsSprites=[];
comms.draw=(_g,id)=>commsSprites.push(id);comms.stateTime=10;comms.communications(ctx,.1);
assert.ok(commsSprites.includes(2605),'Subspace messages carry the original Starfleet delta');
comms.el.settings.style='Hortavetica 22';commsSprites.length=0;comms.communications(ctx,.1);
assert.ok(commsSprites.some(id=>id>=1640&&id<=1642),'Hortavetica is drawn by the Horta, not a monochrome redshirt sprite');
assert.ok(!commsSprites.includes(2605));

const panels=make('ship-panels');panels.panel=()=>assert.fail('Original instruments do not use a generic title frame');
for(const display of ['Chronometer','Coolant Temp.','Eng. Panel','Food Disp.','Intercom','M-5 Computer','Shuttle Panel',"Spock's Screen"]){panels.el.settings.display=display;panels.ship_panels(ctx,.1);}
const panelImages=[];panels.draw=(_g,id)=>panelImages.push(id);
const m5Frame=read('tools/startrek-panels-m5.json').frames.find(frame=>frame.differentPixels===0);
panels.m5State={...panels.m5Create(),lights:m5Frame.lights,flip:[m5Frame.flipX,m5Frame.flipY],blue:m5Frame.blue,next:Infinity};
panels.lastPanelSound=panels.index+':5';log.length=0;
panels.el.settings.display='M-5 Computer';panels.ship_panels(ctx,.1);
const m5Bank=`m5-sphere-${m5Frame.flipX}${m5Frame.flipY}${m5Frame.blue}`;
assert.ok(log.some(([method,image,x,y])=>method==='drawImage'&&image===panels.images.m5&&x===0&&y===0),'M-5 draws its qualified native hardware');
assert.ok(log.some(([method,image,x,y])=>method==='drawImage'&&image===panels.images[m5Bank]&&x===40&&y===25),'The exact native pose selects the original3600 sphere mirror/palette bank');
panelImages.length=0;panels.el.settings.display='Food Disp.';panels.ship_panels(ctx,.1);
assert.ok(panelImages.includes(3601),'Food dispenser props use resource3600/frame1, not the M-5 sphere');
console.log('ok — original-reference arrivals, bounded horizontal tubes, title placement, separate cameras, transmission actors and instrument framing');
