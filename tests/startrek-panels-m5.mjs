import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=path=>JSON.parse(readFileSync(new URL(path,root))),plain=value=>JSON.parse(JSON.stringify(value));
const data=read('all/art/startrek/ship-panels/index.json'),gold=read('tests/fixtures/panels-m5-controller.json'),native=read('tools/startrek-panels-m5.json');
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document:{},console});
const sim=new window.AfterDarkStarTrek({});sim.data=data;sim.images=Object.fromEntries(Object.keys(data.bitmaps).map(id=>[id,{id}]));
let cues=[];sim.cue=id=>cues.push(id);let count=0;
const output=state=>Object.fromEntries(Object.entries(state).filter(([key])=>key!=='asyncCapable'));
for(const profile of gold.profiles){
 const state=sim.m5Create(0,profile.seed,profile.asyncCapable);assert.deepEqual(plain(output(state)),profile.initial);assert.deepEqual(cues,profile.initialCues);
 for(const frame of profile.frames){cues=[];sim.m5Tick(state,frame.at);assert.deepEqual(plain(output(state)),frame.expected,`${profile.seed}/${profile.asyncCapable} at${frame.at}`);assert.deepEqual(cues,frame.cues);count++;}
 cues=[];
}
assert.equal(native.matched,230);assert.equal(native.mismatched,10);assert.equal(native.sphereBanks.length,8);assert.equal(native.caseObservations,236);
for(const light of native.lights)assert.deepEqual(light.edge,light.centre,'Original indicator uses identical edge/centre RGB');
const drawn=[],filled=[],commands=[],painted=[],g={drawImage:(image,...xy)=>{drawn.push([image.id,...xy]);commands.push({image:image.id,x:xy[0],y:xy[1]});},fillRect(...xy){filled.push([this.fillStyle,...xy]);commands.push({colour:this.fillStyle,rect:xy});}};
for(const frame of native.frames.filter(f=>f.differentPixels===0)){
 drawn.length=0;filled.length=0;commands.length=0;sim.drawM5(g,{lights:frame.lights,flip:[frame.flipX,frame.flipY],blue:frame.blue});
 assert.deepEqual(drawn,[['m5',0,0],[`m5-sphere-${frame.flipX}${frame.flipY}${frame.blue}`,40,25]]);
 assert.equal(filled.length,frame.lights.filter(Boolean).length);
 for(const [index,on]of frame.lights.entries())if(on){const light=data.m5Source.lights[index],[l,t,r,b]=light.rect;assert.ok(filled.some(f=>f[0]===light.colour&&f[1]===l&&f[2]===t&&f[3]===r-l&&f[4]===b-t));}
 painted.push({frame:frame.frame,expected:frame.pixelsSha256,commands:[...commands]});
}
if(process.argv.includes('--paint-native'))console.log(JSON.stringify(painted));
else console.log(`ok — ${count} original M-5 ticks/33 indicator states, async0/1, original flip/palette/audio clocks and230 native instrument poses`);
