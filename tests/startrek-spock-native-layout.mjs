import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});const sim=new window.AfterDarkStarTrek({});sim.data=read('all/art/startrek/spock/index.json');const plain=value=>JSON.parse(JSON.stringify(value)),proof=read('tests/fixtures/spock-bank-layout-source.json'),native=sim.data.spockSource.graphics.native;
assert.deepEqual(native,read('tools/data/spock-native-bank-layout.json'));assert.deepEqual(proof.sizing,{align:1,capacity:[0,0,93,123],maximum:[300,300]});
const scene=sim.spockSceneCreate(640,480,1);assert.equal(scene.bankAlignment,true);assert.equal(scene.marginX,93);assert.deepEqual(plain(scene.figureCapacity),proof.sizing.capacity.slice(2));
for(const{input,output}of proof.constructors){
 if(input.align!==1)continue;const kind=input.kind==='nomad'&&input.depth<4?'nomad-low':input.kind,profile=native.sprites[kind],event=output.events.find(e=>e[0]==='sprite-init');assert.deepEqual([profile.imageRect,profile.maskRect,profile.capacity],event.slice(1));
 const rect=output.events.find(e=>e[0]==='add')[1],testScene=sim.spockSceneCreate(640,480,1);sim.spockGraphicsCreate(testScene);const sprite=sim.spockGraphicsAdd(testScene,kind,kind,rect);
 assert.deepEqual(plain(sprite.imageRect),event[1]);assert.deepEqual(plain(sprite.capacity),event[3]);assert.deepEqual(plain(sprite.savedRect),[0,0,event[1][2]-event[1][0],event[1][3]-event[1][1]]);
}
const nominal=proof.rows.find(r=>r.input.base===3000&&r.input.quarter&&r.input.align===1&&r.input.pad===0);assert.deepEqual(nominal.output.maximum,[0,0,56,208]);assert.deepEqual(nominal.output.insets,[14,52]);assert.deepEqual(nominal.output.rects,[[0,0,26,104]]);assert.deepEqual(nominal.output.events.filter(e=>e[0]==='canvas-init').map(e=>e[1]),[[0,0,32,104],[0,0,32,104]]);
assert.deepEqual(sim.data.spockSource.nomad.composition.dimensions,[26,104]);const services={soundAvailable:false},nomadScene=sim.spockSceneCreate(640,480,1,services);nomadScene.present=1;sim.spockSceneActorCreate(nomadScene,12,0,services);assert.equal(nomadScene.actor.prop.rect[2]-nomadScene.actor.prop.rect[0],26);
const hortaState={seed:1,x:320,y:120,viewport:[0,0,640,480],bankAlignment:true},events=[],horta=sim.spockHortaCreate(hortaState,events),ctor=proof.constructors.find(r=>r.input.kind==='horta'&&r.input.align===1);assert.deepEqual(plain(horta.rect),ctor.output.events.find(e=>e[0]==='add')[1]);assert.equal(horta.rect[2]-horta.rect[0],106);
// The actual bank copies resize unequal masks to COLOR frame bounds.
for(const[id,source,target]of[[3230,[15,13],[12,13]],[3237,[11,13],[11,11]],[3258,[25,26],[25,25]],[3301,[27,55],[26,55]]]){
 const call=proof.rows.flatMap(r=>r.output.events).find(e=>e[0]==='draw'&&e[2]===id&&e[3]==='mask');assert.ok(call);assert.deepEqual(call[4],source);assert.deepEqual([call[5][2]-call[5][0],call[5][3]-call[5][1]],target);
}
const mirrored=proof.rows.find(r=>r.input.base===3200&&r.input.align===1&&r.input.pad===0&&r.input.mirror===1);assert.equal(mirrored.output.events.filter(e=>e[0]==='flip').length,20,'Every bank1 frame mirrors both color and mask');
const selection=read('tests/fixtures/spock-art-selector-source.json');for(const{input,output}of selection.rows){if(input.mono)assert.equal(output.kind,'MiCT');else if(input.depth===8){assert.equal(output.kind,'SiCT');assert.equal(output.selected.file,input.local?'SPOCK.AD':'ST_SVGA.DLL');}}
for(const{input,output}of selection.rows.filter(r=>r.input.depth===8&&!r.input.mono)){
 const frame=sim.data.spockSource.raster.frames[output.selected.id];assert.equal(frame.resourceType,output.selected.type);assert.deepEqual([frame.w,frame.h],[output.selected.width,output.selected.height]);
}
for(const[id,w,h]of[[3230,15,13],[3237,11,13],[3258,25,26],[3301,27,55]]){const frame=sim.data.spockSource.raster.frames[id];assert.deepEqual([frame.maskWidth,frame.maskHeight],[w,h],'Importer must retain complete unequal mask DIB');}
console.log(`ok — ${selection.rows.length} original art selectors,${proof.rows.length} actual3 bank layouts,${proof.constructors.length} nested prop constructors, native sizing93×123/Nomad26/Horta106, premirrors and four unequal-mask resize contracts`);
