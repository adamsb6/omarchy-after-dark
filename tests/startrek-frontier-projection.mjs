// Exercise the production renderer with coordinate-encoded source textures.
// UV positions are independently checked against original code by Python.
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),data=JSON.parse(readFileSync(new URL('all/art/startrek/final-frontier/index.json',root)));
const document={createElement(){
  const canvas={width:0,height:0};let source;
  canvas.getContext=()=>({
    drawImage(image){source=image;},
    getImageData(_x,_y,w,h){
      const pixels=new Uint8ClampedArray(w*h*4);
      for(let y=0;y<h;y++)for(let x=0;x<w;x++){const i=(y*w+x)*4;pixels[i]=x&255;pixels[i+1]=x>>8;pixels[i+2]=y;pixels[i+3]=255;}
      assert.ok(source);return {width:w,height:h,data:pixels};
    },
    createImageData(w,h){return {width:w,height:h,data:new Uint8ClampedArray(w*h*4)};},
    putImageData(image){canvas.pixels=image.data;}
  });return canvas;
}};
const window={addEventListener(){},AfterDark:{define(){},desktop:()=>({}),setting:(el,key)=>el.settings[key]??null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console});
const sim=new window.AfterDarkStarTrek({settings:{...data.defaults,module:'final-frontier'}});
sim.loaded(data,Object.fromEntries(Object.entries(data.bitmaps).map(([id,b])=>[id,{width:b.w,height:b.h}])));sim.resize(640,480);
for(const crescent of [false,true])for(const spin of [0,1,127,511]){
  const kind=crescent?'crescent':'partial',projection=data.frontierProjection[kind];
  const canvas=sim.firstFrontierGlobe(crescent?2011:2010,spin,crescent);
  assert.equal(canvas.width,256);assert.equal(canvas.height,crescent?256:50);
  for(let i=0;i<projection.pixels.length;i+=3){
    const dest=projection.pixels[i]*4,rawX=(projection.pixels[i+1]+spin)%512,rawY=projection.pixels[i+2];
    const mirror=crescent&&rawY>=128,x=mirror?511-rawX:rawX,y=mirror?255-rawY:rawY;
    assert.deepEqual(Array.from(canvas.pixels.slice(dest,dest+4)),[x&255,x>>8,y,255]);
  }
  assert.equal(canvas.pixels[3],0,'Beyond the planet limb remains transparent to background stars');
  if(crescent)assert.equal(canvas.pixels[(128*256+128)*4+3],255,'The unlit planet occludes stars');
}
sim.firstFrontierEnter(3,false,()=>.75);
const rolls=[0,240,0,0];
const star=sim.firstFrontierNewStar('crescent',true,()=>rolls.shift()/32768);
assert.equal(star.x,639);assert.ok(star.velocity<0);
assert.equal(star.velocity,-(data.frontierProjection.sineQ16[32]*2+32768));
console.log('ok — Frontier original UVs, spin-column wrapping, mirrored lower texture and Q16 crescent velocity');
