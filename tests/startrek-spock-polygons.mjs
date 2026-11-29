import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url);
const window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});
const proof=JSON.parse(readFileSync(new URL('tools/data/spock-phaser-polygons.json',root)));
let pixels=0;
for(const frame of proof.frames){
  const native=Buffer.from(frame.inkHex,'hex');
  const surface=sim.spockRasterSurface(frame.width,frame.height,'native-polygon-coverage',0);
  surface.pen=1;
  sim.spockRasterPolygon(surface,frame.points);
  assert.deepEqual(Array.from(surface.indices),Array.from(native),`native shape${frame.shape}/mirror${frame.mirror}`);
  const clipped=sim.spockRasterSurface(frame.width,frame.height,'native-polygon-coverage',0);
  clipped.pen=1;clipped.clip=[7,3,frame.width-5,frame.height-2];
  sim.spockRasterPolygon(clipped,frame.points);
  assert.deepEqual(Array.from(clipped.indices),Array.from(native,(value,p)=>{
    const x=p%frame.width,y=Math.floor(p/frame.width);
    return x>=7&&x<frame.width-5&&y>=3&&y<frame.height-2?value:0;
  }),'clipping preserves the original polygon edge phase');
  pixels+=native.length;
}
assert.equal(pixels,17384);
console.log(`ok — ${pixels} native WINDING/NULL_PEN phaser polygon pixels, both shapes/mirrors and clipped edge phase`);
