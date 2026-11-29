import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});const sim=new window.AfterDarkStarTrek({});sim.data=read('all/art/startrek/spock/index.json');
const proof=read('tests/fixtures/spock-graphics-layout-source.json'),data=sim.data.spockSource.graphics,scene=sim.spockSceneCreate(640,480,1,{bankAlignment:false}),clean=value=>JSON.parse(JSON.stringify(value));
assert.deepEqual(data.backgroundMaximum,Array.from(scene.backgroundMaximum));assert.deepEqual(data.canvases,{scratch:[0,0,88,123],white:[0,0,88,123],snapshot:[0,0,88,123]});
for(const entry of proof.constructors){
 if(entry.kind==='sprite-init')assert.deepEqual(data.sprites[entry.sprite],entry);if(entry.kind==='add')assert.equal(entry.previous,0,'Every original prop inserts at forward list head');
}
assert.deepEqual(data.dispatch,proof.dispatch);for(const slots of Object.values(data.dispatch))assert.deepEqual(slots['16'],{module:'AD_MOD',segment:51,offset:0xe01});
assert.deepEqual(data.dispatch.nomad['8'],{module:'SPOCK',segment:4,offset:0x344c});assert.deepEqual(data.dispatch.nomad['12'],{module:'AD_MOD',segment:51,offset:0xd0f});
assert.deepEqual(data.orders,proof.orders);assert.deepEqual(data.orders.at(-1).output.paint,['figure','flower','poof']);
const flags=['resize','image','move','selected','hidden','restore'];
for(const{input,output}of proof.storage){
 const sprite={rect:output.added.rect.slice(),next:output.added.rect.slice(),size:output.added.savedRect.slice(2),saved:!!input.restore};flags.forEach((key,i)=>sprite[key]=output.added.flags[i]);
 const bg={sprites:[sprite],maximum:[300,300],pending:0,restore:1};sim.tholianBackgroundSprite(bg,0,'moveTo',input.move);
 assert.deepEqual(clean(flags.map(key=>sprite[key])),output.moved.flags,JSON.stringify(input));
 if(input.sprite==='figure'&&input.restore){assert.deepEqual(Array.from(scene.spriteRect),output.initial.rect);assert.deepEqual(Array.from(scene.savedRect),output.initial.savedRect);assert.deepEqual(Array.from(scene.figureCapacity),output.initial.capacity.slice(2));}
}
console.log(`ok — ${proof.constructors.length} original sprite/canvas constructor records,${proof.storage.length} actual saved-storage/move profiles,5 source paint orders and six relocation-qualified draw vtables`);
