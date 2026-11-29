import vm from'node:vm';import{readFileSync}from'node:fs';import assert from'node:assert/strict';
const root=new URL('../',import.meta.url),read=p=>JSON.parse(readFileSync(new URL(p,root))),data=read('all/art/startrek/space/index.json'),fixture=read('tests/fixtures/space-borg-source.json');
const window={addEventListener(){},AfterDark:{define(){},setting:(e,k)=>e.settings?.[k]??null,desktop:()=>({})}};
const document={createElement:()=>({getContext:()=>new Proxy({},{get:()=>()=>{}})})};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,document,console});
const sim=new window.AfterDarkStarTrek({settings:{module:'space'}});sim.loaded(data,{});sim.resize(640,480);
assert.deepEqual(data.spaceSource.ships.sourceHashes,fixture.sourceHashes);
const vector=(s,random)=>{const sizes=data.spaceSource.ships.definitions[8].frames.map(f=>f.size),[w,h]=sizes[s.borgPhase],top=[0,54,109][s.borgPhase];
 return[random.seed,s.active,s.borgPhase,s.deadline,s.vx,s.vy,...s.rect,...(s.deadline?[0,top,w,top+h]:[0,0,0,0])];};
let updates=0,spawns=0;
for(const profile of fixture.profiles){const s=sim.spaceShipCreate(8),random={seed:profile.initial[0]};let admission=0;
 assert.deepEqual(vector(s,random),profile.initial);assert.deepEqual(data.spaceSource.ships.borgJitter.flat(),profile.jitter);
 for(const[at,spawnActive,...expected]of profile.rows){
  if(spawnActive!==null){sim.spaceShipSpawn(random,s,at,...profile.viewport,()=>++admission>profile.reject);assert.equal(s.active,spawnActive);spawns++;}
  sim.spaceShipTick(s,at,...profile.viewport);assert.deepEqual(vector(s,random),expected,`${profile.seed}/${profile.viewport}/${profile.reject}/${at}`);updates++;
 }
}
// The empty initial Sprite rectangle must not reveal the first cube before
// the first original Time selects an image rectangle.
const painted=[],g=new Proxy({drawImage:(image,...args)=>painted.push([image,...args])},{get:(o,k)=>o[k]??(()=>{})});
sim.indexedCanvasRop=(g,source,x,y)=>painted.push([source,x,y]);
const ship=sim.spaceShipCreate(8);Object.assign(ship,{active:1,rect:[0,100,0,100]});sim.spaceShipPaint(g,ship,{seed:0},0);assert.equal(painted.length,0);
for(let phase=0;phase<3;phase++){ship.borgPhase=phase;ship.rect=[20,30,80,84];sim.spaceShipPaint(g,ship,{seed:0},0);
 assert.equal(painted.at(-1)[0],sim.spaceBorgRaster(ship));assert.deepEqual(painted.at(-1).slice(1),[20,30]);}
console.log(`ok —${fixture.profiles.length} original Borg profiles,${updates} updates,${spawns} admissions; retained phase/empty initial Sprite and exact source artwork selection`);
