import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});const sim=new window.AfterDarkStarTrek({});sim.data=read('all/art/startrek/spock/index.json');const plain=value=>JSON.parse(JSON.stringify(value)),flags=['resize','image','move','selected','hidden','restore'];
const fixture=read('tests/fixtures/background-validate-source.json');
for(const row of fixture.cases){
 const bg=structuredClone(row.input);bg.pending??=1;
 bg.sprites.forEach((s,id)=>{s.id=id;s.next??=s.rect.slice();s.size=[s.rect[2]-s.rect[0],s.rect[3]-s.rect[1]];s.savedRect=[0,0,...s.size];flags.forEach(key=>s[key]??=0);});
 for(const op of row.input.operations??[])sim.tholianBackgroundSprite(bg,op.id,op.kind,op.value);
 const scene={spriteBackground:bg},callbackOrder=[],events=sim.spockGraphicsValidate(scene,{event:event=>callbackOrder.push(plain(event)),draw:event=>assert.ok([8,12].includes(event.slot),'No duplicate virtual16 drawing')},row.input.request);
 const actual={events:plain(events),pending:bg.pending,sprites:bg.sprites.map(s=>({rect:s.rect,next:s.next,size:s.size,flags:flags.map(k=>+s[k])}))};
 assert.deepEqual(plain(actual),row.output,JSON.stringify(row.input));assert.deepEqual(callbackOrder,row.output.events);
}
const storage=read('tests/fixtures/spock-graphics-layout-source.json');
for(const{input,output}of storage.storage){
 const scene={backgroundMaximum:[300,300],spriteBackground:{maximum:[300,300],restore:input.restore,pending:0,sprites:[]}},sprite=sim.spockGraphicsAdd(scene,input.sprite,{...sim.data.spockSource.graphics.sprites[input.sprite]},input.add);
 assert.deepEqual(plain({rect:sprite.rect,savedRect:sprite.savedRect,flags:flags.map(k=>sprite[k])}),{rect:output.added.rect,savedRect:output.added.savedRect,flags:output.added.flags},JSON.stringify(input));
 sim.spockGraphicsMove(scene,input.sprite,input.move);assert.deepEqual(plain(flags.map(k=>sprite[k])),output.moved.flags);
 sim.spockGraphicsValidate(scene);assert.deepEqual(plain(sprite.rect),output.committed.rect);assert.deepEqual(plain(sprite.savedRect),output.committed.savedRect);
}
for(const row of storage.orders){
 const scene=sim.spockSceneCreate(640,480,1),bg=sim.spockGraphicsCreate(scene),paint=[];
 for(const name of row.added.slice(1))sim.spockGraphicsAdd(scene,name,name,[10,10,20,20]);
 assert.deepEqual(plain(bg.sprites.map(s=>s.id)),row.output.forward);
 sim.spockGraphicsValidate(scene,{draw:({id})=>paint.push(id)});assert.deepEqual(paint,row.output.paint);
}
const copy=read('tests/fixtures/spock-saved-copy-source.json');
for(const{input,output}of copy.cases){
 const sprite={...structuredClone(input),id:'test'},copies=[];sim.spockGraphicsSavedCopy(sprite,input.slot,input.clip,command=>{const{from,to,source,target}=plain(command);copies.push({from,to,source,target,restore:sprite.restore});});
 assert.deepEqual({copies,restore:sprite.restore},output,JSON.stringify(input));
}
for(const{input,output}of copy.removals){
 const bg=structuredClone(input);bg.pending??=1;bg.sprites.forEach((s,id)=>{s.id=id;s.next??=s.rect.slice();s.size=[s.rect[2]-s.rect[0],s.rect[3]-s.rect[1]];s.savedRect=[0,0,...s.size];flags.forEach(key=>s[key]??=0);});
 const all=bg.sprites.slice(),scene={spriteBackground:bg},result=sim.spockGraphicsRemove(scene,input.request.exclude,{},input.request.drawExcluded);
 const actual={events:plain(result.events),sprites:all.map(s=>({rect:s.rect,next:s.next,size:s.size,flags:flags.map(k=>+s[k])})),pending:bg.pending,order:bg.sprites.map(s=>s.id)};
 assert.deepEqual(plain(actual),output,JSON.stringify(input));
}
// Save/draw callbacks see committed figure and updated LOGICAL saved extent,
// retaining the larger physical88×123 canvas. Remove uses old committed bounds.
{
 const scene=sim.spockSceneCreate(640,480,1),bg=sim.spockGraphicsCreate(scene);sim.spockGraphicsMove(scene,'figure',[100,120,183,223]);
 sim.spockGraphicsValidate(scene,{save:command=>{assert.deepEqual(plain(scene.spriteRect),[100,120,183,223]);assert.deepEqual(plain(scene.savedRect),[0,0,83,103]);assert.deepEqual(plain(command.target),[0,0,83,103]);}});
 assert.deepEqual(plain(bg.sprites[0].capacity),[0,0,93,123]);
 sim.spockGraphicsAdd(scene,'poof','poof',[0,0,10,10]);const sprite=bg.sprites[0];assert.deepEqual(plain(sprite.savedRect),[0,0,80,70]);
 sim.spockGraphicsMove(scene,'poof',[200,200,280,270]);const oldPending=bg.pending,removed=sim.spockGraphicsRemove(scene,'poof');
 assert.deepEqual(plain(removed.events[0]),{kind:'background',rect:[0,0,10,10]});assert.equal(bg.pending,oldPending);assert.equal(removed.sprite.restore,1);assert.deepEqual(plain(bg.sprites.map(s=>s.id)),['figure']);
}
console.log(`ok — ${fixture.cases.length} original Background states through retained Spock adapter,${storage.storage.length} storage profiles,5 layering cases,${copy.cases.length} original saved-copy boundaries and${copy.removals.length} actual RemoveSprite calls`);
