import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),read=path=>JSON.parse(readFileSync(new URL(path,root)));
const data=read('all/art/startrek/ship-panels/index.json');
const window={addEventListener(){},AfterDark:{define(){},desktop:()=>({}),setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});sim.data=data;
const plain=value=>JSON.parse(JSON.stringify(value));
if(process.argv.includes('--paint-native')){
  const proof=read('tools/startrek-panels-food.json'),frames=[];
  sim.images=Object.fromEntries(Object.keys(data.bitmaps).map(id=>[id,{id}]));
  for(const row of proof.frames.filter(row=>row.differentPixels===0)){
    const state={doors:row.positions.map((y,i)=>[39+145*i,y,156+145*i,y+65]),contents:row.foods,lamps:row.lamps.map(v=>Number(v==='on')),
      rect:[row.pose?121+145*row.pose[0]:121,row.pose?row.pose[2]:200],frame:row.pose?.[1]??0,shadowEnd:row.pose?.[3]??0};
    let clip=null,pending=null;const stack=[],commands=[];
    const g={save:()=>stack.push(clip),restore:()=>{clip=stack.pop();},beginPath:()=>{pending=null;},rect:(...rect)=>{pending=rect;},
      clip:()=>{clip=pending;},drawImage:(image,...args)=>commands.push({image:image.id,args,clip}),
      fillRect:(...rect)=>commands.push({rect,colour:g.fillStyle,clip})};
    sim.drawFood(g,state);frames.push({frame:row.frame,expected:row.pixelsSha256,commands});
  }
  writeFileSync(1,JSON.stringify(frames));process.exit(0);
}
const fixture=read('tests/fixtures/panels-food-controller.json');let count=0,waits=0;const combinations=new Set();
for(const profile of fixture.profiles){
  const state=sim.foodCreate(0,profile.seed);
  const project=()=>Object.fromEntries(Object.keys(profile.initial).map(key=>[key,plain(state[key])]));
  assert.deepEqual(project(),profile.initial);
  for(const frame of profile.frames){
    const cues=[];sim.cue=id=>cues.push(id);
    if(frame.at>frame.requestedAt){
      const seed=state.seed;sim.foodTick(state,frame.requestedAt);
      assert.equal(state.seed,seed,'An original audio wait yields without consuming random words');waits++;
    }
    sim.foodTick(state,frame.at);
    assert.deepEqual(project(),frame.expected,`${profile.seed} at${frame.at}ms`);assert.deepEqual(cues,frame.cues);
    if(frame.foodCopies.length){
      const slot=Math.trunc((state.rect[0]-121)/145),copies=sim.foodParts(...state.contents[slot]).map(part=>{
        const [x,y,w,h]=part.source,left=39+145*slot+part.x,top=26+part.y;
        return {source:[x,y,x+w,y+h],rect:[left,top,left+w,top+h]};
      });
      assert.deepEqual(plain(copies),frame.foodCopies,'Actual original5:0116 background callback crop geometry');
      combinations.add(state.contents[slot].join(','));
    }
    count++;
  }
}
for(const row of fixture.constructors)assert.equal(row.finalSeed,row.seed,`Original ${row.kind} constructor consumes no random words before placement`);
const callbackChoices=new Set();
for(const row of fixture.foodCallbacks){
  let seed=row.seed;
  const random=()=>{seed=(Math.imul(seed,0x15a4e35)+1)>>>0;return(seed>>>16)&32767;};
  const first=1+random()%4,second=random()%5;
  const copies=sim.foodParts(first,second).map(part=>{
    const [x,y,w,h]=part.source,left=39+145*row.slot+part.x,top=26+part.y;
    return {source:[x,y,x+w,y+h],rect:[left,top,left+w,top+h]};
  });
  assert.equal(seed,row.finalSeed);
  assert.deepEqual(plain(copies),row.copies,`Original food callback seed ${row.seed}`);
  callbackChoices.add(`${first},${second}`);
}
assert.equal(callbackChoices.size,20,'All raw food-choice pairs exercise the original crop and x87 truncation');
assert.ok(waits>0);assert.ok(combinations.size>=10);
console.log(`ok — ${count} original Food Dispenser updates,ten phases,${waits} nonblocking audio waits and${combinations.size} original food choices/copy geometries; ${fixture.foodCallbacks.length} direct callbacks cover all 20 raw food pairs`);
