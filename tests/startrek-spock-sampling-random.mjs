import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import vm from 'node:vm';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({});
const data=JSON.parse(gunzipSync(readFileSync(new URL('tools/data/spock-sampling-random.json.gz',root))));
const padded=JSON.parse(readFileSync(new URL('tools/data/spock-padded-cache-sampling.json',root)));
const nomad=JSON.parse(readFileSync(new URL('tools/data/spock-nomad-cache-sampling.json',root)));
const runtime=JSON.parse(readFileSync(new URL('all/art/startrek/spock/index.json',root))).spockSource.raster;
let pixels=0;
for(let actor=0;actor<5;actor++){
  const color=data.rows.find(row=>row.actor===actor&&row.mask===0&&row.stage===0);
  const mono=data.rows.find(row=>row.actor===actor&&row.mask===1&&row.stage===0);
  const source={width:color.width,height:color.height,paletteId:'native-random-pattern',
    indices:Uint8Array.from(color.pixels,value=>value&255),mask:Uint8Array.from(mono.pixels,value=>value&255)};
  for(let frame=0;frame<(actor===1?8:1);frame++){
    const colorTarget=data.rows.find(row=>row.actor===actor&&row.mask===0&&row.stage===1&&row.frame===frame);
    const maskTarget=data.rows.find(row=>row.actor===actor&&row.mask===1&&row.stage===1&&row.frame===frame);
    const qualified=actor===0?{...nomad,width:26,height:104}:actor===1?padded.flower.frames[frame]:padded.horta.frames[actor-2],
      sampling=actor===0?qualified:actor===1?runtime.samplers.flower.frames[frame]:runtime.cacheSampling[String(1640+actor-2)];
    for(const key of ['width','height','color','mask'])assert.deepEqual(sampling[key],qualified[key],'Shipped sampler matches the qualified native maps');
    const actual=sim.spockRasterSample(source,sampling);
    assert.deepEqual(Array.from(actual.indices),colorTarget.pixels.map(value=>value&255),`native random color actor${actor}/frame${frame}`);
    assert.deepEqual(Array.from(actual.mask),maskTarget.pixels.map(value=>value&255),`native random mask actor${actor}/frame${frame}`);
    pixels+=colorTarget.pixels.length+maskTarget.pixels.length;
  }
}
assert.equal(pixels,51168);
console.log(`ok — ${pixels} native two-dimensional random color/mask samples through production sampler, source truth independently captured`);
