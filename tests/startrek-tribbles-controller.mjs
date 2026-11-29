import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),plain=value=>JSON.parse(JSON.stringify(value)),word=n=>n&65535;
const actorWords=a=>{const out=[],wide=x=>out.push(word(x),word(x>>>16));wide(a.deadline);wide(a.secondary);
 out.push(...[a.vx,a.vy,a.phase,a.maxDrop,a.sw,a.sh,...a.saved,a.paused,a.isChild,a.canBreed,a.willBreed,a.remaining,a.pulse].map(word),0,a.child?0x8000+(a.child-1)*0x10:0,a.frame,0,0,0,0);return out;};
const snapshot=w=>{const k=w.klingon,wide=x=>[word(x),word(x>>>16)];return plain({seed:w.seed,minimum:w.minimum,heights:w.heights.slice(),order:w.order.slice(),actors:w.actors.map(a=>({words:actorWords(a),rect:a.rect.slice(),frame:a.image.slice()})),klingon:{words:[k.phase,...wide(k.deadline),...wide(k.repeat),...wide(k.min),...wide(k.max),k.lane,...k.position.map(word),word(k.count)],rect:k.rect.slice(),frame:k.image.slice()},nextAmbient:w.nextAmbient,choice:w.choice,pauseLatch:w.pauseLatch,active:w.active,clear:w.clear});};
const proofs=JSON.parse(readFileSync(new URL('tests/fixtures/tribbles-controller-source.json',root))).profiles;
let count=0;
for(const proof of proofs){
 const state=sim.tribblesCreate(proof),hash=createHash('sha256'),events=createHash('sha256'),samples=new Map(proof.samples.map(row=>[row.now,row]));
 assert.deepEqual(snapshot(state),proof.initial,'Original7 initial actors, reset and RNG');
 for(let frame=0;frame<proof.frameCount;frame++){
  const now=frame*proof.stepMilliseconds;sim.tribblesTick(state,now);const row=snapshot(state),event=plain(state.events);
  hash.update(JSON.stringify(row)+'\n');events.update(JSON.stringify(event)+'\n');
  if(samples.has(now)){assert.deepEqual(row,samples.get(now).state,`Original state at${now}`);assert.deepEqual(event,samples.get(now).events,`Original callbacks at${now}`);}
  const prefix=proof.prefixSha256[String(frame+1)];if(prefix){assert.equal(hash.copy().digest('hex'),prefix.state);assert.equal(events.copy().digest('hex'),prefix.events);}
 }
 assert.equal(hash.digest('hex'),proof.stateSha256,'Every original actor/height/list/RNG state');
 assert.equal(events.digest('hex'),proof.eventsSha256,'Every ordered original add/remove/keep/sound callback');count+=proof.frameCount;
 if(proof.reproduce===0)assert.ok(proof.clearCount>0,'Never still drops enough adults to fill and clear the original pile');
}
console.log(`ok — ${count} original Tribbles callbacks, height field, child births, Klingon, shared RNG and sound arbitration`);
