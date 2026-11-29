import assert from'node:assert/strict';import{readFileSync}from'node:fs';import vm from'node:vm';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),proof=read('tests/fixtures/spock-sprite-source.json');sim.data=read('all/art/startrek/spock/index.json');let calls=0;
for(const {input,ops,outputs}of proof.rows){
 const figure=structuredClone(input);
 for(let i=0;i<ops.length;i++){
  const op=ops[i];if(op.kind==='pose')sim.spockSpritePose(figure,op.selector,op.mirror);
  else if(op.kind==='look')sim.spockSpriteLook(figure,op.x,op.y);
  else if(op.kind==='table')sim.spockSpriteTable(figure,op.table,op.column,op.slot,op.resolve);
  else if(op.kind==='center')sim.spockSpriteCenter(figure,op.slot,op.x,op.y);else if(op.kind==='clear')sim.spockSpriteClear(figure);
  else throw new Error('Unknown source fixture operation');
  assert.deepEqual(JSON.parse(JSON.stringify({banks:figure.banks,images:figure.images,rects:figure.rects,bounds:sim.spockSpriteBounds(figure)})),outputs[i],JSON.stringify({input,op,index:i}));calls++;
 }
}
console.log(`ok — ${calls} original Spock pose/table/centering/union callbacks, ten persistent slots, independent sentinel resolution, mirrored heads and word rectangles`);
