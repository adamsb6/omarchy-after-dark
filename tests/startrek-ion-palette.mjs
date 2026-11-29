import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null,desktop:()=>({})}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),plain=value=>JSON.parse(JSON.stringify(value));
const fixture=JSON.parse(readFileSync(new URL('tests/fixtures/ion-palette-source.json',root)));
let colors=0;
for(const row of fixture.palettes){
  assert.deepEqual(plain(sim.ionPaletteState(row.style,row.seed,row.size)),{finalSeed:row.finalSeed,palette:row.palette},`${row.style}/${row.seed}/${row.size}`);
  colors+=row.palette.length;
}
for(const row of fixture.hsv)assert.deepEqual(plain(sim.ionHsv(...row.hsv)),row.rgb,`Original HSV ${row.hsv}`);
for(const style of ['Hologram','Fluorescence','Laser','Radiation','Random']){
  const palette=sim.ionPalette(style);assert.equal(palette.length,235);assert.deepEqual(plain(palette[0]),[0,0,0]);
  assert.ok(palette.flat().every(value=>Number.isInteger(value)&&value>=0&&value<=255));
}
console.log(`ok — ${fixture.palettes.length} original Ion Storm palettes/${colors} colors, final RNG and ${fixture.hsv.length} HSV boundary cases`);
