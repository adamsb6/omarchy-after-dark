import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),plain=value=>JSON.parse(JSON.stringify(value));
const geometry=JSON.parse(readFileSync(new URL('tests/fixtures/tholian-ship-source.json',root)));
for(const expected of geometry.presets){
 const actual=plain(sim.tholianShipGeometry(expected.large));assert.deepEqual(actual,Object.fromEntries(Object.entries(expected).filter(([key])=>key!=='large')));
}
for(const row of geometry.initialRects){const ship=sim.tholianShipCreate(row.large,row.mode);assert.deepEqual(plain(sim.tholianShipInitialRect(ship,row.viewport)),row.rect,'Original5:0b03 initial positions and right-side one-pixel offset');}
const returning=new Set([0xbd1,0xc64,0xd72,0x18ca,0x1979,0x1a28,0x1c49]);
for(const row of geometry.states){
 const ship=sim.tholianShipCreate(row.large,row.mode);
 //The oracle supplies controlled geometric fields independently of art data.
 Object.assign(ship,{width:row.width,height:row.height,squareRect:[0,0,46,46],flatRect:[0,0,62,22],flatWidth:62,flatHeight:22,
  direction:row.extra[0]||0,rect:[row.x,row.y,row.x+62,row.y+22]});
 const actual=sim.tholianShipOperation(ship,[0,0,640,480],4,row.function,row.extra);
 assert.deepEqual(plain(ship.rect),row.rect,'Original5 geometry '+JSON.stringify(row));assert.equal(ship.mode,row.modeAfter);
 if(returning.has(row.function))assert.equal(actual,row.value,'Original5 continuation predicate');
}
const fields=['phase','direction','counter','rowFill','diag','large','inactive','mode'];
const fixture=JSON.parse(readFileSync(new URL('tests/fixtures/tholian-controller-source.json',root)));
for(const row of fixture.cases){
 const p=row.input,state={maximumRows:6,rowCount:p.rowCount,ships:[sim.tholianShipCreate(false,0),sim.tholianShipCreate(false,1)]};
 state.ships.forEach((ship,i)=>Object.assign(ship,{phase:100,inactive:p.otherInactive,diag:i}));
 Object.assign(state.ships[p.ship],{phase:p.phase,counter:p.counter,rowFill:p.rowFill,diag:p.diag,inactive:1});
 const calls=[],events=[],callbacks={
  operation:(helper,ship,args)=>{calls.push({helper,ship,args:plain(args),state:fields.map(k=>state.ships[ship][k])});return p.helperResult;},
  validate:()=>calls.push({kind:'validate'}),
  play:sound=>{calls.push({kind:'play',sound});events.push({kind:'play',sound});},
  warp:()=>{calls.push({kind:'play',sound:1001},{kind:'reorder'});events.push({kind:'play',sound:1001},{kind:'reorder'});},
 };
 sim.tholianShipPhase(state,0,callbacks);sim.tholianShipPhase(state,1,callbacks);
 const label=JSON.stringify(p);assert.deepEqual(state.ships.map(s=>fields.map(k=>s[k])),row.ships,label);
 assert.equal(state.rowCount,row.rowCount,label);assert.deepEqual(calls,row.calls,label);assert.deepEqual(events,row.events,label);
}
console.log(`ok — ${geometry.states.length} original5 ship geometry states,12 initial placements,2 actual size presets and${fixture.cases.length} original2 phase/guard/callback cases`);
const timing=JSON.parse(readFileSync(new URL('tests/fixtures/tholian-timing-source.json',root)));
for(const row of timing.timers){
 const state={random:{seed:1992}};sim.tholianDirectorResetTimers(state,row.now);
 assert.deepEqual({now:row.now,maximumRows:state.maximumRows,refresh:+state.refresh,random:state.random.seed,
  ...Object.fromEntries(['nextShip','nextBlink','nextEnterprise','nextPalette'].map(k=>[k,state[k]]))},row,'Original2:0000 timer/reseed initialization');
}
for(const row of timing.cases){
 const p=row.input,state={random:{seed:1},slider:p.slider,refresh:p.refresh,maximumRows:6,rowCount:0,enterprise:{phase:p.phase},
  ships:[sim.tholianShipCreate(false,0),sim.tholianShipCreate(false,1)]};
 state.ships[0].phase=p.phaseA;state.ships[1].phase=p.phaseB;state.ships[1].diag=1;
 for(const [key,input]of [['nextShip','shipDue'],['nextBlink','blinkDue'],['nextEnterprise','enterpriseDue'],['nextPalette','paletteDue']])state[key]=(p.now+(p[input]?0:1))>>>0;
 const calls=[],event=kind=>()=>calls.push({kind}),callbacks={control:()=>p.control,
  speed:(ship,value)=>calls.push({kind:'speed',ship,value}),invalidate:ship=>calls.push({kind:'invalidate',ship}),validate:event('validate'),
  background:event('background'),stars:event('stars'),palette:event('palette'),blink:event('blink'),enterpriseDraw:event('enterpriseDraw'),
  enterpriseMove:(large,due)=>calls.push({kind:'enterpriseMove',large,due}),enterpriseDeadline:now=>{calls.push({kind:'enterpriseDeadline'});return(now+150)>>>0;},
  removeEnterprise:event('removeEnterprise'),departure:()=>{calls.push({kind:'departure'});return 0;},reset:event('reset'),
  operation:(helper,ship,args)=>{calls.push({helper,ship,args:plain(args),state:fields.map(k=>state.ships[ship][k])});return 1;},
  play:()=>assert.fail('Unexpected phase audio'),warp:()=>assert.fail('Unexpected warp'),
 };
 sim.tholianDirectorTick(state,p.now,callbacks);
 const actual={phase:state.enterprise.phase,slider:state.slider,refresh:+state.refresh,
  ...Object.fromEntries(['nextShip','nextBlink','nextEnterprise','nextPalette'].map(k=>[k,state[k]]))};
 const expected=Object.fromEntries(Object.keys(actual).map(k=>[k,row[k]]));
 assert.deepEqual(actual,expected,JSON.stringify(p));assert.deepEqual(calls,row.calls,JSON.stringify(p));
}
console.log(`ok — ${timing.cases.length} original2 master timing/ordering cases and${timing.timers.length} timer/reseed boundaries`);
const initialize=JSON.parse(readFileSync(new URL('tests/fixtures/tholian-initialize-source.json',root)));
const snapshot=state=>plain({ships:state.ships.map(ship=>Object.fromEntries([...fields,'rect'].map(key=>[key,typeof ship[key]==='boolean'?+ship[key]:ship[key]]))),
 enterprise:{phase:state.enterprise.phase,directions:state.enterprise.directions,rect:state.enterprise.rect},cache:state.cache,protected:state.protected,
 maximumRows:state.maximumRows,rowCount:state.rowCount,slider:state.slider,refresh:+state.refresh,random:state.random.seed,order:state.order,
 ...Object.fromEntries(['nextShip','nextBlink','nextEnterprise','nextPalette'].map(key=>[key,state[key]]))});
for(const row of initialize.cases){
 const state=sim.tholianDirectorCreate(row.seed,row.viewport);assert.deepEqual(snapshot(state),row.initial,'Original2 constructor '+row.seed+'/'+row.viewport);
 state.ships.forEach((ship,i)=>Object.assign(ship,{phase:100,direction:1-i,counter:i===0?43:10,rowFill:i}));state.enterprise.phase=3;state.rowCount=7;state.order=state.order.filter(i=>i!==2);
 sim.tholianDirectorReset(state,row.resetNow);assert.deepEqual(snapshot(state),row.reset,'Original2 reset '+row.seed+'/'+row.viewport);
}
console.log(`ok — ${initialize.cases.length} original2 constructor/reset profiles preserve RNG order, viewport placement and retained per-ship fields`);
