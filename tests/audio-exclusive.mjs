import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const pending=new Map(),created=[],played=[],decoded=[],listeners={};
const ids=['1800','1803','1902','legacy'];
class Context {
 currentTime=0;destination={};
 createGain(){return {gain:{},connect(){}};}
 async resume(){}
 decodeAudioData(bytes){const id=ids[new Uint8Array(bytes)[0]];decoded.push(id);return new Promise(resolve=>pending.set(id,()=>resolve({id,length:100,numberOfChannels:1,duration:.1})));}
 createBufferSource(){const voice={connect(){},disconnect(){},start(){played.push(this.buffer.id);this.played=true;},stop(){this.stopped=true;}};created.push(voice);return voice;}
}
const window={AudioContext:Context,addEventListener:(k,v)=>listeners[k]=v};
const document={baseURI:'afterdark://bundle/all/star-trek-brain-cells.html?sound=yes',hidden:false,addEventListener:(k,v)=>listeners[k]=v};
vm.runInNewContext(readFileSync(new URL('../desktop/audio.js',import.meta.url),'utf8'),{window,document,URL,location:new URL(document.baseURI),console,
 fetch:async url=>({ok:true,arrayBuffer:async()=>Uint8Array.from([ids.indexOf(new URL(url).pathname.split('/').at(-1).split('.')[0])]).buffer})});
const bus=window.AfterDarkAudio,manifest={moduleId:'star-trek-brain-cells',cues:Object.fromEntries(ids.map(id=>[id,{src:'../audio/'+id+'.ogg',duration:.1}]))};
const exclusive={channel:'star-trek:brain-cells',exclusive:true,cooldown:0};
const drain=()=>new Promise(resolve=>setImmediate(resolve));
async function finish(id){await drain();assert.ok(pending.has(id),'Expected pending decoder '+id);pending.get(id)();pending.delete(id);await drain();}
bus.register(manifest);bus.configure({enabled:true,muted:false,volume:.5});
const ambient=bus.effect('1800',exclusive);await drain();
const arrival=bus.effect('1803',exclusive);await drain();
await finish('1800');assert.equal(await ambient,false,'An obsolete ambient decode cannot play after arrival request');assert.deepEqual(played,[]);
await finish('1803');assert.equal(await arrival,true);assert.deepEqual(played,['1803']);assert.equal(bus.status().active,1);
const flash=bus.effect('1902',exclusive);await drain();assert.equal(created[0].stopped,true,'An exclusive request stops the active original sound channel');
const replacement=bus.effect('1800',exclusive);assert.equal(await replacement,true);await finish('1902');assert.equal(await flash,false,'A superseded purge decode cannot restart the old sound');
assert.deepEqual(played,['1803','1800']);assert.equal(bus.status().active,1);
// General After Dark effects keep their existing overlap behavior.
assert.equal(await bus.effect('1803',{cooldown:0}),true);const ordinary=created.at(-1);
assert.equal(await bus.effect('1803',exclusive),true);assert.notEqual(ordinary.stopped,true,'Unrelated effects are outside the Star Trek channel');assert.equal(bus.status().active,2);
const first=created.at(-1);assert.equal(await bus.effect('1803',exclusive),true);assert.equal(first.stopped,true,'Repeated same-ID original cues restart without the generic collision throttle');
const current=created.at(-1);assert.equal(await bus.effect('missing',exclusive),false);assert.notEqual(current.stopped,true,'Invalid cue requests do not clear the channel');
// A second named channel owns its own active and pending voices.
const other={channel:'unrelated-module',exclusive:true,cooldown:0};assert.equal(await bus.effect('1800',other),true);const otherVoice=created.at(-1);
assert.equal(await bus.effect('1803',exclusive),true);assert.notEqual(otherVoice.stopped,true);
// A host stop/mute cancels every pending channel, including the same version
// number reused after register(). Global ownership still wins over channels.
bus.register(manifest);const old=bus.effect('1800',exclusive);await drain();const oldResolve=pending.get('1800');
bus.register(manifest);const next=bus.effect('1800',exclusive);await drain();const nextResolve=pending.get('1800');
oldResolve();await drain();assert.equal(await old,false);nextResolve();assert.equal(await next,true);
// Brain's original frame can request ambient then arrival synchronously. Only
// the final cue should even begin loading when the earlier request is stale.
bus.register(manifest);const decodeCount=decoded.length;
const sameFrameAmbient=bus.effect('1800',exclusive),sameFrameArrival=bus.effect('1803',exclusive);
await drain();assert.deepEqual(decoded.slice(decodeCount),['1803']);await finish('1803');
assert.equal(await sameFrameAmbient,false);assert.equal(await sameFrameArrival,true);assert.equal(bus.status().active,1);
bus.register(manifest);const repeatedOld=bus.effect('1800',exclusive);await drain();const repeatedNew=bus.effect('1800',exclusive);await drain();
await finish('1800');assert.equal(await repeatedOld,false);assert.equal(await repeatedNew,true,'Same-ID requests sharing a pending decoded buffer start only the newest voice');assert.equal(bus.status().active,1);
bus.register(manifest);const muted=bus.effect('1902',exclusive);await drain();bus.configure({enabled:true,muted:true,volume:.5});await finish('1902');assert.equal(await muted,false);assert.equal(bus.status().active,0);
// A source controller's explicit Stop also cancels a decoder that has not
// created a voice yet; it must leave unrelated channels alone.
bus.configure({enabled:true,muted:false,volume:.5});bus.register(manifest);
const stoppedDecode=bus.effect('1800',exclusive);await drain();bus.stopChannel(exclusive.channel);
await finish('1800');assert.equal(await stoppedDecode,false);assert.equal(bus.status().active,0);
const retainedRequest=bus.effect('1803',other);await finish('1803');assert.equal(await retainedRequest,true);const retained=created.at(-1);
assert.equal(await bus.effect('1800',exclusive),true);const stoppedVoice=created.at(-1);
bus.stopChannel(exclusive.channel);assert.equal(stoppedVoice.stopped,true);assert.notEqual(retained.stopped,true);
// Exercise the production Star Trek cue bridge, not only the generic API.
const trek=readFileSync(new URL('../all/modules/startrek.js',import.meta.url),'utf8');
const calls=[],trekWindow={addEventListener(){},AfterDark:{define(){},setting:()=> 'brain-cells'},AfterDarkAudio:{effect:(id,options)=>calls.push({id,options})}};
vm.runInNewContext(trek,{window:trekWindow,document:{},console});const trekSim=new trekWindow.AfterDarkStarTrek({});trekSim.cue(1803);trekSim.cue(1902,{cooldown:2});
assert.deepEqual(JSON.parse(JSON.stringify(calls)),[{id:'1803',options:{cooldown:0,channel:'star-trek:brain-cells',exclusive:true}},{id:'1902',options:{cooldown:2,channel:'star-trek:brain-cells',exclusive:true}}]);
console.log('ok — original exclusive channel, cross-ID/same-ID interruption, pending decode cancellation, legacy overlap, named-channel isolation, register ownership, mute and Trek bridge');
