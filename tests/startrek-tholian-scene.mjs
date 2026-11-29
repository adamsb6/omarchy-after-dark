import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),plain=value=>JSON.parse(JSON.stringify(value));
sim.data=JSON.parse(readFileSync(new URL('all/art/startrek/tholian-web/index.json',root)));
sim.setting=()=> 'Medium';
const proof=JSON.parse(readFileSync(new URL('tests/fixtures/tholian-scene-source.json',root))),
 state=sim.tholianAttachGraphics(sim.tholianDirectorCreate(proof.seed,proof.viewport),true,false),
 callbacks=sim.tholianSceneCallbacks(state),hash=createHash('sha256'),plays=[],samples=new Map(proof.samples.map(row=>[row.at,row]));
sim.cue=sound=>plays.push({time:state.now,sound});
const fields=['phase','direction','counter','rowFill','diag','large','inactive','mode'];
for(let i=0;i<proof.frameCount;i++){
 const now=proof.seed+i*proof.stepMilliseconds;sim.tholianDirectorTick(state,now,callbacks);
 const row=plain({at:now,ships:state.ships.map(ship=>({...Object.fromEntries(fields.map(k=>[k,+ship[k]])),rect:ship.rect,
  mesh:[ship.mesh.x,ship.mesh.xCount,ship.mesh.diagonal,ship.mesh.diagonalCount]})),
  enterprise:{phase:state.enterprise.phase,directions:state.enterprise.directions,rect:state.enterprise.rect},
  rowCount:state.rowCount,maximumRows:state.maximumRows,palette:[state.graphics.paletteState.phase,state.graphics.paletteState.direction],random:state.random.seed});
 hash.update(JSON.stringify(row)+'\n');
 if(samples.has(now))assert.deepEqual(row,samples.get(now),'Original whole-controller state at'+now);
 if(proof.prefixSha256[String(i+1)])assert.equal(hash.copy().digest('hex'),proof.prefixSha256[String(i+1)],'Original state prefix'+(i+1));
}
assert.equal(hash.digest('hex'),proof.stateSha256,'Every executed original controller/dirty callback state');
assert.deepEqual(plays,proof.plays.map(({time,sound})=>({time,sound})),'Original ordered sound requests');
console.log(`ok — ${proof.frameCount} original Tholian whole-controller callbacks, shared RNG, mesh cursors, Enterprise, palette and cue requests`);
