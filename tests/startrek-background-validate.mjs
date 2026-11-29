import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),plain=value=>JSON.parse(JSON.stringify(value));
const fixture=JSON.parse(readFileSync(new URL('tests/fixtures/background-validate-source.json',root)));
for(const row of fixture.cases){
 const state=plain(row.input);state.pending??=1;
 for(const s of state.sprites){s.next??=s.rect.slice();s.size=[s.rect[2]-s.rect[0],s.rect[3]-s.rect[1]];
  for(const field of ['resize','image','move','selected','hidden','restore'])s[field]??=0;
 }
 for(const operation of row.input.operations??[])sim.tholianBackgroundSprite(state,operation.id,operation.kind,operation.value);
 const events=sim.tholianBackgroundValidate(state,()=>{},row.input.request),actual={events:plain(events),pending:state.pending,sprites:state.sprites.map(s=>({rect:s.rect,next:s.next,size:s.size,flags:['resize','image','move','selected','hidden','restore'].map(k=>+s[k])}))};
 assert.deepEqual(plain(actual),row.output,JSON.stringify(row.input));
}
console.log(`ok — ${fixture.cases.length} original AD_MOD47/49/51 dirty merges, two-pass commits, full/clipped dispatch and reverse list cases`);
