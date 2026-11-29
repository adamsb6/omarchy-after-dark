import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),native=JSON.parse(readFileSync(new URL('tools/data/spock-device-palette.json',root))),profile=sim.spockPaletteCreate(native),grid=Buffer.from(native.burnGrid.indicesHex,'hex');
assert.equal(createHash('sha256').update(grid).digest('hex'),'a9f79a3aa0ad31add1dbfb553c65351b5751424378426b8391a5c6be306e0e85');
let p=0;
for(let r=0;r<59;r++)for(let g=0;g<32;g++)for(let b=0;b<40;b++)assert.equal(sim.spockPaletteIndex(profile,[r<<8,g<<8,b<<8]),grid[p++],`Native burn grid ${r},${g},${b}`);
for(const [key,index]of Object.entries(native.sourceColorMap)){
 const rgb=key.split(',').map(value=>Number(value)<<8);assert.equal(sim.spockPaletteIndex(profile,rgb),index,key);
 assert.deepEqual(Array.from(sim.spockPaletteQuantize(profile,rgb)),native.canonical[index],key+' canonical RGB16');
 assert.equal(sim.spockPaletteIndex(profile,rgb.map(value=>value|255)),index,'ColorToIndex discards each WORD low byte');
}
assert.notDeepEqual(native.canonical[1],native.devicePalette[1].map(value=>value<<8),'Reserved canonical and physical indices must remain separate');
const screen=sim.spockRasterSurface(1,1,profile.paletteId,23);screen.pen=0;screen.mode=6;
sim.spockRasterFill(screen,[0,0,1,1]);assert.equal(screen.indices[0],232);assert.deepEqual(Array.from(sim.spockRasterRgba(screen,profile).slice(0,3)),[0,0,0]);
sim.spockRasterFill(screen,[0,0,1,1]);assert.equal(screen.indices[0],23,'A displayed duplicate black must retain its actual device index through a second inversion');
assert.throws(()=>sim.spockPaletteIndex(profile,[-1,0,0]),/WORD/);
console.log(`ok — ${grid.length} directly measured native burn colors, ${Object.keys(native.sourceColorMap).length} explicit source RGB colors, canonical RGB16 and persistent duplicate-black indices`);
