/** Star Trek Edition (Windows, 1992): original bitmap, text and sound resources.
 * Behaviour and scene layout are reconstructed in JavaScript; the Windows code
 * is never loaded. See docs/star-trek.md for the per-module fidelity notes. */
(function () {
  'use strict';
  const AD = window.AfterDark;
  const rand = (a,b) => a + Math.random()*(b-a);
  const pick = values => values[Math.floor(Math.random()*values.length)];
  const clamp = (n,a,b) => Math.max(a,Math.min(b,n));
  function seconds(value, fallback=30) {
    value=String(value||'').toLowerCase();
    if (value==='never') return Infinity;
    if (value==='none' || value==='minimal') return 0;
    const matches=Array.from(value.matchAll(/(\d+)\s*(sec(?:onds?)?|min(?:utes?)?|hr|hours?)?/g));
    if (!matches.length) return fallback;
    const unit=matches.at(-1)[2]||'sec';
    const values=matches.map(m=>Number(m[1])*(String(m[2]||unit).startsWith('min')?60:/hr|hour/.test(m[2]||unit)?3600:1));
    return values.length>1 ? rand(values[0],values[1]) : values[0];
  }
  function shuffled(values) {
    const out=values.slice();
    for(let i=out.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[out[i],out[j]]=[out[j],out[i]];}
    return out;
  }
  // Literal THOLIAN5 motion and THOLIAN2 phase transitions. No per-frame RNG.
  // Source/raster qualifications live in docs/star-trek-tholian-controller.md.
  const tholianShipMath=(()=>{
    const wrap=n=>n<<16>>16,half=n=>Math.trunc(n/2),offset=(r,x,y)=>r.map((v,i)=>wrap(v+(i%2?y:x)));
    function select(s,mode){s.mode=mode;if(mode<=1)s.horizontalFlip=mode;}
    function move(s,x,y){s.rect=offset(s.rect,x,y);}
    function horizontal(s,viewport,speed){
     if(s.mode===0){move(s,speed,0);return +(s.rect[0]<viewport[2]);}
     if(s.mode===1){move(s,-speed,0);return +(s.rect[2]>viewport[0]);}
     return 0;
    }
    function vertical(s,viewport,positive){
     if(s.mode>1)return 0;
     const step=positive?s.width:-s.width,dy=s.large?step:half(step),r=offset(s.rect,0,dy);
     if(r[3]<=viewport[1]||r[1]>=viewport[3])return 0;
     select(s,1-s.mode);s.rect=r;return 1;
    }
    function toMiddle(s,viewport,speed){
     const middle=viewport[0]+half(viewport[2]-viewport[0]);
     if(s.mode===0){if(middle<wrap(s.rect[0]-speed)){move(s,-speed,0);return 1;}s.rect=[middle,s.rect[1],wrap(middle+s.flatWidth),s.rect[3]];return 0;}
     if(s.mode===1){if(middle>wrap(s.rect[2]+speed)){move(s,speed,0);return 1;}const left=wrap(middle-s.flatWidth);s.rect=[left,s.rect[1],wrap(left+s.flatWidth),s.rect[3]];return 0;}
     return 0;
    }
    function anchor(s,v,bottom=false){
     let r=(s.squareRect||[0,0,46,46]).slice(),x=v[0]-half(3*s.width)-(bottom?3:0),y=bottom?v[3]:v[1]-s.height;
     if(s.large){x+=bottom?37:-37;y-=17;}
     const w=v[2]-v[0],h=v[3]-v[1];if(w>h)x+=half(w-h);else if(h>w)y+=half(h-w)*(bottom?-1:1);
     return offset(r,x,y);
    }
    function startDiagonal(s,v,mode){
     select(s,mode);let r=anchor(s,v,mode>=4),n;
     if(mode===2){r=offset(r,s.width-s.height-(s.large?s.width:0),0);
      if((n=r[2]-v[0])>0)r=offset(r,-n,-n);if((n=r[3]-v[1])>0)r=offset(r,-n,-n);}
     else if(mode===4){r=offset(r,s.width-s.height,0);
      if((n=v[3]-r[1])>0)r=offset(r,-n,n);if((n=r[2]-v[0])>0)r=offset(r,-n,n);}
     else if(mode===5){r=offset(r,s.width*(s.large?-2:1),0);
      if((n=r[3]-v[1])>0)r=offset(r,n,-n);if((n=v[2]-r[0])>0)r=offset(r,n,-n);}
     else if(mode===3){r=offset(r,s.width,0);
      if((n=v[3]-r[1])>0)r=offset(r,n,n);if((n=v[2]-r[0])>0)r=offset(r,n,n);}
     s.rect=r;
    }
    function startHorizontal(s,v){select(s,0);const flat=s.flatRect||[0,0,62,22],w=flat[2]-flat[0],h=flat[3]-flat[1];let y=v[1]+half(v[3]-v[1])-half(h)-17;y-=Math.trunc((y-v[1])/(2*h))*(2*h);s.rect=offset(flat,-w,y);}
    function diagonal(s,v,speed,reverse=false){
     const step=half(speed);let result;
     if(!reverse){if(s.mode===2){move(s,step,step);result=s.rect[0]<=v[2]&&s.rect[1]<=v[3];}else{move(s,-step,-step);result=s.rect[2]>=v[0]&&s.rect[3]>=v[1];}}
     else if(s.mode===4){move(s,step,-step);result=s.rect[0]<=v[2]&&s.rect[3]>=v[1];}else{move(s,-step,step);result=s.rect[2]>=v[0]&&s.rect[1]<=v[3];}
     return +result;
    }
    function turn(s,v,reverse=false){
     const mode=s.mode,step=s.width*(s.large?2:1)*(s.direction?1:-1)*(reverse?-1:1);let n;
     if(mode===(reverse?4:2)){
      select(s,reverse?5:3);move(s,step,0);move(s,(s.height-s.width)*s.direction,0);
      if(reverse?s.direction:!s.direction){
       if((n=v[2]-s.rect[0])>0&&(reverse?s.rect[3]-v[1]:v[3]-s.rect[1])>0)move(s,n,reverse?-n:n);
      }
     }else if(mode===(reverse?5:3)){
      select(s,reverse?4:2);move(s,step,0);
      if(reverse?!s.direction:s.direction){
       if((n=s.rect[2]-v[0])>0&&(reverse?v[3]-s.rect[1]:s.rect[3]-v[1])>0)move(s,-n,reverse?n:-n);
      }
     }
     const r=s.rect;
     return reverse?+(!((r[0]>v[2]&&r[1]>v[3])||(r[2]<v[0]&&r[3]<v[1]))):+(!((r[2]<v[0]&&r[1]>v[3])||(r[0]>v[2]&&r[3]<v[1])));
    }
    return {horizontal,vertical,toMiddle,select,startDiagonal,startHorizontal,diagonal,turn};
  })();
  function tholianShipPhaseModel(state,index,helper,validate,play,warp){
   const s=state.ships[index],query=(id,args=[])=>helper(id,index,args),pause=()=>++s.counter>10;
   const finish=(id,next)=>{if(!query(id)){s.counter=0;s.phase=next;}validate();};
   switch(s.phase){
   case 0:finish(0xd72,1);break;
   case 1:s.counter++;if(index===0&&s.counter===1)play(1001);if(s.counter>43){s.phase=2;s.counter=0;}break;
   case 2:finish(0xbd1,3);break;
   case 3:if(pause()){
    s.phase=2;
    if(!query(0xc64,[index===0?1:0])){
     if(s.rowFill){if(state.maximumRows<state.rowCount++)s.rowFill=0;s.counter=0;s.phase=3;}
     else{s.counter=0;s.phase=s.diag?4:6;query(s.diag?(index?0x176d:0x1446):(index?0x16a6:0x15e9));}
    }validate();}break;
   case 4:finish(0x18ca,5);break;
   case 5:if(pause()){
    s.direction=index?1:0;
    if(query(0x1a28))s.phase=4;
    else {if(index===0||s.diag)s.counter=0;if(s.diag){s.phase=6;query(index?0x16a6:0x15e9);}else s.phase=14;}
    validate();}break;
   case 6:finish(0x1979,7);break;
   case 7:if(pause()){
    s.direction=index?0:1;
    if(query(0x1c49))s.phase=6;
    else{s.counter=0;if(s.diag)s.phase=15;else{s.phase=4;query(index?0x176d:0x1446);}}
    validate();}break;
   case 8:finish(0x1979,9);break;
   case 9:if(pause()){
    s.direction=index?0:1;
    if(query(0x1c49))s.phase=8;
    else{s.counter=0;s.phase=10;query(index?0x1446:0x176d);}validate();}break;
   case 10:finish(0x18ca,11);break;
   case 11:if(pause()){
    s.direction=index?0:1;
    if(query(0x1a28))s.phase=10;
    else{s.counter=0;s.phase=index?12:100;if(index)query(0x1818);}validate();}break;
   case 12:if(index)finish(0xbd1,13);break;
   case 13:if(index&&pause()){s.phase=12;if(!query(0xc64,[1])){s.counter=0;s.phase=100;}validate();}break;
   case 14:case 15:
    if(state.ships.every(v=>v.inactive)){
     query(0x1e57,[1]);s.phase=8;query(index?0x15e9:0x16a6);if(!index){warp();validate();}
    }else{if(index)s.phase=s.phase===14?5:7;s.inactive=1;}break;
   }
  }
  // Original TRIBBLE2/3/4 state machines. No pairwise gravity approximation.
  // The source field has1024 columns, three active adults and two child slots.
  const tribblesSource=(()=>{
    function contact(state,rect){
     const bottom=rect[3];let dx=0;
     if(bottom<state.minimum)return {value:bottom-state.minimum,dx};
     const eighth=Math.trunc((rect[2]-rect[0])/8);let left=rect[0]+eighth,right=rect[2]-eighth;
     if(left>=1024||right<0)return {value:bottom-state.floor,dx};
     left=Math.max(0,left);right=Math.min(1024,right);
     const middle=left+Math.trunc((right-left)/2),baseline=bottom-10,get=x=>x===1024?state.minimum:state.heights[x];
     let hits=0,highest=0,leftHit=false,rightHit=false;
     for(const [i,x]of [left,middle,right].entries())if(get(x)<=baseline){hits++;highest=Math.max(highest,get(x));if(i===0)leftHit=true;if(i===2)rightHit=true;}
     if(hits===3||hits===1&&(leftHit||rightHit)){
      if(hits===1)dx=leftHit?5:-5;
      return {value:baseline-highest,dx};
     }
     return {value:bottom-state.floor,dx};
    }
    function stamp(state,rect){
     const eighth=Math.trunc((rect[2]-rect[0])/8);let left=rect[0]+eighth,right=rect[2]-eighth;
     if(left>=1024||right<0)return;
     left=Math.max(0,left);right=Math.min(1024,right);
     for(let x=left;x<right;x++)if(state.heights[x]>=rect[1])state.heights[x]=rect[1];
     state.minimum=Math.min(state.minimum,rect[1]);
    }
    const frames=[[0,0,67,64],[0,0,84,56],[0,0,63,54],[0,0,49,52],[0,0,66,60]],signed=x=>(x<<16)>>16,trunc=Math.trunc;
    const rand=w=>{w.seed=(Math.imul(w.seed,0x15a4e35)+1)>>>0;return w.seed>>>16&32767;};
    const actor=(id,frame)=>({id,frame,image:frames[frame].slice(),rect:frames[frame].slice(),deadline:0,secondary:0,vx:0,vy:0,phase:id>=5?0:2,maxDrop:0,sw:0,sh:0,saved:[0,0,0,0],paused:0,isChild:id>=5?1:0,canBreed:id>0&&id<5?1:0,willBreed:0,remaining:0,pulse:0,child:0});
    const intersects=(a,b)=>a[0]<b[2]&&a[2]>b[0]&&a[1]<b[3]&&a[3]>b[1];
    function overlap(w,a){for(let i=w.order.length-1-(w.active?1:0);i>=0;i--){const b=w.order[i]===7?w.klingon:w.actors[w.order[i]];if(a.rect.every((n,j)=>n===b.rect[j]))return false;if(intersects(a.rect,b.rect))return true;}return false;}
    function layer(w,a,r){if(!w.active)return null;const id=w.order[0];if(id==null||id===w.order.at(-1))return null;const b=w.actors[id];return r[3]>=b.rect[3]?(b.willBreed===a.willBreed||b.willBreed&&!a.willBreed?id:null):!a.willBreed&&b.willBreed&&!b.isChild?id:null;}
    function remove(w,a,keep){w.events.push({kind:'remove',id:a.id,keep,rect:a.rect.slice(),frame:a.id===7?5:a.frame,image:a.image.slice()});const i=w.order.indexOf(a.id);if(i>=0)w.order.splice(i,1);}
    function pause(w,value){for(const a of [...w.actors.slice(0,3),...w.actors.slice(5)])a.paused=value;}
    function busy(w){return [...w.actors.slice(0,3),...w.actors.slice(5)].some(a=>[2,30,31,32,42,43,44].includes(a.phase));}
    function play(w,cue){w.events.push({kind:'play',cue});}
    function squish(w,now){if(w.active||now<=w.enableAt)return;play(w,1602);w.nextAmbient=(w.nextAmbient+w.durations[1602])>>>0;}
    function audio(w,now){if(w.active||now<=w.enableAt||now<=w.nextAmbient)return;if(!w.asynchronous&&busy(w)){if(now>((w.nextAmbient+10000)>>>0))pause(w,1);return;}let choice;if(w.choice===-1){choice=rand(w)%2;w.choice=1-choice;}else{choice=w.choice;w.choice=-1;}const cue=choice?1601:1600;play(w,cue);w.nextAmbient=(now+w.durations[cue])>>>0;pause(w,0);if(w.asynchronous&&rand(w)%2)w.nextAmbient=(w.nextAmbient+rand(w)%5000)>>>0;}
    function ranges(control){if(!control)return[0,0];if(control===100)return[4500,13500];const f=trunc(20/Math.max(1,trunc(control/5)));return[9000*f,54000*f];}
    const delay=w=>w.klingon.min&&w.klingon.max?w.klingon.min+rand(w)%trunc((w.klingon.max-w.klingon.min)/1000)*1000:0;
    function reset(w,now){w.heights.fill(w.floor);w.minimum=w.floor;w.active=0;[w.klingon.min,w.klingon.max]=ranges(w.klingonControl);w.klingon.deadline=(now+delay(w))>>>0;w.klingon.repeat=0;w.klingon.phase=1;for(const a of w.actors.slice(0,3)){const q=trunc(w.width/4),x=q+rand(w)%(2*q),y=-rand(w)%200;a.vx=rand(w)%40;if(rand(w)%2&&a.vx)a.vx=-a.vx;a.vy=30;a.maxDrop=0;a.remaining=0;a.child=0;a.willBreed=a.canBreed&&rand(w)%100<w.chance?1:0;a.deadline=100;a.phase=2;const r=frames[a.frame].map((n,i)=>n+(i%2?y:x));a.rect=r;const insert=layer(w,a,a.rect);w.order.splice(insert==null?0:w.order.indexOf(insert),0,a.id);w.events.push({kind:'add',id:a.id,before:insert,rect:r.slice()});}for(const a of w.actors.slice(5))a.phase=0;}
    function create(input){
     if(!input.durations)throw Error('Original Tribbles cue deadlines are required');
     const w={seed:input.seed,width:input.width??640,floor:input.height??480,heights:new Array(1024).fill(input.height??480),minimum:input.height??480,chance:input.reproduce,klingonControl:input.klingon,asynchronous:input.asynchronous,actors:[],klingon:{id:7,phase:0,deadline:0,repeat:0,min:0,max:0,lane:0,position:[0,0,0,0],count:0,image:[0,0,135,71],rect:[0,0,135,71]},events:[],order:[],pauseLatch:0,choice:-1,enableAt:((input.now??0)+500)>>>0,nextAmbient:((input.now??0)+500)>>>0,clear:input.clear??1,durations:input.durations};
     for(let i=0;i<7;i++)w.actors.push(actor(i,rand(w)%5));reset(w,input.now??0);w.events=[];return w;
    }
    function tick(actor,world,now){
     const events=[],random=()=>rand(world),moveTo=(a,r)=>{a.rect=r.map(signed);events.push({kind:'moveTo',rect:a.rect.slice()});},move=(a,dx,dy)=>{a.rect=a.rect.map((n,i)=>signed(n+(i%2?dy:dx)));events.push({kind:'move',dx,dy});},frame=(a,id)=>{a.frame=id;a.image=frames[id].slice();events.push({kind:'frame',frame:id,rect:a.image.slice()});},add=(a,r,insert)=>{a.rect=r.slice();world.order.splice(insert==null?0:world.order.indexOf(insert),0,a.id);world.events.push({kind:'add',id:a.id,before:insert??null,rect:r.slice()});};
     const spawn=a=>{
      if(a.isChild){a.phase=0;return a.rect;}
      const quarter=trunc(world.width/4),x=quarter+random()%(2*quarter),r=frames[a.frame].slice(),y=r[1]-random()%200;
      for(let i=0;i<4;i++)r[i]+=i%2?y:x;
      a.vx=random()%40;if(random()%2&&a.vx)a.vx=-a.vx;
      a.vy=30;a.maxDrop=0;a.remaining=0;a.child=0;a.willBreed=(!a.isChild&&!a.child&&a.canBreed&&random()%100<world.chance)?1:0;
      a.deadline=100;a.phase=2;return r;
     };
     const birth=(a,parent)=>{
      frame(a,parent.frame);const r=parent.rect.slice(),w=r[2]-r[0],h=r[3]-r[1];r[1]-=h+10;r[3]-=h+10;
      const divisor=random()%3+2,dx=trunc(trunc(w/divisor)/2);r[0]+=dx;r[2]-=dx;r[1]+=trunc(h/divisor);
      a.vx=random()%10+10;if(random()%2)a.vx=-a.vx;
      if(a.vx<0&&r[0]+a.vx<0||a.vx>0&&r[2]+a.vx>world.width)a.vx=-a.vx;
      a.vy=-(random()%15+1);a.maxDrop=0;let insert=world.order.at(-1);if(world.active)insert=world.order.at(-2);add(a,r,insert);moveTo(a,r);a.deadline=100;a.phase=2;
     };
     if((now>>>0)<actor.deadline)return events;
     const a=actor;
     switch(a.phase){
     case 1:
      if(a.paused||overlap(world,a))break;
      stamp(world,a.rect);remove(world,a,1);
      if(a.isChild)a.phase=0;
      else{frame(a,random()%5);const r=spawn(a);add(a,r,layer(world,a,a.rect));}
      a.deadline=0;break;
     case 2:{
      const r=contact(world,a.rect);
      if(r.value>=0){if(!r.dx){a.deadline=0;a.phase=30;}else{a.vx=r.dx;move(a,a.vx,a.vy);a.maxDrop=Math.max(a.maxDrop,a.vy);}break;}
      const next=a.rect.map((n,i)=>n+(i%2?a.vy:a.vx)),hit=contact(world,next);
      if(hit.value>0){a.vy-=hit.value;if(a.vy<0)a.vy=1;}
      move(a,a.vx,a.vy);a.maxDrop=Math.max(a.maxDrop,a.vy);
      if(a.vx<0)a.vx++;if(a.vx>0)a.vx--;a.vy=signed(a.vy+10);a.deadline=0;break;
     }
     case 30:
      if(a.maxDrop<=0){a.sw=0;a.sh=0;a.deadline=0;a.phase=33;break;}
      if(!a.isChild&&random()%100<3)squish(world,now);
      a.saved=a.rect.slice();a.sw=trunc(signed((a.rect[2]-a.rect[0])*a.maxDrop)/600);a.sh=trunc(signed((a.rect[3]-a.rect[1])*a.maxDrop)/600);
      moveTo(a,[a.rect[0]-trunc(a.sw/2),a.rect[1]+a.sh,a.rect[2]+trunc(a.sw/2),a.rect[3]]);a.deadline=(now+100)>>>0;a.phase=31;break;
     case 31:moveTo(a,[a.rect[0]+a.sw,a.rect[1]-2*a.sh,a.rect[2]-a.sw,a.rect[3]]);a.deadline=(now+100)>>>0;a.phase=32;break;
     case 32:moveTo(a,a.saved);a.deadline=0;a.phase=33;break;
     case 33:
      if(a.paused)break;
      if(a.willBreed){a.deadline=(now+random()%5000)>>>0;a.phase=40;}else{a.deadline=0;a.phase=1;}break;
     case 40:
      if(a.paused)break;
      a.remaining=world.chance/10|0;a.pulse=0;a.deadline=0;a.secondary=(now+15000)>>>0;a.phase=41;break;
     case 41:
      if(a.paused)break;
      world.child=world.actors.slice(5).find(c=>c.phase===0);a.child=world.child?world.child.id+1:0;
      if(a.child){world.child.phase=3;a.deadline=0;a.phase=42;}else if((now>>>0)>a.secondary){a.deadline=0;a.phase=1;}break;
     case 42:moveTo(a,[a.rect[0]-5,a.rect[1]-5,a.rect[2]+5,a.rect[3]]);a.deadline=(now+500)>>>0;a.phase=43;break;
     case 43:moveTo(a,[a.rect[0]+5,a.rect[1]+5,a.rect[2]-5,a.rect[3]]);a.pulse++;a.deadline=(now+200)>>>0;if(a.pulse>2){a.pulse=0;a.phase=44;}else a.phase=42;break;
     case 44:birth(world.actors[a.child-1],a);a.child=0;a.remaining--;a.deadline=0;a.phase=a.remaining>0?41:1;break;
     }
     return events;
    }

    function klingonTick(w,now){const k=w.klingon;const set=r=>{k.image=r.slice();k.rect=r.map((n,i)=>n+k.position[i%2]);};
     if(k.repeat&&now>k.repeat){play(w,1603);k.repeat=(now+w.durations[1603]+rand(w)%2000-200)>>>0;}
     if(now>k.deadline)switch(k.phase){case 1:if(!k.min&&!k.max)break;if(!w.asynchronous){if(!w.pauseLatch){pause(w,1);w.pauseLatch=1;}if(busy(w))break;}w.pauseLatch=0;k.lane=rand(w)%5+1;{const x=k.lane*trunc(w.width/6)-67;k.position=k.image.map((n,i)=>n+(i%2?20:x));k.rect=k.position.slice();const insert=w.order.at(-1);w.order.splice(insert==null?0:w.order.indexOf(insert),0,7);w.events.push({kind:'add',id:7,before:insert??null,rect:k.rect.slice()});k.count=0;set([108,0,135,71]);}if(w.asynchronous)play(w,1905);k.deadline=0;k.phase=2;break;
     case 2:{k.count++;const r=k.image.slice();r[0]=Math.max(0,r[0]-27);if(r[0]===0){k.repeat=1;k.deadline=(now+rand(w)%2000+2000)>>>0;k.phase=3;}set(r);break;}
     case 3:if(w.asynchronous)play(w,1905);k.repeat=0;k.deadline=0;k.phase=4;break;
     case 4:{const r=k.image.slice();r[0]=Math.min(r[2],r[0]+27);if(r[0]===r[2]){k.deadline=0;k.phase=5;break;}set(r);k.count--;break;}
     case 5:k.image=[0,0,135,71];remove(w,k,0);w.events.push({kind:'stop'});k.deadline=(now+delay(w))>>>0;k.phase=1;if(!w.asynchronous)pause(w,0);break;}
     w.active=+(k.phase!==1);
    }
    function sceneTick(w,now){w.events=[];for(const a of [...w.actors.slice(0,3),...w.actors.slice(5)])tick(a,w,now);if(now>w.enableAt)klingonTick(w,now);w.events.push({kind:'validate'});audio(w,now);if(w.minimum<=150){for(const a of w.actors.slice(0,3))remove(w,a,0);for(const a of w.actors.slice(5))if(a.phase!==0)remove(w,a,0);if(w.active)remove(w,w.klingon,0);w.clear=1;w.events.push({kind:'blank'});reset(w,now);w.events.push({kind:'validate'});}return w;}
    return {create,tick:sceneTick,actorTick:tick,klingonTick,contact,stamp,ranges};
  })();
  class Trek {
    constructor(el) {
      this.el=el;this.mode=AD.setting(el,'module');this.t=0;this.stateTime=0;this.frame=0;
      this.data=null;this.images={};this.tints={};this.error='';this.interactive=false;this.index=0;this.score=0;
      this.stars=Array.from({length:180},()=>({x:Math.random(),y:Math.random(),size:rand(0.4,1.8)}));
      this.people=[];this.marks=[];this.next=0;this.speech=0;this.soundIndex=0;
      window.addEventListener('keydown',event=>this.key(event));
      if(this.mode==='spock')window.addEventListener('mousemove',event=>{this.spockPointer=[event.clientX,event.clientY];});
    }
    setting(name,fallback) {return AD.setting(this.el,name) ?? this.data?.defaults?.[name] ?? fallback;}
    flag(name,fallback=false) {return !['no','off','false','0'].includes(String(this.setting(name,fallback?'yes':'no')).toLowerCase());}
    duration(name,fallback) {return seconds(this.setting(name,''),fallback);}
    cue(id,options={}) {
      // Original Windows MME sndPlaySound replaces its previous sound. Each
      // module keeps one channel, including cues still waiting for decoding.
      return window.AfterDarkAudio?.effect(String(id),{cooldown:0,...options,channel:'star-trek:'+this.mode,exclusive:true});
    }
    frames(group) {return this.data?.groups[String(group)]?.frames||[];}
    resize(w,h) {
      // Reference recordings and the original instrument dimensions use a
      // 640x360 stage. Keep sprite proportions on wide displays instead of
      // expanding the logical world to 853x480 and shrinking every instrument.
      this.nativeW=w;this.nativeH=h;this.scale=Math.min(w/640,h/360);this.w=w/this.scale;this.h=h/this.scale;
      this.desktop=AD.desktop(w,h);
      this.layer=document.createElement('canvas');this.layer.width=Math.ceil(this.w);this.layer.height=Math.ceil(this.h);
      this.people=[];this.marks=[];this.stateTime=0;
    }
    loaded(data,images) {
      this.data=data;this.images=images;
      if(this.mode==='final-exam')this.questions=Object.entries(data.strings).filter(([id,items])=>Number(id)>=2001 && items.length>=5 && items[0]).map(([,items])=>items.slice(0,5));
      this.resetQuestion();
      if(this.mode==='final-exam')this.exam={phase:'intro',at:this.t,cue:false,lamps:Array(20).fill(false),lampAt:this.t};
    }
    image(id,tint='#50d7ff') {
      id=String(id);const image=this.images[id],meta=this.data?.bitmaps[id];
      if(!image || !meta?.monochrome)return image;
      const key=id+':'+tint;
      if(!this.tints[key]) {
        const colour=/^#[0-9a-f]{6}$/i.test(tint)?Number.parseInt(tint.slice(1),16):0x50d7ff;
        const c=document.createElement('canvas');c.width=image.width;c.height=image.height;
        const g=c.getContext('2d');g.drawImage(image,0,0);const pixels=g.getImageData(0,0,c.width,c.height);
        for(let i=0;i<pixels.data.length;i+=4){const on=pixels.data[i]>128;pixels.data[i]=(colour>>16)&255;pixels.data[i+1]=(colour>>8)&255;pixels.data[i+2]=colour&255;pixels.data[i+3]=on?255:0;}
        g.putImageData(pixels,0,0);this.tints[key]=c;
      }
      return this.tints[key];
    }
    draw(g,id,x,y,opts={}) {
      const image=this.image(id,opts.tint);if(!image)return;
      const scale=opts.scale||1;
      g.save();g.globalAlpha=opts.alpha??1;g.translate(x,y);if(opts.angle)g.rotate(opts.angle);if(opts.flip)g.scale(-1,1);
      g.drawImage(image,-image.width*scale/2,-image.height*scale/2,image.width*scale,image.height*scale);g.restore();
    }
    group(g,id,frame,x,y,opts={}) {const frames=this.frames(id);if(frames.length)this.draw(g,frames[((Math.floor(frame)%frames.length)+frames.length)%frames.length],x,y,opts);}
    text(g,text,x,y,size=16,colour='#7bd6ff',align='left') {g.font=size+'px monospace';g.fillStyle=colour;g.textAlign=align;g.textBaseline='top';g.fillText(String(text),x,y);}
    technicalFont(size,bold) {
      const id=this.mode==='final-exam'&&bold?'105':bold?'102':size<=12?'100':'101';
      return this.data?.fonts?.[id];
    }
    technicalMeasure(text,size=14,bold=false,fontId=null) {
      const font=fontId===null?this.technicalFont(size,bold):this.data?.fonts?.[fontId],image=font&&this.images[font.bitmap];
      if(!image)return String(text).length*size*.6;
      let width=0;
      for(const char of String(text)) {
        const n=char.charCodeAt(0)-font.first,offset=font.offsets[n];
        width+=offset===undefined?font.space:(font.offsets[n+1]??image.width)-offset;
      }
      return width*size/image.height;
    }
    technicalText(g,text,x,y,size=14,colour='#e9b56d',align='left',bold=false,fontId=null) {
      const font=fontId===null?this.technicalFont(size,bold):this.data?.fonts?.[fontId],image=font&&this.images[font.bitmap];
      if(!image){this.text(g,text,x,y,size,colour,align);return this.technicalMeasure(text,size,bold);}
      const key='technical:'+font.bitmap+colour;
      if(!this.tints[key]) {
        const c=document.createElement('canvas');c.width=image.width;c.height=image.height;
        const ctx=c.getContext('2d');ctx.drawImage(image,0,0);ctx.globalCompositeOperation='source-in';
        ctx.fillStyle=colour;ctx.fillRect(0,0,c.width,c.height);this.tints[key]=c;
      }
      const scale=size/image.height,lines=String(text).split('\n');let maximum=0;
      for(let line=0;line<lines.length;line++) {
        const width=this.technicalMeasure(lines[line],size,bold,fontId);maximum=Math.max(maximum,width);
        g.save();g.translate(x-(align==='center'?width/2:align==='right'?width:0),y+line*(size+3));g.scale(scale,scale);
        let px=0;
        for(const char of lines[line]) {
          const n=char.charCodeAt(0)-font.first,offset=font.offsets[n];
          const advance=offset===undefined?font.space:(font.offsets[n+1]??image.width)-offset;
          if(offset!==undefined)g.drawImage(this.tints[key],offset,0,advance,image.height,px,0,advance,image.height);
          px+=advance;
        }
        g.restore();
      }
      return maximum;
    }
    wrap(g,text,x,y,width,size=15,maxLines=12,colour='#c8eaff') {
      g.font=size+'px monospace';let line='',row=0;
      for(const word of String(text).split(/\s+/)) {
        if(g.measureText(line+' '+word).width>width && line){this.text(g,line,x,y+row*size*1.5,size,colour);line=word;if(++row>=maxLines)return row*size*1.5;}
        else line+=(line?' ':'')+word;
      }
      if(row<maxLines)this.text(g,line,x,y+row*size*1.5,size,colour);
      return (row+1)*size*1.5;
    }
    starfield(g,moving=false) {
      g.fillStyle='#000';g.fillRect(0,0,this.w,this.h);
      for(const star of this.stars){g.fillStyle=star.size>1.5?'#a8c6ee':'#ddd';g.fillRect((star.x*this.w+(moving?this.t*star.size*7:0))%this.w,star.y*this.h,star.size,star.size);}
    }
    background(g,w,h) {
      const desktopModes=['brain-cells','horta','spock','tribbles','tholian-web','sounder'];
      const clear=this.flag(this.mode==='sounder'?'blank-screen':'clear-screen-first',false);
      if(desktopModes.includes(this.mode) && !clear)g.drawImage(this.desktop,0,0,w,h);
      else {g.fillStyle='#000';g.fillRect(0,0,w,h);}
    }
    resetQuestion() {
      if(!this.questions?.length)return;
      // FINAL 3:4140 shuffles a deck of all224 questions. Each is used once
      // before the next deck, rather than drawing a repeat on every reset.
      if(!this.examDeck?.length)this.examDeck=shuffled(this.questions);
      this.q=this.examDeck.pop();this.answers=shuffled(this.q.slice(1));this.answer=-1;this.outcome='';this.questionTime=0;
      this.exam={...this.exam,phase:'typing',at:this.t,line:0,chars:0,lastChar:this.t};
    }
    key(event) {
      if(!this.data)return;
      if(this.mode==='final-exam') {
        if(event.key==='NumLock' || event.key==='CapsLock') {
          this.interactive=event.getModifierState?.(event.key==='NumLock'?'NumLock':'CapsLock')??!this.interactive;
          this.score=0;this.examDeck=null;this.resetQuestion();
          this.exam.phase=this.interactive?'instructions':'intro';this.exam.at=this.t;this.exam.cue=false;
          event.preventDefault();
        } else if(this.interactive && this.exam?.phase==='instructions') {
          // The original consumes the first key to start the exam; a number
          // used here must not accidentally answer the first question too.
          this.resetQuestion();event.preventDefault();
        } else if(this.interactive && /^[1-4]$/.test(event.key) && ['typing','answering'].includes(this.exam?.phase)) {
          this.answer=Number(event.key)-1;
          // The native thread accepts an early answer while typing, then
          // finishes its text before entering the three-second selection.
          if(this.exam.phase==='answering'){this.exam.phase='selected';this.exam.at=this.t;}
          this.cue(1105);event.preventDefault();
        }
      } else if(event.key==='CapsLock') {
        if(this.mode==='spock')this.interactive=event.getModifierState?.('CapsLock')??!this.interactive;
        if(this.mode==='planetary-atlas'){this.index++;this.stateTime=0;}
        if(this.mode==='ion-storm'){this.colourOffset=(this.colourOffset||0)+37;}
        if(this.mode==='ship-panels'&&!event.repeat)this.panelsAdvance=!this.panelsAdvance;
      }
    }
    step(dt,g,w,h) {
      this.t+=dt;this.stateTime+=dt;this.frame++;
      this.background(g,w,h);
      if(this.error){this.text(g,this.error,20,30,14,'#ff8888');return;}
      if(!this.data)return;
      g.save();g.scale(this.scale,this.scale);g.imageSmoothingEnabled=false;
      const painter=this[this.mode.replaceAll('-','_')];
      if(painter)painter.call(this,g,dt);
      g.restore();
    }
    brain_cells(g,dt) {
      if(this.brainController?.layer!==this.layer){
        this.brainSeed=Math.floor(Math.random()*65536);this.brainPurge=null;
        this.brainController={layer:this.layer,active:0,lastClear:this.t,nextSound:0,lastAmbient:-1};
        this.people=Array.from({length:this.brainPopulation()},()=>{
          this.brainRandom();const right=this.brainRandom()%2,left=this.brainRandom()%2;
          return {phase:0,poseState:-1,a:0,brainVariant:left*2+right,nextTick:this.t,orientation:0};
        });
      }
      const controller=this.brainController,now=this.t;
      // BRAINCEL3:12f7..13f3 plays ambient before the cell updates at15b1.
      // A same-frame arrival1803 therefore replaces ambient on the original
      // sound channel; its random draws also follow the ambient draws.
      if(!this.brainPurge&&now>controller.nextSound){
        let choice;do{choice=this.brainRandom()%3;}while(choice===controller.lastAmbient);
        controller.lastAmbient=choice;
        controller.nextSound=now+.7+(this.brainRandom()%1000)/1000;
        this.cue(1800+choice);
      }
      const count=this.brainPopulation();
      while(this.people.length<count){
        this.brainRandom();const right=this.brainRandom()%2,left=this.brainRandom()%2;
        this.people.push({phase:0,poseState:-1,a:0,brainVariant:left*2+right,nextTick:now,orientation:0});
      }
      if(this.people.length>count){
        for(const cell of this.people.splice(count))if(cell.phase===1||cell.phase===4)controller.active--;
      }
      if(!this.brainPurge&&now-controller.lastClear>this.brainClearInterval()){
        this.brainPurge={start:now,layer:this.layer};
      }
      for(const cell of this.people){
        // Source4:1cca schedules75ms commands independently of display frames.
        for(let ticks=0;cell.nextTick<=now&&ticks<10000;ticks++){
          const at=cell.nextTick;cell.nextTick=at+.075;this.advanceBrainCell(cell,at);
        }
      }
      if(this.brainPurge){
        const purge=this.brainPurge,step=Math.floor((now-purge.start)/.05);
        purge.white=Math.min(step%20,20-step%20);
        // Source3:1746..17ac: repeat independently of the palette triangle.
        if(now>controller.nextSound){this.cue(1902);controller.nextSound=now+1.776326+(this.brainRandom()%3500)/1000;}
        if(this.people.every(cell=>cell.phase===0||cell.phase===6)&&step>0&&step%20===0){
          this.brainPurge=null;controller.lastClear=now;controller.active=0;
          for(const cell of this.people){cell.phase=0;cell.poseState=-1;cell.nextTick=now+.075;}
          this.stateTime=0;
        }
      }
      for(const cell of this.people){cell.whiten=this.brainPurge?.white??0;if(cell.poseState>=0)this.drawBrainCell(g,cell);}
    }
    brainRandom() {
      // Borland rand, original1:1305: state=state*0x015a4e35+1 (uint32).
      this.brainSeed=(Math.imul(this.brainSeed??1,0x15a4e35)+1)>>>0;
      return (this.brainSeed>>>16)&32767;
    }
    brainSliderPosition(name,fallback) {
      const raw=this.setting(name+'-percent',null);
      if(raw!==null&&Number.isFinite(Number(raw)))return clamp(Math.trunc(Number(raw)),0,100);
      const value=this.setting(name,null);
      if(value!==null&&String(value).trim()!==''&&Number.isFinite(Number(value)))return clamp(Math.trunc(Number(value)),0,100);
      const control=this.data.cellController?.sliders?.[name];
      if(!control)return fallback;
      const index=control.labels.indexOf(this.setting(name,control.labels[control.defaultLabel]));
      return control.legacyPositions[Math.max(0,index)];
    }
    brainPopulation() {
      const cap=clamp(Math.trunc(this.w*this.h/38000),1,25),percent=this.brainSliderPosition('max-cells',51);
      return Math.min(cap,Math.trunc(percent/Math.trunc(100/cap))+1);
    }
    brainClearInterval() {
      if(String(this.setting('clear-every','')).toLowerCase()==='never')return Infinity;
      return Math.max(15,this.brainSliderPosition('clear-every',14)*6);
    }
    brainTarget(cell,purge=false) {
      const r=n=>this.brainRandom()%Math.max(1,n),width=Math.trunc(this.w),height=Math.trunc(this.h);
      const insetX=28,insetY=27,flatHalf=8;
      if(purge)return {x:cell.targetX+10-r(20),y:height-flatHalf-r(flatHalf),orientation:r(3)?3:0};
      if(r(2)){
        let x=insetX+r(width-2*insetX),y=insetY+r(height-2*insetY);
        if(!r(12))x=r(2)?-85:width+85;
        return {x,y,orientation:4};
      }
      const bottom=Math.max(insetY+81,height-insetY-Math.trunc((height-2*insetY)/3));
      const orientation=r(3);
      if(orientation===0)return {x:insetX+r(width-2*insetX),y:flatHalf-1,orientation};
      return {x:orientation===1?flatHalf-1:width-flatHalf+1,y:insetY+r(bottom-insetY),orientation};
    }
    brainCommands(start,end,oldOrientation,newOrientation,rolls,purge=false,entering=false,step=30) {
      // Direct port of4:3c83..44dc. Records are consumed in reverse. Keep the
      // source's +3 curve index even when the arrival prefix has4–6 records.
      const choice=rolls[0]%4,travelPose=choice===3?4:choice;
      const prefixes=[[9,11,9,10,9,3],[12,14,12,13,12,18],[15,17,15,16,15,18],[19,21,19,20,19]];
      const prefix=newOrientation===4?[7,6,5,3,2,1].slice(0,6-choice):prefixes[newOrientation];
      const holding=newOrientation===4?[8,7]:[[10,9],[13,12],[16,15],[20,19]][newOrientation];
      const commands=prefix.map(pose=>[pose,end[0],end[1]]);
      const dx=start[0]-end[0],dy=start[1]-end[1];
      const n=Math.trunc(Math.trunc(Math.hypot(dx,dy))/(purge?step+Math.trunc(step/3):step));
      let amplitude=50+rolls[1]%50;if(purge)amplitude=Math.trunc(amplitude/4);if(rolls[2]%2)amplitude=-amplitude;
      for(let i=0;i<n;i++){
        commands.push([travelPose,end[0]+Math.trunc(i*dx/n),end[1]+Math.trunc(i*dy/n)]);
        const axis=dx*dx>dy*dy?2:1,record=commands[i+3];
        record[axis]=Math.trunc(record[axis]+amplitude*Math.sin(3*i/n));
      }
      if(!entering){
        if(oldOrientation===4){
          const departure=[[3,2,1,5,6,7],[3,2,5,6,7],[3,5,6,7],[5,6,7]][choice];
          commands.push(...departure.map(pose=>[pose,...start]));
        } else commands.push([18,...start]);
      }
      return {commands,holding};
    }
    startBrainTrip(cell,entering=false,at=this.t) {
      const controller=this.brainController;
      let start=[cell.x,cell.y];
      if(entering){
        const corner=this.brainRandom()%4;
        start=[corner===0||corner===3?-85:Math.trunc(this.w)+85,corner<2?Math.trunc(this.h)+81:-81];
      }
      let target=null;
      for(let attempt=1;attempt<50;attempt++){
        const candidate=this.brainTarget(cell,!!this.brainPurge);
        const clear=this.people.every(other=>other.phase===0||other.phase===6||Math.abs(candidate.x-other.targetX)>=85||Math.abs(candidate.y-other.targetY)>=81);
        if(clear||this.brainPurge){target=candidate;break;}
      }
      if(!target)return false;
      const rolls=Array.from({length:4},()=>this.brainRandom());
      const path=this.brainCommands(start,[target.x,target.y],cell.orientation,target.orientation,rolls,!!this.brainPurge,entering);
      cell.targetX=target.x;cell.targetY=target.y;cell.orientation=target.orientation;
      cell.commands=path.commands;cell.commandIndex=path.commands.length-1;cell.holding=path.holding;
      cell.phase=this.brainPurge?4:1;cell.poseState=-1;cell.nextTick=at+.075;controller.active++;
      return true;
    }
    advanceBrainCell(cell,at=this.t) {
      const controller=this.brainController;
      if(cell.phase===0){if(controller.active<2&&!this.brainPurge)this.startBrainTrip(cell,true,at);return;}
      if(cell.phase===1||cell.phase===4){
        if(cell.commandIndex<0){cell.phase=cell.phase===4?6:2;cell.poseState=cell.phase===6?cell.holding[1]:cell.holding[0];cell.x=cell.targetX;cell.y=cell.targetY;controller.active--;return;}
        const command=cell.commands[cell.commandIndex--];[cell.poseState,cell.x,cell.y]=command;
        if(cell.phase===1&&cell.commandIndex===0&&cell.x>0&&cell.x<this.w&&cell.y>0&&cell.y<this.h)this.cue(1803);
        return;
      }
      cell.x=cell.targetX;cell.y=cell.targetY;
      if(cell.phase===2){
        cell.poseState=cell.holding[0];cell.phase=3;cell.nextTick=at+(.3+this.brainRandom()%300/1000);
        if((this.brainRandom()%5===0||this.brainPurge)&&controller.active<2&&this.startBrainTrip(cell,false,at)){
          const command=cell.commands[cell.commandIndex--];[cell.poseState,cell.x,cell.y]=command;
        }
        return;
      }
      if(cell.phase===3){cell.poseState=cell.holding[1];cell.phase=2;cell.nextTick=at+(1+this.brainRandom()%1000/1000);}
    }
    brainCellParts(cell,state) {
      const composition=this.data.cellComposition;
      if(!composition)return [];
      if(cell.brainVariant===undefined)cell.brainVariant=Math.floor(cell.a)%4;
      const variant=cell.brainVariant,sequence=composition.variants[(variant>>1)+':'+(variant&1)];
      // The source's 17 pictures are art pieces, not 17 complete animation
      // frames. Pose timing remains separate from original part geometry.
      const pose=state??cell.poseState??7;
      return composition.poses[sequence[pose]]||[];
    }
    brainCellImage(id,white=0,w=0,h=0,flip=0) {
      id=this.data.cellStretches?.[id+':'+w+'x'+h+':'+flip]??this.data.cellBanks?.[id+':'+w+'x'+h]??String(id);
      const image=this.images[id];if(!image||!white)return image;
      this.brainFlashImages??={};const key=id+':'+white;
      if(!this.brainFlashImages[key]){
        const canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height;
        const g=canvas.getContext('2d');g.drawImage(image,0,0);
        // Preserve mask transparency and the background. Native fullscreen
        // keeps black black throughout its purge; only cell colors flash.
        const pixels=g.getImageData(0,0,canvas.width,canvas.height);
        // XColor stores16-bit components with the source byte in the high
        // byte. Truncate the integer palette ramp before converting to RGB8.
        for(let i=0;i<pixels.data.length;i+=4)for(let c=0;c<3;c++){
          const channel=pixels.data[i+c]<<8;
          pixels.data[i+c]=(channel+Math.trunc((65535-channel)*white/11))>>>8;
        }
        g.putImageData(pixels,0,0);this.brainFlashImages[key]=canvas;
      }
      return this.brainFlashImages[key];
    }
    drawBrainCell(g,cell,state) {
      g.save();g.translate(cell.x,cell.y);
      for(const [id,sx,sy,sw,sh,x,y,w,h,flip] of this.brainCellParts(cell,state)){
        const image=this.brainCellImage(id,cell.whiten,w,h,flip);if(!image)continue;
        const stretch=this.data.cellStretches?.[id+':'+w+'x'+h+':'+flip];
        const bank=stretch??this.data.cellBanks?.[id+':'+w+'x'+h],transform=stretch?0:flip;
        g.save();g.translate(x+(transform&1?w:0),y+(transform&2?h:0));g.scale(transform&1?-1:1,transform&2?-1:1);
        g.drawImage(image,bank?0:sx,bank?0:sy,bank?w:sw,bank?h:sh,0,0,w,h);g.restore();
      }
      g.restore();
    }
    tribblesCreate(options) {return tribblesSource.create(options);}
    tribblesTick(state,now) {return tribblesSource.tick(state,now);}
    tribblesHeight(state,rect) {return tribblesSource.contact(state,rect);}
    tribblesStamp(state,rect) {return tribblesSource.stamp(state,rect);}
    tribblesActorTick(actor,state,now) {return tribblesSource.actorTick(actor,state,now);}
    tribblesKlingonTick(state,now) {return tribblesSource.klingonTick(state,now);}
    tribblesControl(name,fallback) {
      const raw=this.setting(name,String(fallback)),slider=this.data.tribblesSource?.sliders[name];
      if(slider){const index=slider.labels.indexOf(String(raw));if(index>=0)return slider.legacyPositions[index];}
      const value=Number(raw);return Number.isFinite(value)?clamp(Math.round(value),0,100):fallback;
    }
    tribblesPaintActor(g,actor) {
      const image=this.image(actor.id===7?1210:1200+actor.frame),source=actor.image,rect=actor.rect;
      if(!image||rect[2]<=rect[0]||rect[3]<=rect[1]||source[2]<=source[0]||source[3]<=source[1])return;
      g.drawImage(image,source[0],source[1],source[2]-source[0],source[3]-source[1],rect[0],rect[1],rect[2]-rect[0],rect[3]-rect[1]);
    }
    tribblesSourceFrame(g,dt) {
      const source=this.data.tribblesSource;if(!source)return;
      let scene=this.tribblesScene;
      if(!scene||scene.layer!==this.layer){
        const clear=this.flag('clear-screen-first',true),seed=Math.floor(Math.random()*65536),context=this.layer.getContext('2d');
        scene=this.tribblesCreate({seed,width:Math.floor(this.w),height:Math.floor(this.h),now:0,
          reproduce:this.tribblesControl('reproduce',source.sliders.reproduce.default),klingon:this.tribblesControl('klingon',source.sliders.klingon.default),
          asynchronous:1,clear:+clear,durations:source.soundDeadlines});
        Object.assign(scene,{layer:this.layer,clock:0,accumulator:0,context});this.tribblesScene=scene;
        context.imageSmoothingEnabled=false;context.clearRect(0,0,this.w,this.h);
        if(clear){context.fillStyle='#000';context.fillRect(0,0,this.w,this.h);}
      }
      scene.accumulator+=clamp(dt,0,.25)*1000;
      // The original advances pixels per Time call. Fix its modern caller
      // cadence independently of monitor refresh, while retaining all source
      //100/200/500ms guards and separate synchronous/async sound semantics.
      while(scene.accumulator+1e-7>=50){
        scene.accumulator-=50;scene.clock=(scene.clock+50)>>>0;this.tribblesTick(scene,scene.clock);
        for(const event of scene.events){
          if(event.kind==='remove'&&event.keep)this.tribblesPaintActor(scene.context,{id:event.id,frame:event.frame,image:event.image,rect:event.rect});
          else if(event.kind==='blank'){scene.context.fillStyle='#000';scene.context.fillRect(0,0,this.w,this.h);}
          else if(event.kind==='play'&&this.flag('sound',true))this.cue(event.cue);
          else if(event.kind==='stop')window.AfterDarkAudio?.stopChannel?.('star-trek:'+this.mode);
        }
      }
      g.drawImage(scene.layer,0,0);
      // Background validates the forward DList in reverse painter order.
      for(let index=scene.order.length-1;index>=0;index--){const id=scene.order[index];this.tribblesPaintActor(g,id===7?scene.klingon:scene.actors[id]);}
    }
    tribbles(g,dt) {
      return this.tribblesSourceFrame(g,dt);
    }
    horta(g,dt) {
      const count=clamp(Number(this.setting('horta','2'))||2,1,3),layer=this.layer.getContext('2d');
      if(!this.hortaPaths || this.hortaPaths.layer!==this.layer){
        this.firstHortaSeed=Math.floor(Math.random()*65536);
        this.hortaPaths=[];this.hortaPaths.layer=this.layer;this.hortaSlots=[];
        this.hortaBabies=[];
        this.hortaSound={pending:true,after:0};
        layer.clearRect(0,0,this.w,this.h);
        const openingCount=Math.min(2,Math.floor(this.h/100)),clear=this.flag('clear-screen-first');
        // HORTA7:1a23 scatters the unchanged original1676 mineral artwork.
        const deposits=Math.max(1,Math.floor(Math.floor(this.w/194)*Math.floor(this.h/150)/2));
        for(let n=0;n<(clear?deposits:0);n++){
          const y=this.firstHortaRandom()%(Math.abs(Math.floor(this.h)-150)+1);
          const x=this.firstHortaRandom()%(Math.abs(Math.floor(this.w)-194)+1);
          this.draw(layer,1676,x+97,y+75);
        }
        //7:026a/0ac0 creates up to two opening caves, independently of the
        // Horta population. Each retains its original per-pixel walking path.
        for(let index=0;index<(clear?openingCount:0);index++){
          const opening=this.firstHortaOpening(index);
          const points=opening.path.map(([x,y])=>({x,y}));
          this.hortaSlots.push(this.hortaPaths.length);
          this.hortaPaths.push({points,path:opening.path,bounds:opening.bounds,opening:true,built:true,active:0,y:points[0].y,left:points[0].x,right:points.at(-1).x});
          for(const command of opening.commands){
            const [x,y,right,bottom]=command.rect;
            this.draw(layer,command.id,(x+right)/2,(y+bottom)/2,{flip:command.flip});
          }
        }
        const capacity=clamp(Math.floor(this.w*this.h/32000),1,20)+(clear?0:openingCount);
        for(let slot=0;slot<capacity;slot++){
          const path=this.firstHortaGeneratePath();
          if(!path){this.hortaSlots.push(null);continue;}
          const points=path.map(([x,y])=>({x,y}));
          this.hortaSlots.push(this.hortaPaths.length);
          this.hortaPaths.push({points,path,opening:false,built:false,active:0,left:points[0].x,right:points.at(-1).x});
        }
        this.hortaRetryAt=0;
      }
      //2:1201-1278 retries one unavailable slot after50ms, with two
      // candidate attempts. Previously painted caves remain intact.
      if(this.t>this.hortaRetryAt){
        this.hortaRetryAt=this.t+.05;
        const slot=this.hortaSlots.findIndex((path,index)=>index>=2 && path===null);
        if(slot>=0){
          const path=this.firstHortaGeneratePath(2);
          if(path){const points=path.map(([x,y])=>({x,y}));this.hortaSlots[slot]=this.hortaPaths.length;this.hortaPaths.push({points,path,opening:false,built:false,active:0,left:points[0].x,right:points.at(-1).x});}
        }
      }
      if(!this.hortaPaths.length)return;
      while(this.people.length>count){const old=this.people.pop();if(!old.waiting)this.hortaPaths[old.path].active--;}
      while(this.people.length<count){const actor=this.firstHortaJoinPath();if(!actor)break;this.people.push(actor);}
      for(const horta of this.people){
        if(horta.waiting){if(this.t<horta.nextTick)continue;const next=this.firstHortaJoinPath(horta.path,horta);if(!next)continue;Object.assign(horta,next);horta.waiting=false;}
        for(let steps=0;steps<4 && !horta.waiting && this.t>=horta.nextTick;steps++)this.firstHortaAdvance(horta,layer);
        if(horta.nextTick<this.t-.25)horta.nextTick=this.t+horta.interval;
      }
      g.drawImage(this.layer,0,0);
      for(const horta of this.people)if(!horta.waiting)this.firstHortaDrawActor(g,horta);
      for(const baby of this.hortaBabies){
        for(let steps=0;steps<4 && baby.phase && this.t>=baby.nextTick;steps++)this.firstHortaAdvanceBaby(baby,layer);
        if(baby.phase && baby.nextTick<this.t-.25)baby.nextTick=this.t+.2;
        if(baby.phase)this.firstHortaDrawRect(g,baby.image,baby.rect,baby.image<1650 && baby.reverse);
      }
      const redshirts=clamp(Number(this.setting('red-shirts','5'))||0,0,10);
      const openPaths=this.hortaPaths.filter(path=>path.opening || path.built);
      if(openPaths.length)for(let i=0;i<redshirts;i++){const path=openPaths[i%openPaths.length],point=path.points[Math.floor((i*79+this.t*18)%path.points.length)];this.draw(g,1615+Math.floor(this.t*6+i)%4,point.x,point.y-17);}
      this.firstHortaSound();
    }
    firstHortaSound() {
      //2:00c3 starts pending;3:0874..08cd requests another after a first-use
      // hole update.2:1294..1303 coalesces requests until sound length+3s.
      const state=this.hortaSound;if(!state?.pending || this.t<state.after)return;
      state.pending=false;state.after=this.t+3+(window.AfterDarkAudio?.catalog?.().find(cue=>String(cue.id)==='1700')?.duration||.6273);
      this.cue(1700);
    }
    firstHortaAdvance(actor,layer) {
      const path=this.hortaPaths[actor.path],at=actor.nextTick;
      if(actor.phase==='walking'){
        if(actor.nextCursor>=path.path.length){actor.phase='exit';actor.transitionIndex=0;actor.pose=null;return;}
        actor.cursor=actor.nextCursor;actor.nextCursor+=4;actor.frame=(actor.frame+1)%3;actor.nextTick=at+actor.interval;
        if(actor.digging)this.firstHortaDrawStrips(layer,path.path,actor.nextCursor,actor.direction<0);
        this.firstHortaFertility(actor,layer,at);
        return;
      }
      const exiting=actor.phase==='exit',pose=actor.transitions[exiting?1:0][actor.transitionIndex++];actor.pose=pose;
      //3:0988 paints a first-use hole into persistent backing;3:0874 requests
      // sound from each changed first-use cap. Later traversals reuse the hole.
      if(!path.visits){
        if(pose.flags[0])this.firstHortaDrawRect(layer,1611,pose.hole,exiting?actor.direction<0:actor.direction>0);
        if(pose.flags[1])this.hortaSound.pending=true;
      }
      if(pose.phase!==3 && !(pose.flags[0] && !path.visits))this.firstHortaFertility(actor,layer,at);
      if(pose.phase===2){
        actor.phase='walking';actor.pose=null;actor.cursor=8;actor.nextCursor=12;actor.frame=0;actor.nextTick=at+actor.interval;
        if(actor.digging)this.firstHortaDrawStrips(layer,path.path,12,actor.direction<0);
      } else if(pose.phase===3){
        path.active--;path.visits=(path.visits||0)+1;path.built=true;
        actor.waiting=true;actor.pose=null;actor.nextTick=at+1;
      } else actor.nextTick=at+.15;
    }
    firstHortaFertilityPeriod() {
      const value=this.setting('fertility','51'),legacy=this.data?.hortaController?.sliders?.fertility;
      const labels=legacy?.labels||['Never','Rarely','Seldom','Average','Often','Frequent','Explosive'];
      const positions=legacy?.legacyPositions||[0,31,51,61,76,91,100];
      const raw=clamp(Number.isFinite(Number(value))?Number(value):(positions[labels.indexOf(value)]??51),0,100);
      return raw===0?0:301-3*Math.trunc(raw);
    }
    firstHortaEggStep(path,cursor,visits,opening,reverse,planned,period,acceptHatch=()=>false,draw=()=>this.firstHortaRandom(),pathIndex=0) {
      //3:0cf9..0ea6. Keep draw ordering, including the period test while a
      // brood is already queued. Setting zero stops new plans; queued eggs
      // still complete, as in the source.
      const commands=[],r=n=>draw()%n;
      if(period && r(period)===0 && (visits || opening) && visits<5 && !planned)planned=1+r(5);
      if(planned && (visits || opening)){
        const index=cursor+5-r(11);
        if(index>=50 && index<=path.length-50 && r(2)===0){
          planned--;let accepted=false;
          if(r(5)===0){commands.push({hatch:[pathIndex,cursor,Number(reverse)]});accepted=acceptHatch(pathIndex,cursor,reverse);}
          if(!accepted){const [x,y]=path[reverse?path.length-index-1:index];commands.push({egg:[x-5,y-11,x+6,y]});}
        }
      }
      return {commands,planned};
    }
    firstHortaFertility(actor,layer,at) {
      const path=this.hortaPaths[actor.path],cursor=actor.phase==='walking'?actor.nextCursor:actor.phase==='exit'?actor.nextCursor:0;
      const result=this.firstHortaEggStep(path.path,cursor,path.visits||0,!!path.opening,actor.direction<0,actor.brood||0,this.firstHortaFertilityPeriod(),
        (index,position,reverse)=>{
          const slot=this.hortaBabies.findIndex(baby=>!baby.phase);
          if(slot<0 && this.hortaBabies.length>=3)return false;
          const baby=this.firstHortaNewBaby(index,position,reverse,at);
          if(slot>=0)this.hortaBabies[slot]=baby;else this.hortaBabies.push(baby);
          return true;
        },()=>this.firstHortaRandom(),actor.path);
      actor.brood=result.planned;
      for(const command of result.commands)if(command.egg)this.firstHortaDrawRect(layer,1600,command.egg);
    }
    firstHortaNewBaby(pathIndex,cursor,reverse,at=this.t) {
      //8:09c5: at most three independent eggs wait20s+rand()%15000ms.
      const path=this.hortaPaths[pathIndex].path,[x,y]=path[reverse?path.length-cursor-1:cursor];
      const delay=(20000+this.firstHortaRandom()%15000)/1000;
      return {path:pathIndex,cursor,reverse,phase:1,frame:0,image:1600,x,y,rect:[x-5,y-11,x+6,y],nextTick:at+delay,delay};
    }
    firstHortaAdvanceBaby(baby,layer) {
      //8:05ac..0953: sixteen1px shakes, three hatch pictures, then a22x11
      // two-frame hatchling advancing3 path pixels every200ms.
      if(!baby.phase)return;
      const path=this.hortaPaths[baby.path].path;
      baby.nextTick+=.2;
      if(baby.phase===1){
        if(baby.frame<16){const dx=baby.frame%2?-1:1;baby.rect=[baby.rect[0]+dx,baby.rect[1],baby.rect[2]+dx,baby.rect[3]];baby.frame++;}
        else if(baby.frame===19){
          baby.phase=2;baby.frame=0;
          if(layer)this.firstHortaDrawRect(layer,1602,baby.rect,baby.reverse);
        } else {
          const [w,h]=[[11,11],[11,12],[18,13]][baby.frame-16];baby.image=1600+baby.frame-16;
          baby.rect=[baby.x-Math.trunc(w/2),baby.y-h,baby.x-Math.trunc(w/2)+w,baby.y];baby.frame++;
        }
      } else if(baby.cursor>=path.length){baby.phase=0;baby.frame=0;baby.nextTick=0;}
      else {
        const [x,y]=path[baby.reverse?path.length-baby.cursor-1:baby.cursor];baby.image=1650+baby.frame%2;
        baby.rect=[x-11,y-11,x+11,y];baby.frame++;baby.cursor+=3;
      }
    }
    firstHortaDrawRect(g,id,rect,flip=false) {
      const image=this.image(id),[left,top,right,bottom]=rect;if(!image || right<=left || bottom<=top)return;
      g.save();g.imageSmoothingEnabled=false;g.translate(flip?right:left,top);if(flip)g.scale(-1,1);
      g.drawImage(image,0,0,right-left,bottom-top);g.restore();
    }
    firstHortaDrawActor(g,actor) {
      const path=this.hortaPaths[actor.path],pose=actor.pose,reverse=actor.direction<0;
      if(pose){
        if(!path.visits && pose.flags[1])this.firstHortaDrawRect(g,1610,pose.cap,!reverse);
        if(pose.flags[2])this.firstHortaDrawRect(g,1640,pose.body,reverse);
      } else if(actor.phase==='walking'){
        //3:076f..0780 raises the walking copy4pixels while burning a tube.
        const point=this.firstHortaPoint(actor);this.draw(g,1640+actor.frame,point.x,point.y-12-(actor.digging?4:0),{flip:reverse});
      }
    }
    firstHortaRandom() {
      // HORTA1:03db preserves the original Borland draw sequence.
      this.firstHortaSeed=(Math.imul(this.firstHortaSeed??Math.floor(Math.random()*65536),0x15a4e35)+1)>>>0;
      return this.firstHortaSeed>>>16&32767;
    }
    firstHortaPoint(actor) {
      const points=this.hortaPaths[actor.path].points;
      return points[actor.direction<0?points.length-actor.cursor-1:actor.cursor];
    }
    firstHortaTransition(path,phase,reverse=false,digging=false) {
      //3:14d9/0fa6: six150ms emergence/disappearance states. Rect arithmetic
      // is independently checked against original machine-code execution.
      const point=i=>path[reverse?path.length-i-1:i],states=[];
      let cap=[0,0,0,0],hole=[0,0,0,0],body=[0,0,0,0];
      const centered=(x,y,w,h)=>[x-Math.trunc(w/2),y-h,x-Math.trunc(w/2)+w,y];
      const inset=(r,x,y)=>[r[0]+x,r[1]+y,r[2]-x,r[3]-y];
      const offset=(r,x,y)=>[r[0]+x,r[1]+y,r[2]+x,r[3]+y];
      const walking=i=>{const [x,y]=point(i),r=centered(x,y,50,24),end=point(path.length-1)[0];if(reverse)r[0]=Math.max(end-4,r[0]);else r[2]=Math.min(end+4,r[2]);return r;};
      const [x,y]=point(phase===0?0:path.length-1),cursor=phase===0?0:Math.floor((path.length-1)/4)*4+4;
      if(phase===1)body=walking(cursor-4);
      for(let tick=0;tick<6;tick++){
        let flags=[0,0,0],state=phase,frame=tick+1,next=cursor;
        if(phase===0){
          if(tick<3){const size=18+4*tick;cap=centered(x,y,size,size);flags[1]=1;}
          if(tick===3){cap=centered(x,y,30,30);body=[reverse?x-16:x,y-24-(digging?4:0),reverse?x:x+16,y-(digging?4:0)];flags=[0,1,1];}
          if(tick===4){hole=centered(x,y,43,34);if(reverse)body[0]-=16;else body[2]+=16;flags=[1,0,1];}
          if(tick===5){state=2;frame=1;next=12;body=walking(8);}
        } else {
          if(tick===0){cap=centered(x,y,30,30);hole=centered(x,y-1,43,34);body=offset(body,0,digging?-4:0);flags=[1,1,1];}
          if(tick<=1){if(reverse){body[2]-=4;body[0]--;}else {body[0]+=4;body[2]++;}}
          if(tick===1)cap=offset(inset(cap,2,2),0,2);
          if(tick===2){if(reverse)body[2]-=4;else body[0]+=4;cap=offset(cap,0,2);}
          if(tick>=2&&tick<=4)cap=inset(cap,2,2);
          if(tick>0&&tick<5)flags=[0,1,tick<3?1:0];
          if(flags[2]&&body[2]-body[0]<25){body[1]++;if(body[2]-body[0]<5)flags[2]=0;}
          if(tick===5){state=3;frame=5;}
        }
        states.push({phase:state,frame,cursor:next,cap:[...cap],hole:[...hole],body:[...body],flags});
      }
      return states;
    }
    firstHortaChoose(paths,{previous=-1,redshirts=[],clear=true,width=Math.floor(this.w)}={},draw=()=>this.firstHortaRandom()) {
      //3:03ff with6:155a/164b: outer attempts choose direction; inner
      // attempts choose a slot. Rejected occupied paths update previous too.
      const result={success:false,selected:0,previous,reverse:0,interval:0,digging:0,rect:[0,0,30,30],
        paths:paths.map(path=>({active:path.active||0,cursor:0,reverse:0}))};
      for(let attempt=1;attempt<=30;attempt++){
        result.reverse=draw()%2;
        let path;
        for(let choice=1;;choice++){
          result.selected=draw()%paths.length;path=paths[result.selected];
          if(choice>30)return result;
          if(path.type===2 || result.selected===result.previous && paths.length>1)continue;
          break;
        }
        result.previous=result.selected;
        const point=path.path[result.reverse?path.path.length-1:0],outside=point[0]<0||point[0]>width;
        let distance=32767,occupied=false;
        for(const redshirt of redshirts){
          if(redshirt.path!==result.selected || !redshirt.state)continue;
          occupied=true;
          const d=redshirt.reverse===result.reverse?redshirt.cursor:path.path.length-redshirt.cursor;
          distance=Math.min(distance,Math.abs(d));
        }
        const reconsider=path.active || distance<65 || !path.visits && path.type===1 && occupied && outside;
        if(reconsider && attempt<30)continue;
        // The source rejects its thirtieth outer attempt unconditionally.
        if(attempt===30)return result;
        result.success=true;result.paths[result.selected].active++;
        result.paths[result.selected].reverse=result.reverse;
        result.rect=[point[0]-15,point[1]-30,point[0]+15,point[1]];
        result.interval=75+draw()%75;result.digging=Number(!path.visits && path.type===0 && clear);
        return result;
      }
      return result;
    }
    firstHortaJoinPath(previous=-1,actor=null) {
      const paths=this.hortaSlots.map(index=>index===null?{type:2}:{...this.hortaPaths[index],type:this.hortaPaths[index].opening?1:0,visits:this.hortaPaths[index].visits||0});
      if(!paths.length)return null;
      const choice=this.firstHortaChoose(paths,{previous:actor?.choicePrevious??this.hortaSlots.indexOf(previous),redshirts:this.hortaRedshirts||[],clear:this.flag('clear-screen-first')});
      this.hortaLastChoice=choice;
      if(actor)actor.choicePrevious=choice.previous;
      if(choice.success){
        const index=this.hortaSlots[choice.selected],path=this.hortaPaths[index],direction=choice.reverse?-1:1;
        const digging=!!choice.digging;
        if(digging){path.started=true;path.firstReverse=direction<0;}
        path.active++;
        const interval=choice.interval/1000;
        return {path:index,choicePrevious:choice.previous,direction,cursor:0,frame:0,digging,interval,nextTick:this.t,phase:'entry',transitionIndex:0,pose:null,
          transitions:[0,1].map(phase=>this.firstHortaTransition(path.path,phase,direction<0,digging))};
      }
      return null;
    }
    firstHortaTiles(x,y,direction,draw=()=>this.firstHortaRandom()) {
      const w=Math.floor(this.w);
      const size={1670:[24,64],1671:[64,65],1672:[19,65],1673:[17,64],1674:[48,43]},calls=[];
      const random=draw;
      const image=(id,left)=>{const [iw,ih]=size[id],rect=[left,y-ih,left+iw,y];calls.push({id,rect});return rect;};
      let tall=true,tallCount=0,shortCount=0,rect;
      if(direction===1){rect=image(1673,x-17);x=rect[0];}
      else{rect=image(1670,x);x=rect[2];}
      for(let guard=0;guard<Math.ceil(w/5)+4 && (direction===1?x>0:x<w);guard++){
        const left=direction===1;
        if(tall){
          if((random()%2 && tallCount<2) || !tallCount){
            tallCount++;const id=random()%2?1671:1672;
            rect=image(id,left?x-size[id][0]:x);
          }else{
            shortCount=0;tall=false;const id=left?1670:1673;
            rect=image(id,left?x-size[id][0]:x);
            const offset=Math.floor(size[id][0]/2)+2-random()%5;
            if(left)rect=[rect[0]+offset,...rect.slice(1)];else rect=[rect[0],rect[1],rect[2]-offset,rect[3]];
          }
        }else{
          if((random()%2 && shortCount<=3) || !shortCount){
            shortCount++;rect=image(1674,left?x-48:x);
            if(shortCount>1)image(1674,x-12-random()%24);
          }else{
            tallCount=0;tall=true;const id=left?1673:1670;
            rect=image(id,left?x-size[id][0]:x);
            if(left)image(1674,x-8+2-random()%5);
            else image(1674,x-48+8+random()%4);
          }
        }
        x=rect[left?0:2];
      }
      return calls;
    }

    firstHortaOpening(index=0,draw=()=>this.firstHortaRandom()) {
      const w=Math.floor(this.w),h=Math.floor(this.h);
      const random=draw;
      let top=54,bottom=h;
      if(Math.min(2,Math.floor(h/100))===2){if(index===0)top=Math.floor((top+bottom)/2)+65;else bottom=Math.floor((top+bottom)/2);}
      const anchorX=Math.floor(w/4)+random()%(w-2*Math.floor(w/4));
      const y=top+random()%(bottom-top),direction=anchorX>Math.floor(w/2)?1:-1;
      const commands=this.firstHortaTiles(anchorX,y,direction,random);
      let x=anchorX-direction*32;
      while(x>0 && x<w){x-=direction;if(random()%10===0){const flip=!!(random()%2),frame=random()%2,iw=frame?12:16,ih=frame?8:10;commands.push({id:1660+frame,flip,rect:[x-iw/2,y-ih,x+iw/2,y]});}}
      for(let n=0;n<3;n++)random();
      x=anchorX-direction*(48+random()%48);
      const start=direction===1?-50:x,end=direction===1?x:w+50;
      return {commands,path:Array.from({length:Math.max(1,end-start)},(_,i)=>[start+i,y]),randomState:this.firstHortaSeed,
        bounds:[direction===1?0:anchorX-50,y-65,direction===1?anchorX+50:w,y]};
    }

    firstHortaCandidate(draw=()=>this.firstHortaRandom()) {
      //7:0d03-0e98: integer slope walk, with flat15pixel ends. Candidate
      // generation preserves the otherwise discarded original direction draw.
      const random=draw,w=Math.floor(this.w),h=Math.floor(this.h);random();
      const y=24+random()%(h-24),x=random()%2?random()%Math.floor(w/2):-25;
      const minimum=Math.max(40,Math.min(150,Math.floor(w/4)));
      let length=minimum+random()%(w+40);
      if(length+x>w+40)length=w+40-x;
      length=Math.max(minimum,length);
      let sum=0,slope=6-random()%13;const path=[];
      for(let i=0;i<length;i++){
        const probe=slope+30-random()%61;
        if(probe< -24)slope++;if(probe>24)slope--;
        sum+=slope;path.push([x+i,y+Math.trunc(sum/12)]);
      }
      for(let i=0;i<15;i++)path[i][1]=path[15][1];
      for(let i=length-15;i<length;i++)path[i][1]=path[length-16][1];
      return path;
    }
    firstHortaCollision(path,others=[],rects=[]) {
      //7:1b05-21d2: opening-rock rectangles,32pixel tube separation and
      //50x24 endpoint exclusion. Exact-boundary contacts remain allowed.
      if(path.at(-1)[1]>Math.floor(this.h) || path.at(-1)[1]<24)return true;
      for(const r of rects){
        const left=Math.max(path[0][0],r[0]),right=Math.min(path.at(-1)[0],r[2]);
        for(let x=left;x<right;x++){
          const y=path[x-path[0][0]][1];if(y>r[1]-8 && y<r[3]+32)return true;
        }
      }
      for(let i=rects.length;i<others.length;i++){
        const other=others[i],left=Math.max(path[0][0],other[0][0]),right=Math.min(path.at(-1)[0],other.at(-1)[0]);
        for(let x=left;x<right;x++)if(Math.abs(path[x-path[0][0]][1]-other[x-other[0][0]][1])<32)return true;
      }
      for(const other of others)for(const a of [path[0],path.at(-1)])for(const b of [other[0],other.at(-1)]){
        if(Math.abs(a[0]-b[0])<50 && Math.abs(a[1]-b[1])<24)return true;
      }
      return false;
    }
    firstHortaGeneratePath(attempts=6) {
      //7:0e98 retries through attempt6; exhausted slots are unavailable.
      const others=this.hortaPaths.map(p=>p.path),rects=this.hortaPaths.filter(p=>p.opening).map(p=>p.bounds);
      for(let attempt=0;attempt<attempts;attempt++){
        const path=this.firstHortaCandidate();if(!this.firstHortaCollision(path,others,rects))return path;
      }
      return null;
    }
    firstHortaStripCommands(path,cursor,reverse=false) {
      //3:0a89-0c3b gradually exposes the original4x34 strip, retaining
      // the four top/bottom passes and their staggered path coordinates.
      const commands=[],point=index=>path[reverse?path.length-index-1:index];
      for(let pass=0;pass<4;pass++){
        const index=cursor-16+pass*4;
        if(index>0){const [x,y]=point(index);commands.push({source:[0,pass*3,4,30],destination:[x-2,y-34+pass*3,x+2,y-4]});}
        if(index-12>0){const [x,y]=point(index-12);commands.push({source:[0,29+pass,4,34],destination:[x-2,y-5,x+2,y-pass]});}
      }
      return commands;
    }
    firstHortaDrawStrips(g,path,cursor,reverse) {
      if(!this.firstHortaStrip){
        const image=this.images['1675'];if(!image)return;
        const strip=document.createElement('canvas');strip.width=4;strip.height=34;
        const ctx=strip.getContext('2d');ctx.drawImage(image,0,0);ctx.drawImage(image,2,0);this.firstHortaStrip=strip;
      }
      for(const {source:s,destination:d} of this.firstHortaStripCommands(path,cursor,reverse)){
        g.drawImage(this.firstHortaStrip,s[0],s[1],s[2]-s[0],s[3]-s[1],d[0],d[1],d[2]-d[0],d[3]-d[1]);
      }
    }

    ionOrbit(real,imaginary,limit) {
      // IONSTORM.AD, NE segment 3:106a–13ea. Signed Q16 arithmetic,
      // truncated before each multiply, z starts at c (not zero).
      const points=[];let x=real|0,y=imaginary|0;
      for(let i=0;i<limit;i++) {
        const sx=x>>4,sy=y>>4,xx=Math.imul(sx,sx)>>8,yy=Math.imul(sy,sy)>>8;
        if(xx+yy>=4*65536)break;
        const xy=Math.imul(sx,sy)>>8;
        x=(xx-yy+real)|0;y=(2*xy+imaginary)|0;points.push(x,y);
      }
      return points;
    }
    ionHsv(h,s,v) {
      // IONSTORM2:0033 uses alternating integer hue-sector widths and Q16
      // channel products. Floating-point HSV gives different boundary pixels.
      const low=Math.floor((65536-s)*v/65536),width=v-low;
      const limits=[0x2aaa,0x5555,0x7fff,0xaaaa,0xd554,0xffff],starts=[0,0x2aaa,0x5555,0x7fff,0xaaaa,0xd554],lengths=[0x2aaa,0x2aab,0x2aaa,0x2aab,0x2aaa,0x2aab];
      const i=limits.findIndex(l=>h<=l),delta=Math.trunc(width*(h-starts[i])/lengths[i]);
      return [[v,low+delta,low],[v-delta,v,low],[low,v,low+delta],[low,v-delta,v],[low+delta,low,v],[v,low,v-delta]][i];
    }
    ionPaletteState(style,seed,size=234) {
      // IONSTORM3:1a86 changes successive anchors in one original PRNG stream;
      // RGB interpolation truncates signed differences toward zero.
      const rand=()=>{seed=(Math.imul(seed,0x15a4e35)+1)>>>0;return(seed>>>16)&32767;};
      const steps=((size+2)>>6)+2;
      let h,s=65535,v=65535,current;
      if(style===1)h=rand()*2;
      else if(style===2){s=rand()*2;h=rand()*2;}
      else if(style===3)h=rand()&32767;
      else if(style===4)h=(rand()&32767)+32768;
      else {const b=rand()*2,g=rand()*2,r=rand()*2;current=[r,g,b];}
      if(!current)current=this.ionHsv(h,s,v);
      const out=[];
      for(let i=0;i<steps;i++){
       const from=current.slice(),left=Math.trunc(i*size/steps),right=Math.trunc((i+1)*size/steps);
       if(style===1)h=(h+Math.trunc((rand()+32768)/steps))&65535;
       else if(style===2){if(rand()&1){h=(h+Math.trunc((rand()+32768)/steps))&65535;s=(0xc000+(rand()>>1))&65535;}else s=(s-0x2000-(rand()>>2))&65535;}
       else if(style===3||style===4){if(rand()&3){h=((h+0x1000+(rand()>>3))&32767)+(style===4?32768:0);v=65535;}else v=0x1000+(rand()>>3);}
       else {const r=rand(),g=rand(),b=rand();current=[(from[1]+from[2]+r)&65535,(from[0]+from[2]+g)&65535,(from[1]+from[0]+b)&65535];}
       if(style<=4)current=this.ionHsv(h,s,v);
       for(let j=left;j<right;j++)out.push(from.map((c,k)=>(c+Math.trunc((j-left)*(current[k]-c)/(right-left)))&65535));
      }
      return {finalSeed:seed,palette:out};
    }
    ionPalette(style) {
      if(style==='System Colors'){
        const system=this.data.palettes['1']||[];
        return Array.from({length:235},(_,i)=>i&&system.length?system[i%system.length]:[0,0,0]);
      }
      const mode={Hologram:1,Fluorescence:2,Laser:3,Radiation:4,Random:5}[style]||1;
      const state=this.ionPaletteState(mode,(Math.random()*4294967296)>>>0);
      // The source has 234 color entries. Index zero in this canvas buffer
      // marks untouched black pixels, so source colors occupy slots 1..234.
      return [[0,0,0],...state.palette.map(rgb=>rgb.map(word=>word>>>8))];
    }
    ion_storm(g,dt) {
      const W=Math.ceil(this.w),H=Math.ceil(this.h),zoom=this.flag('big-dots')?2:1;
      const trail=this.setting('trail-length','1000 Lt-Yr'),key=[W,H,zoom,trail].join(':');
      let state=this.ionState;
      if(!state || state.key!==key || state.layer!==this.layer) {
        const raw={'1 Lt-Yr':12,'10 Lt-Yr':38,'100 Lt-Yr':63,'1000 Lt-Yr':85,Infinite:100}[trail]??85;
        // Original point FIFO: round(exp((6 + 7*slider/100)*ln(2))).
        const capacity=Math.round(2**(6+7*(raw===100?0:raw)/100));
        const layer=this.layer.getContext('2d');
        this.ionState=state={key,layer:this.layer,image:layer.createImageData(W,H),indices:new Uint16Array(W*H),
          fifo:new Int32Array(capacity).fill(-1),cursor:0,erase:raw!==100,
          row:0,column:0,direction:1,vertical:Math.random()<.5,budget:0,colour:1,colourDirection:1};
        for(let i=3;i<state.image.data.length;i+=4)state.image.data[i]=255;
      }
      const paletteKey=this.setting('colors','Hologram')+':'+(this.colourOffset||0);
      if(state.paletteKey!==paletteKey) {
        state.palette=this.ionPalette(this.setting('colors','Hologram'));state.paletteKey=paletteKey;
        for(let i=0;i<state.indices.length;i++){
          const colour=state.palette[state.indices[i]],at=i*4;
          state.image.data[at]=colour[0];state.image.data[at+1]=colour[1];state.image.data[at+2]=colour[2];
        }
      }
      const speeds={Impulse:1/16,'Warp 1':1/8,'Warp 2':1/4,'Warp 4':1/2,'Warp 8':1,'Li2 Melts':2};
      const colourStep=speeds[this.setting('color-speed','Warp 8')]??1;
      const left=Math.trunc((-.25-W/H/zoom)*65536),top=Math.trunc(65536/zoom);
      const delta=Math.trunc(2*65536/((H+1)*zoom)),projection=(H+1)*zoom/2;
      const pixel=(index,colour)=>{
        if(index<0 || index>=W*H)return;
        state.indices[index]=colour;const rgb=state.palette[colour],at=index*4;
        state.image.data[at]=rgb[0];state.image.data[at+1]=rgb[1];state.image.data[at+2]=rgb[2];
      };
      // The original scans four c values per frame, across a random row/column,
      // reversing direction according to its parity (3:192e/19da). Use 30 fps
      // pacing so playback speed does not depend on a modern monitor's refresh.
      state.budget+=Math.min(dt,.25)*120;
      while(state.budget>=1) {
        state.budget--;
        const extent=state.vertical?H:W;
        if(state.column<=0 || state.column>=extent) {
          state.row=Math.floor(rand(0,state.vertical?W:H));
          state.direction=state.row%2?-1:1;state.column=state.direction<0?extent:0;
        }
        state.column+=state.direction;
        const px=state.vertical?state.row:state.column,py=state.vertical?state.column:state.row;
        const cx=(left+px*delta)|0,cy=(top-py*delta)|0;
        const limit=6+(Math.abs(py-Math.floor(H/2))>>1),points=this.ionOrbit(cx,cy,limit);
        for(let i=0;i<points.length;i+=2) {
          const x=Math.round((points[i]-left)/65536*projection),y=Math.round((top-points[i+1])/65536*projection);
          const previous=state.fifo[state.cursor];
          if(state.erase && previous>=0)pixel(previous,0);
          const index=x>=0 && x<W && y>=0 && y<H?y*W+x:-1;
          if(index>=0)pixel(index,Math.floor(state.colour));
          state.fifo[state.cursor]=index;state.cursor=(state.cursor+1)%state.fifo.length;
        }
        state.colour+=state.colourDirection*colourStep;
        if(state.colour>234){state.colour=234;state.colourDirection=-1;}
        if(state.colour<1){state.colour=1;state.colourDirection=1;}
      }
      this.layer.getContext('2d').putImageData(state.image,0,0);g.drawImage(this.layer,0,0);
    }
    enterprise33Create(kind='front',flip=false) {
      if(!['front','side'].includes(kind))throw new Error('Unknown original XEnterprise view');
      return {kind,phase:2,offPhase:2,deadline:0,position:[flip?-8000:0,0],flip};
    }
    enterprise33Flip(state) {
      // AD_MOD33 Flip also invalidates the saved position, forcing a whole
      // copy on the next mode0 Draw, even when the caller has not moved it.
      state.flip=!state.flip;state.position[0]=-8000;
    }
    enterprise33Patches(state,phase,target='output',x=0,y=0) {
      const d=this.data.enterprise33Source[state.kind],flip=(r,w)=>state.flip?[w-r[2],r[1],w-r[0],r[3]]:r.slice();
      const copy=(s,r)=>({target,sourceCanvas:'atlas',source:flip(s,d.atlas[0]),rect:flip(r,d.size[0]).map((v,i)=>v+(i%2?y:x)),mask:false});
      return [...d.nacelles.map(r=>copy(d.frames[phase],r)),...d.lamps.map((r,i)=>copy(d.lampFrames[i][phase===2?1:0],r))];
    }
    enterprise33Commands(state,now,x=0,y=0,mode=0) {
      // Literal AD_MOD33 DrawFront/Side. Onscreen and offscreen phases are
      // distinct: masked Draw copies the existing body without advancing it.
      now=now>>>0;const commands=[],d=this.data.enterprise33Source[state.kind];
      const check=field=>{if(now<=state.deadline)return false;state[field]=(state[field]+1)%3;state.deadline=(now+333)>>>0;return true;};
      const body=mask=>commands.push({target:'output',sourceCanvas:'body',source:[0,0,...d.size],rect:[x,y,x+d.size[0],y+d.size[1]],mask});
      if(mode){body(true);state.phase=state.offPhase;state.deadline=(now+333)>>>0;}
      else if(state.position[0]!==x||state.position[1]!==y){
        if(state.offPhase!==state.phase){state.offPhase=state.phase;commands.push(...this.enterprise33Patches(state,state.offPhase,'body'));}
        if(check('offPhase'))commands.push(...this.enterprise33Patches(state,state.offPhase,'body'));
        body(false);state.phase=state.offPhase;
      }else if(check('phase'))commands.push(...this.enterprise33Patches(state,state.phase,'output',x,y));
      state.position=[x,y];return commands;
    }
    enterprise33Assets(kind,flip=false) {
      const key=kind+':'+flip,cache=this.enterprise33Art||(this.enterprise33Art={});if(cache[key])return cache[key];
      const data=this.data.enterprise33Source;if(!data)return null;const d=data[kind];
      const create=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c;};
      const body=create(...d.size),bg=body.getContext('2d');bg.imageSmoothingEnabled=false;
      bg.drawImage(this.images[data.images[d.body].bitmap],0,0);
      const atlas=create(...d.atlas),g=atlas.getContext('2d');g.imageSmoothingEnabled=false;g.fillStyle='#000';g.fillRect(0,0,...d.atlas);
      for(const part of d.assembly){const image=this.images[data.images[part.bitmap].bitmap],s=part.source||[0,0,image.width,image.height],r=part.rect;g.drawImage(image,s[0],s[1],s[2]-s[0],s[3]-s[1],r[0],r[1],r[2]-r[0],r[3]-r[1]);}
      const mirror=c=>{const out=create(c.width,c.height),ctx=out.getContext('2d');ctx.translate(c.width,0);ctx.scale(-1,1);ctx.drawImage(c,0,0);return out;};
      return cache[key]={body:flip?mirror(body):body,atlas:flip?mirror(atlas):atlas,frames:{}};
    }
    enterprise33Frame(kind='front',phase=2,flip=false,masked=false) {
      const art=this.enterprise33Assets(kind,flip);if(!art)return null;const key=phase+':'+masked;if(art.frames[key])return art.frames[key];
      const c=document.createElement('canvas');c.width=art.body.width;c.height=art.body.height;const g=c.getContext('2d');g.imageSmoothingEnabled=false;g.drawImage(art.body,0,0);
      for(const p of this.enterprise33Patches({kind,flip},phase)){
        const s=p.source,r=p.rect;g.drawImage(art.atlas,s[0],s[1],s[2]-s[0],s[3]-s[1],r[0],r[1],r[2]-r[0],r[3]-r[1]);
      }
      if(masked){
        // Front MICT1811 is179px wide, drawn by the original initializer into
        // a180px canvas. The generic keyed1811 PNG cannot supply this mask.
        const d=this.data.enterprise33Source;
        g.globalCompositeOperation='destination-in';g.save();if(flip){g.translate(c.width,0);g.scale(-1,1);}g.drawImage(this.images[d.masks[d[kind].body].bitmap],0,0);g.restore();
      }
      art.frames[key]=c;return c;
    }
    enterprise33Draw(g,state,now,x=0,y=0,mode=0) {
      const commands=this.enterprise33Commands(state,now,x,y,mode),art=this.enterprise33Assets(state.kind,state.flip);if(!art)return commands;
      for(const p of commands){if(p.target==='body')continue;
        const image=p.sourceCanvas==='body'?this.enterprise33Frame(state.kind,state.offPhase,state.flip,p.mask):art.atlas,s=p.source,r=p.rect;
        g.drawImage(image,s[0],s[1],s[2]-s[0],s[3]-s[1],r[0],r[1],r[2]-r[0],r[3]-r[1]);
      }
      return commands;
    }
    spaceRandom(state) {
      state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;
      return (state.seed>>>16)&32767;
    }
    spaceCloudLayout(bits) {
      const right=bits&1,down=bits&2,side=bits&8?53:52,width=side===52?50:10;
      const vertical=55+Math.min((bits>>5)&3,2),height={55:50,56:10,57:51}[vertical],extra=bits&16?26:0;
      const copies=[],flip=[Number(!!right),Number(!!down)];
      const put=(bitmap,x,y,w,h)=>copies.push({bitmap,source:[0,0,w,h],rect:[x,y,x+w,y+h],flip});
      put(bits&4?51:50,0,0,70,70);put(side,right?70:-width,0,width,70);
      if(extra)put(54,0,down?70:-26,70,26);
      put(vertical,0,down?70+extra:-extra-height,70,height);put(58,right?70:-10,down?70:-10,10,10);
      return {copies,regions:[[0,down?0:-extra-height,70,down?70+extra+height:70],
        [right?0:-width,0,right?70+width:70,70]]};
    }
    spaceCloudTail(layout,bits) {
      const r=layout.regions[bits&4?1:0],x=bits&1?r[2]:r[0]-51,y=bits&2?r[3]:r[1]-43;
      return {bitmap:59,source:[0,0,51,43],rect:[x,y,x+51,y+43],flip:[bits&1?0:1,Number(!!(bits&2))]};
    }
    spaceSkyCreate(seed,width,height,nebulae) {
      const state={seed:seed&65535,width,height,nebulae,phase:2,count:0,regions:[],clouds:[],stars:[],
        starCount:0,target:Math.trunc(width*height/(this.data.spaceSource?.starAreaDivisor||1336)),offset:0};
      // SPACE2 seeds a second, independent generator from its first rand(),
      // then makes thirteen whole-array swaps before constructing the sky.
      state.customSeed=this.spaceRandom(state);state.order=Array.from({length:13},(_,i)=>i);
      for(let i=0;i<13;i++){const j=this.spaceRandom(state)%13;[state.order[i],state.order[j]]=[state.order[j],state.order[i]];}
      state.colour=this.spaceRandom(state)%4;
      if(state.colour<2)state.colour=this.spaceRandom(state)%4;
      return state;
    }
    spaceSkyCloud(state) {
      const bits=this.spaceRandom(state)%256,copies=[];
      if(state.count++===state.nebulae){state.phase=3;return copies;}
      const layout=this.spaceCloudLayout(bits),offset=(r,x,y)=>[r[0]+x,r[1]+y,r[2]+x,r[3]+y];
      const overlaps=(a,b)=>a[0]<b[2]&&a[2]>b[0]&&a[1]<b[3]&&a[3]>b[1];
      let x=0,y=0,accepted=false;
      for(let retry=0;retry<8;retry++){
        x=this.spaceRandom(state)%(state.width-70);y=this.spaceRandom(state)%(state.height-70);
        // Original increments/tests the attempt counter BEFORE accepting: the
        // eighth pair consumes RNG but ends cloud construction even if valid.
        if(retry===7)break;
        if(layout.regions.every(r=>state.regions.every(old=>!overlaps(offset(r,x,y),old)))){accepted=true;break;}
      }
      if(!accepted){state.phase=3;return copies;}
      const append=copy=>copies.push({...copy,rect:offset(copy.rect,x,y)});
      layout.copies.forEach(append);
      if(bits&128)for(let retry=0;retry<8;retry++){
        const tail=this.spaceCloudTail(layout,this.spaceRandom(state)&7),r=offset(tail.rect,x,y);
        if(state.regions.every(old=>!overlaps(r,old))){append(tail);state.regions.push(r);break;}
      }
      state.regions.push(...layout.regions.map(r=>offset(r,x,y)));state.clouds.push(...copies);
      return copies;
    }
    spaceSkyStar(state) {
      const value=this.spaceRandom(state)%100,kind=value<10?0:value<40?1:2;
      const y=this.spaceRandom(state)%state.height,x=this.spaceRandom(state)%state.width;
      let index=kind+3,meta=this.data.spaceSource.indexedImages[String(40+index)];
      let rect=[x,y,x+meta.w,y+meta.h],inside=false;
      for(const old of state.regions){
        const hit=[Math.max(rect[0],old[0]),Math.max(rect[1],old[1]),Math.min(rect[2],old[2]),Math.min(rect[3],old[3])];
        if(hit[0]<hit[2]&&hit[1]<hit[3]){
          index-=3;meta=this.data.spaceSource.indexedImages[String(40+index)];
          rect=[hit[0],hit[1],hit[0]+meta.w,hit[1]+meta.h];inside=true;break;
        }
      }
      if(!inside){state.offset-=this.spaceRandom(state)%10;if(state.offset< -10)state.offset+=10;}
      state.starCount++;if(state.starCount>state.target)state.phase=5;
      const star={bitmap:40+index,rect,inside,colour:inside?state.colour:0,offset:inside?0:state.offset,mask:inside&&index===0};
      state.stars.push(star);return star;
    }
    spaceIndexed(bitmap,colour,offset=0,mask=false) {
      const key=['space-indexed',bitmap,colour,offset,mask].join(':');
      if(!this.tints[key]){
        const meta=this.data.spaceSource.indexedImages[String(bitmap)],canvas=document.createElement('canvas');
        canvas.width=meta.w;canvas.height=meta.h;const ctx=canvas.getContext('2d'),pixels=ctx.createImageData(meta.w,meta.h);
        const palette=Array.from({length:26},(_,i)=>this.data.palettes[String(128+colour)][i]||[0,0,0]);
        for(let i=0;i<meta.pixels.length;i++){
          const index=Number.parseInt(meta.pixels[i],16),rgb=palette[((index-offset)%26+26)%26];
          pixels.data[i*4]=rgb[0];pixels.data[i*4+1]=rgb[1];pixels.data[i*4+2]=rgb[2];
          pixels.data[i*4+3]=mask&&this.data.spaceSource.insideStarMask[i]==='0'?0:255;
        }
        ctx.putImageData(pixels,0,0);this.tints[key]=canvas;
      }
      return this.tints[key];
    }
    spacePaintSky(g,state) {
      g.fillStyle='#000';g.fillRect(0,0,state.width,state.height);
      for(const copy of state.clouds){
        const r=copy.rect,w=r[2]-r[0],h=r[3]-r[1];g.save();
        g.translate(r[0]+(copy.flip[0]?w:0),r[1]+(copy.flip[1]?h:0));g.scale(copy.flip[0]?-1:1,copy.flip[1]?-1:1);
        g.drawImage(this.spaceIndexed(copy.bitmap,state.colour),0,0,w,h);g.restore();
      }
      for(const star of state.stars){const r=star.rect;g.drawImage(this.spaceIndexed(star.bitmap,star.colour,star.offset,star.mask),r[0],r[1],r[2]-r[0],r[3]-r[1]);}
    }
    spaceGenerateSky(seed,width,height,nebulae) {
      const state=this.spaceSkyCreate(seed,width,height,nebulae);
      while(state.phase===2)this.spaceSkyCloud(state);
      // Original checks its area target only after a100ms GDI batch. Modern
      // canvas throughput would vastly overdraw. Five original640x480 takes
      // qualified4..30 extra draws(mean18.6); use19, with that scope documented.
      const count=state.target+(this.data.spaceSource.calibratedExtraStars||19);
      while(state.starCount<count)this.spaceSkyStar(state);
      return state;
    }
    indexedTwoRop(target,source,x=0,y=0,flipX=false,flipY=false) {
      // Indices must belong to the SAME explicitly declared device palette.
      // A white monochrome mask expands to255, black to0. RGB channels are
      // never ORed: that loses Windows' indexed-DDB semantics.
      if(!source.paletteId||target.paletteId!==source.paletteId)throw new Error('Indexed ROP requires one declared device palette');
      if(!Number.isInteger(x)||!Number.isInteger(y)||source.indices.length!==source.width*source.height||source.mask.length!==source.indices.length||target.indices.length!==target.width*target.height)throw new Error('Indexed ROP requires integer geometry and complete planes');
      const left=Math.max(0,x),top=Math.max(0,y),right=Math.min(target.width,x+source.width),bottom=Math.min(target.height,y+source.height);
      for(let dy=top;dy<bottom;dy++)for(let dx=left;dx<right;dx++){
        const sx=flipX?source.width-1-(dx-x):dx-x,sy=flipY?source.height-1-(dy-y):dy-y,
          s=sy*source.width+sx,d=dy*target.width+dx;
        target.indices[d]=(target.indices[d]&source.mask[s])|source.indices[s];
      }
      return target;
    }
    indexedCanvasRop(g,source,x,y,flipX=false,flipY=false) {
      // Caller supplies an unscaled logical-pixel canvas. Only affected RGB
      // pixels are replaced; white-mask/zero-color pixels preserve arbitrary
      // modern backgrounds. Off-palette target colors are a declared nearest
      // palette compatibility policy, needed only at nonzero white-mask edges.
      const left=Math.max(0,x),top=Math.max(0,y),right=Math.min(g.canvas.width,x+source.width),bottom=Math.min(g.canvas.height,y+source.height);
      if(left>=right||top>=bottom)return;
      const width=right-left,height=bottom-top,pixels=g.getImageData(left,top,width,height),
        target={width,height,paletteId:source.paletteId,indices:new Uint8Array(width*height)},changed=[];
      if(!source.rgbLookup){
        source.rgbLookup=new Map();source.palette.forEach((c,i)=>{const key=(c[0]<<16)|(c[1]<<8)|c[2];if(!source.rgbLookup.has(key))source.rgbLookup.set(key,i);});
      }
      for(let dy=0;dy<height;dy++)for(let dx=0;dx<width;dx++){
        const sx=flipX?source.width-1-(left+dx-x):left+dx-x,sy=flipY?source.height-1-(top+dy-y):top+dy-y,
          s=sy*source.width+sx,d=dy*width+dx,p=d*4;
        if(source.mask[s]===255&&!source.indices[s])continue;
        changed.push(d);
        if(source.mask[s]===0)continue;
        const rgb=[pixels.data[p],pixels.data[p+1],pixels.data[p+2]],key=(rgb[0]<<16)|(rgb[1]<<8)|rgb[2];
        let index=source.rgbLookup.get(key);
        if(index===undefined){let best=Infinity;source.palette.forEach((c,i)=>{const distance=(c[0]-rgb[0])**2+(c[1]-rgb[1])**2+(c[2]-rgb[2])**2;if(distance<best){best=distance;index=i;}});source.rgbLookup.set(key,index);}
        target.indices[d]=index;
      }
      this.indexedTwoRop(target,source,x-left,y-top,flipX,flipY);
      for(const d of changed){const rgb=source.palette[target.indices[d]],p=d*4;pixels.data[p]=rgb[0];pixels.data[p+1]=rgb[1];pixels.data[p+2]=rgb[2];pixels.data[p+3]=255;}
      g.putImageData(pixels,left,top);
    }
    spaceZoomRaster(ship) {
      const data=this.data.spaceSource.ships.zoomRaster,key=`space-zoom:${ship.factory}:${ship.frame}`;
      if(!this.tints[key]){
        const bank=data.banks[ship.factory][ship.frame],decode=hex=>Uint8Array.from(hex.match(/../g)||[],v=>Number.parseInt(v,16)),
          packed=decode(bank.mask),mask=Uint8Array.from({length:bank.w*bank.h},(_,i)=>packed[i>>3]&(0x80>>(i&7))?255:0);
        this.tints[key]={width:bank.w,height:bank.h,indices:decode(bank.indices),mask,palette:data.palette,paletteId:data.profile};
      }
      return this.tints[key];
    }
    spaceWarpRaster(ship) {
      const data=this.data.spaceSource.ships.warpRaster,part=ship.warpPart||0,key=`space-warp:${part}`;
      if(!this.tints[key]){
        const bank=data.banks[part],decode=hex=>Uint8Array.from(hex.match(/../g)||[],v=>Number.parseInt(v,16)),packed=decode(bank.mask);
        this.tints[key]={width:bank.w,height:bank.h,indices:decode(bank.indices),
          mask:Uint8Array.from({length:bank.w*bank.h},(_,i)=>packed[i>>3]&(0x80>>(i&7))?255:0),palette:data.palette,paletteId:data.profile};
      }
      return this.tints[key];
    }
    spaceBorgRaster(ship) {
      const data=this.data.spaceSource.ships.borgRaster,key=`space-borg:${ship.borgPhase}`;
      if(!this.tints[key]){
        const bank=data.banks[ship.borgPhase],decode=hex=>Uint8Array.from(hex.match(/../g)||[],v=>Number.parseInt(v,16)),packed=decode(bank.mask);
        this.tints[key]={width:bank.w,height:bank.h,indices:decode(bank.indices),
          mask:Uint8Array.from({length:bank.w*bank.h},(_,i)=>packed[i>>3]&(0x80>>(i&7))?255:0),palette:data.palette,paletteId:data.profile};
      }
      return this.tints[key];
    }
    spaceWarpCreate(width,height) {
      const actor=(w,h,period,vx=0)=>({factory:3,rect:[0,0,w,h],bounds:[0,0,width,height],ready:1,active:0,
        vx,vy:0,ax:0,ay:0,period,deadline:0,flip:0,paintFlip:0});
      return {...actor(240,50,32,65536),order:7,weight:100,hasChildren:1,
        children:[actor(80,16,0),actor(160,33,0)].map((s,i)=>({...s,warpPart:i+1,spriteId:301+i,order:5,weight:0}))};
    }
    spaceWarpSpawn(random,ship,now,canPlace=()=>true) {
      if(!ship.ready||ship.active||ship.children.some(s=>s.active))return false;
      const rand=()=>this.spaceRandom(random);if(rand()%2)this.spaceShipFlip(random,ship);ship.deadline=now>>>0;
      const warp=ship.hasChildren?rand()%2:0,[small,large]=ship.children,w=ship.rect[2]-ship.rect[0],h=ship.rect[3]-ship.rect[1];
      let collisionHeight=h;
      if(warp){
        collisionHeight+=small.rect[3]-small.rect[1]+large.rect[3]-large.rect[1];
        if(ship.flip){ship.bounds[0]-=w;large.bounds[0]-=w;}else{ship.bounds[2]+=w;large.bounds[2]+=w;}
      }
      let rect;
      // Literal11:0695/0730: SI holds the49px child-height sum and is then
      // reused as the retry counter. A warp candidate starts at50, so even a
      // failed CanPlace is admitted. Ordinary visits retain the fifth-try rule.
      for(let attempt=(warp?collisionHeight-h:0)+1;;attempt++){
        const y=rand()%(ship.bounds[3]-ship.bounds[1]-collisionHeight),x=ship.flip?-w:ship.bounds[2];
        ship.vx=(ship.flip?1:-1)*65536;rect=[x,y,x+w,y+collisionHeight];const accepted=canPlace(rect);
        if(!accepted&&attempt<5)continue;if(attempt===5)return false;break;
      }
      ship.rect=[rect[0],rect[1],rect[0]+w,rect[1]+h];ship.active=1;
      if(warp){
        ship.vx*=2;
        const extent=ship.bounds[2]-ship.bounds[0]+w,ratio=((extent+w)>>1)*(ship.vx<0?-1:1),
          lw=large.rect[2]-large.rect[0],lh=large.rect[3]-large.rect[1],sw=small.rect[2]-small.rect[0],sh=small.rect[3]-small.rect[1];
        if(ship.vx>=0)ship.rect=ship.rect.map((v,i)=>v-(i%2?0:w));
        const lx=ship.flip?-(w>>1)-lw:ship.bounds[2]-(w>>1),ly=ship.rect[3];
        large.rect=[lx,ly,lx+lw,ly+lh];large.active=1;large.deadline=now>>>0;large.vx=Math.trunc((extent+lw-w)*65536/ratio);
        const sx=ship.flip?-sw+1:ship.bounds[2]-w-1,sy=large.rect[3];
        small.rect=[sx,sy,sx+sw,sy+sh];small.active=1;small.deadline=now>>>0;small.vx=Math.trunc((extent+sw-2*w)*65536/ratio);
      }
      return true;
    }
    spaceWarpTick(ship,now,changed=()=>{}) {
      if(!ship.ready)return;
      const advance=s=>{
        if(!s.ready||!s.active||now<=s.deadline)return false;
        s.deadline=(now+s.period)>>>0;s.ax=(s.ax+s.vx)|0;s.ay=(s.ay+s.vy)|0;
        const dx=s.ax>>16,dy=s.ay>>16;s.ax&=65535;s.ay&=65535;s.rect=s.rect.map((v,i)=>(v+(i%2?dy:dx))<<16>>16);
        const [x,y,r,b]=s.rect,[left,top,right,bottom]=s.bounds;
        if(x>=right||r<=left||y>=bottom||b<=top)s.active=0;return true;
      };
      // Child Time precedes parent Time. Notify removal immediately so dirty
      // background callbacks occur before the following actor changes state.
      for(const child of ship.children)changed(child,advance(child));
      let moved=false;
      if(ship.active){
        moved=advance(ship);
        if(!ship.active&&ship.hasChildren&&ship.children[0].active){
          const w=ship.rect[2]-ship.rect[0];
          if(ship.flip){ship.bounds[0]+=w;ship.children[1].bounds[0]+=w;}else{ship.bounds[2]-=w;ship.children[1].bounds[2]-=w;}
        }
      }
      changed(ship,moved);
    }
    spaceMeltCreate(width,height) {
      return {factory:12,order:9,weight:100,rect:[0,0,112,95],bounds:[0,0,width,height],ready:1,active:0,
        flip:0,level:0,lastLevel:0,generated:false,step:0,start:0,path:null,maskVersion:0};
    }
    spaceMeltProgram(random,ship) {
      const source=this.data.spaceSource.ships.melt,delta=(ship.lastLevel-ship.level)<<16>>16;
      if(ship.generated&&(ship.level===ship.lastLevel||ship.level!==0&&ship.level!==65535&&Math.abs(delta)<=source.minimumChange))return false;
      const program=this.firstMissionMeltCommands([0,0,112,95],ship.level,source.resolution,random.librarySeed??source.librarySeed);
      random.librarySeed=program.finalRandom;ship.lastLevel=ship.level;ship.operations=program.operations;ship.maskVersion++;ship.generated=true;return true;
    }
    spaceMeltSpawn(random,ship,now,canPlace=()=>true) {
      if(!ship.ready||ship.active)return false;
      const rand=()=>this.spaceRandom(random);if(rand()%2)this.spaceShipFlip(random,ship);
      const w=ship.rect[2]-ship.rect[0],h=ship.rect[3]-ship.rect[1];let x,y;
      for(let attempt=1;attempt<=5;attempt++){
        y=rand()%((ship.bounds[3]-ship.bounds[1])>>2);x=ship.flip?ship.bounds[2]-(w>>1):(-w)>>1;
        const accepted=canPlace([x,y,x+w,y+h]);if(!accepted&&attempt<5)continue;if(attempt===5)return false;break;
      }
      const ex=ship.flip?ship.bounds[0]-w:ship.bounds[2],ey=y+(ship.bounds[3]>>1);
      //18:08f0 passes speed2, amplitude80..119 and half-cycle1, not a
      // random number of frames.17 derives the endpoint count from speed.
      ship.path={start:[x,y],end:[ex,ey],steps:Math.trunc(Math.abs(ex-x)/2)+1,amplitude:80+rand()%40,span:128};
      ship.step=0;ship.rect=[x,y,x+w,y+h];ship.active=1;ship.level=0;ship.start=now>>>0;this.spaceMeltProgram(random,ship);return true;
    }
    spaceMeltTick(random,ship,now) {
      if(!ship.ready||!ship.active)return false;
      const [x,y,r,b]=ship.rect,[left,top,right,bottom]=ship.bounds;
      if(x>=right||r<=left||y>=bottom||b<=top){ship.active=0;return true;}
      ship.level=Math.min((now-ship.start)*8,65535);this.spaceMeltProgram(random,ship);
      if(++ship.step>ship.path.steps){ship.active=0;return true;}
      const [px,py]=this.spaceNomadPoint(ship.path,ship.step);ship.rect=[px,py,px+r-x,py+b-y];return true;
    }
    spaceMeltPaint(g,ship) {
      const source=this.data.spaceSource.ships.melt;
      if(!ship.canvas){ship.canvas=document.createElement('canvas');ship.canvas.width=112;ship.canvas.height=95;}
      if(ship.paintedMask!==ship.maskVersion||ship.paintedFlip!==ship.flip){
        const canvas=ship.canvas.getContext('2d');canvas.clearRect(0,0,112,95);canvas.save();
        if(ship.flip){canvas.translate(112,0);canvas.scale(-1,1);}canvas.drawImage(this.images[this.data.spaceSource.ships.definitions[12].art],0,0);canvas.restore();
        const mask=this.firstMissionMeltMask(112,95,ship.operations,source.brushes),pixels=canvas.getImageData(0,0,112,95);
        // Original46 ANDs color with(gray AND NOT originalMask), then
        // inverts that result for the output mask. Hidden RGB is therefore
        // zero and binary alpha is equivalent for this specific shader.
        for(let i=0;i<mask.length;i++)if(!mask[i])pixels.data[i*4+3]=0;
        canvas.putImageData(pixels,0,0);ship.paintedMask=ship.maskVersion;ship.paintedFlip=ship.flip;
      }
      g.drawImage(ship.canvas,ship.rect[0],ship.rect[1]);
    }
    spaceRollingCreate(width,height) {
      const motion=rect=>({rect,target:[0,0],follow:null,v:[0,0],rem:[0,0],direction:[0,0],distance:0,force:32768,limit:262144,drag:3276,slow:0});
      const rect=[0,0,68,27],body=motion(rect),target=motion([0,0,0,0]);body.force=16384;body.drag=2048;
      return {factory:2,ready:1,active:0,weight:15,order:4,rect,body,target,width,height,
        heading:-1,wanted:-1,stage:-1,nextTick:0,lastTurn:0,targetDeadline:0,deadline:0,removedState:0};
    }
    spaceRollingRandom(random) {
      random.customSeed=(Math.imul(random.customSeed,0x41c64e6d)+12345)>>>0;
      return random.customSeed<<16>>16;
    }
    spaceRollingSquareRoot(value,fixed=false) {
      // AD_MOD43:028c shifts the integer input left8 in a32-bit register;
      // its upper byte is genuinely discarded before the restoring root.
      return value<0?0:Math.round(Math.sqrt(fixed?value:value&0xffffff)*(fixed?256:65536));
    }
    spaceRollingDivide(numerator,denominator) {
      // Literal33-step signed restoring FDIVIF, including zero/overflow
      // behavior. Ordinary steering arguments take its non-overflow path.
      const negative=(numerator<0)!==(denominator<0);let remainder=Math.abs(numerator)|0,divisor=Math.abs(denominator)|0,result=0;
      for(let i=0;i<33;i++){remainder=(remainder*2)|0;result=(result*2)|0;if(remainder>=divisor){remainder=(remainder-divisor)|0;result=(result+1)|0;}}
      result>>=1;return negative?(-result)|0:result;
    }
    spaceRollingMotionTick(body) {
      // SPACE9:013a uses Q16 acceleration but deliberately multiplies Q8
      // operands. Fractional remainders survive every move and respawn.
      const sqrt=(n,fixed=false)=>this.spaceRollingSquareRoot(n,fixed),divide=(n,d)=>this.spaceRollingDivide(n,d);
      const r=body.rect,center=[r[0]+((r[2]-r[0])>>1),r[1]+((r[3]-r[1])>>1)],
        target=body.follow?[(body.follow.rect[0]+body.follow.rect[2])>>1,(body.follow.rect[1]+body.follow.rect[3])>>1]:body.target,
        delta=target.map((n,i)=>(n-center[i])<<16>>16),length=sqrt((Math.imul(delta[0],delta[0])+Math.imul(delta[1],delta[1]))|0),unit=delta.map(n=>divide(n,length));
      for(let i=0;i<2;i++)body.v[i]=(body.v[i]+Math.imul(unit[i]>>8,body.force>>8))|0;
      body.direction=[unit[1],unit[0]];body.distance=length;
      if(body.drag){
        if(body.slow&&length<40*65536){const damping=divide(1,Math.max(65536,sqrt(length,true)));
          for(let i=0;i<2;i++)body.v[i]=(body.v[i]-Math.imul(body.v[i]>>8,damping>>8)+(body.follow?Math.imul(body.follow.v[i]>>8,damping>>8):0))|0;
        }else for(let i=0;i<2;i++)body.v[i]=(body.v[i]-Math.imul(body.v[i]>>8,body.drag>>8))|0;
      }
      for(let i=0;i<2;i++)if(!body.v[i])body.rem[i]=0;
      const speed=sqrt(Math.imul(body.v[0]>>16,body.v[0]>>16)+Math.imul(body.v[1]>>16,body.v[1]>>16));
      if(speed>body.limit)for(let i=0;i<2;i++){
        const unit=Math.trunc((body.v[i]<<8)/(speed>>8));body.v[i]=Math.imul(unit>>8,body.limit>>8);
      }
      for(let i=0;i<2;i++){body.rem[i]=(body.rem[i]+body.v[i])|0;const change=body.rem[i]>>16;
        r[i]=(r[i]+change)<<16>>16;r[i+2]=(r[i+2]+change)<<16>>16;body.rem[i]&=65535;}
    }
    spaceRollingHeading(ship,heading) {
      if(heading===ship.heading)return;
      const source=this.data.spaceSource.ships.rolling,old=source.anchors[ship.heading+1],next=source.anchors[heading+1],size=source.frames[heading].size,r=ship.rect;
      r[0]=(r[0]+old[0]-next[0])<<16>>16;r[1]=(r[1]+old[1]-next[1])<<16>>16;r[2]=(r[0]+size[0])<<16>>16;r[3]=(r[1]+size[1])<<16>>16;ship.heading=heading;
    }
    spaceRollingWanted(ship) {
      const {asin,angles}=this.data.spaceSource.ships.rolling,[dy,dx]=ship.body.direction,value=Math.abs(dx);let angle;
      if(value>=65536)angle=64*65536;else{const i=value>>10;angle=asin[i]+(Math.imul(asin[i+1]-asin[i],value&1023)>>10);}
      if(dx<0)angle=-angle;angle=(64*65536-angle)>>16;if(dy<0)angle=Math.abs(angle-128)+128;
      const next=angles.findIndex(n=>n>angle);ship.wanted=next<0?0:next;
    }
    spaceRollingStage(random,ship,stage,now) {
      const body=ship.body,target=ship.target,r=ship.rect,w=r[2]-r[0],h=r[3]-r[1],rand=()=>this.spaceRollingRandom(random);
      if(stage===0||stage===4){
        body.follow=target;body.target=[0,0];target.limit=body.limit+65536;target.drag=body.drag;
        if(stage===0){ship.removedState=2;r.splice(0,4,-w,-h,0,0);ship.active=0;}
        else{const point=[Math.abs(rand())%ship.width,Math.abs(rand())%ship.height],x=point[0]>(ship.width>>1)?ship.width:-w,y=point[1]>(ship.height>>1)?0:-h;
          r.splice(0,4,x,y,x+w,y+h);ship.deadline=(now+this.spaceRandom(random)%30000+10000)>>>0;stage=5;}
      }else if(stage===3&&ship.stage!==3){
        const center=[(r[0]+r[2])>>1,(r[1]+r[3])>>1],offset=[
          (center[0]<(ship.width>>1)?-1:1)*(Math.abs(rand()%50)+5),(center[1]<(ship.height>>1)?-1:1)*(Math.abs(rand()%50)+5)];
        let point=center.map((n,i)=>(n+offset[i])<<16>>16);
        while(point[0]>=-100&&point[0]<ship.width+100&&point[1]>=-100&&point[1]<ship.height+100)
          point=point.map((n,i)=>(2*n-center[i])<<16>>16);
        body.target=point;body.follow=null;
      }
      ship.stage=stage;
    }
    spaceRollingSpawn(random,ship,now) {
      if(!ship.ready||ship.active)return false;
      this.spaceRollingStage(random,ship,4,now);ship.nextTick=now>>>0;ship.active=1;return true;
    }
    spaceRollingTick(random,ship,now) {
      if(!ship.ready||now<ship.nextTick)return false;ship.nextTick=(now+50)>>>0;let changed=false;
      if(ship.heading!==ship.wanted&&now>((ship.lastTurn+100)>>>0)){
        const difference=ship.heading-ship.wanted;let next;
        if(difference>10||(difference<0&&difference>-10))next=ship.heading+1;
        else if((difference>0&&difference<10)||difference< -10)next=ship.heading-1;
        else next=(ship.heading+Math.abs(this.spaceRollingRandom(random)%2))?1:-1; // Original half-turn expression, including its precedence quirk.
        this.spaceRollingHeading(ship,next>19?0:next<0?19:next);ship.lastTurn=now>>>0;changed=true;
      }
      if(ship.stage===5){
        this.spaceRollingMotionTick(ship.target);
        if(now>ship.deadline){this.spaceRollingStage(random,ship,3,now);return changed;}
        if(ship.target.distance<25*65536||now>ship.targetDeadline){
          ship.target.target=[40+Math.abs(this.spaceRollingRandom(random))%(ship.width-80),40+Math.abs(this.spaceRollingRandom(random))%(ship.height-80)];ship.target.follow=null;ship.targetDeadline=(now+4000)>>>0;
        }
        this.spaceRollingWanted(ship);this.spaceRollingMotionTick(ship.body);changed=true;
      }else if(ship.stage===3){
        const r=ship.rect;if(r[0]<ship.width&&r[2]>0&&r[1]<ship.height&&r[3]>0){this.spaceRollingMotionTick(ship.body);this.spaceRollingWanted(ship);}
        else this.spaceRollingStage(random,ship,0,now);changed=true;
      }else if(ship.stage===6){this.spaceRollingStage(random,ship,0,now);changed=true;}
      return changed;
    }
    spaceShipModels(state) {return state.actors.flatMap(s=>[s,...(s.children||[])]);}
    spaceShipId(ship) {return ship.spriteId??ship.factory;}
    spaceShipCreate(factory,width=this.w||640,height=this.h||480) {
      const d=this.data.spaceSource.ships.definitions[factory],size=d.size||[0,0];
      if(d.zoom)return {...this.spaceZoomCreate(factory,1,width,height),weight:d.weight,order:d.order};
      if(d.warp)return this.spaceWarpCreate(width,height);
      if(d.melt)return this.spaceMeltCreate(width,height);
      if(d.rolling)return this.spaceRollingCreate(width,height);
      return {factory,ready:+!d.pending,active:0,weight:d.weight,order:d.order??-1,
        rect:[0,0,...size],vx:0,vy:0,ax:0,ay:0,period:d.period||0,deadline:0,
        flip:d.initialFlip||0,verticalFlip:0,cueSent:0,step:0,borgPhase:0,lamps:[0,0,0,0,0],lampDeadline:0,
        enterprise:d.enterprise?this.enterprise33Create('side'):null};
    }
    spaceShipFlip(random,ship) {
      if(ship.factory===9)return; // Station21 deliberately overrides Flip with an empty method.
      if(ship.factory===3){ship.flip^=1;for(const child of ship.children)child.paintFlip^=1;return;}
      ship.flip=1-ship.flip;if(ship.enterprise)this.enterprise33Flip(ship.enterprise);
      if(ship.factory===7&&this.spaceRandom(random)%2)ship.verticalFlip=1-ship.verticalFlip;
    }
    spaceShipSpawn(random,ship,now,width,height,canPlace=()=>true) {
      if(!ship.ready||ship.active)return false;
      if(ship.factory<2)return this.spaceZoomSpawn(random,ship,now);
      if(ship.factory===3)return this.spaceWarpSpawn(random,ship,now,canPlace);
      if(ship.factory===2)return this.spaceRollingSpawn(random,ship,now);
      if(ship.factory===12)return this.spaceMeltSpawn(random,ship,now,canPlace);
      if(ship.factory===8)return this.spaceBorgSpawn(random,ship,now,width,height,canPlace);
      const id=ship.factory,w=ship.rect[2]-ship.rect[0],h=ship.rect[3]-ship.rect[1],rand=()=>this.spaceRandom(random);
      if(id!==11){if(rand()%2)this.spaceShipFlip(random,ship);ship.deadline=now>>>0;}
      for(let attempt=1;attempt<=5;attempt++){
        let x,y;
        if(id===4){y=rand()%Math.max(1,height-h);x=ship.flip?width:-w;ship.vx=(ship.flip?-2:2)*65536;}
        else if(id===5){y=rand()%Math.max(1,(height-h)>>1);x=ship.flip?width:-w;ship.vx=(ship.flip?-1:1)*65536;}
        else if(id===6){y=rand()%Math.max(1,height-h);x=ship.flip?-w:width;ship.vx=(ship.flip?1:-1)*65536;}
        else if(id===7){if(rand()%2){y=rand()%Math.max(1,height-h);x=ship.flip?-w:width;}
          else{y=ship.verticalFlip?-h:height;x=rand()%Math.max(1,width-w);}}
        else if(id===9){const left=rand()%2;y=rand()%Math.max(1,(height-h)>>1)+(height>>1);x=left?-w:width;
          ship.vx=(16+rand()%16)*(left?4096:-4096);const positive=rand()%2;ship.vy=(rand()%16)*(positive?4096:-4096);}
        else if(id===10){y=rand()%Math.max(1,height-h);x=ship.flip?-w:width;ship.vx=(16+rand()%16)*(ship.flip?4096:-4096);}
        else if(id===11){const left=rand()%2;y=rand()%Math.max(1,height-h-30)+(h>>1)+30;x=left?-w:width+w;ship.pathDirection=left;}
        else return false;
        const rect=[x,y,x+w,y+h],accepted=canPlace(rect);
        // Original tests the attempt counter after CanPlace; even an accepted
        // fifth candidate is rejected. Rejected candidates still consume RNG.
        if(attempt===5)return false;if(!accepted)continue;
        if(id===4)ship.vy=Math.trunc(65536/(1+rand()%10))*(height>=y*2+h?1:-1);
        if(id===7){ship.vx=(ship.flip?1:-1)*65536;ship.vy=(ship.verticalFlip?1:-1)*65536;}
        if(id===10){const positive=rand()%2;ship.vy=(rand()%16)*(positive?1024:-1024);ship.cueSent=0;}
        if(id===11){const end=ship.pathDirection?width+w:-w;ship.path={start:[x,y],end:[end,y],steps:Math.trunc(Math.abs(end-x)/2)+1};ship.step=0;}
        ship.vx|=0;ship.vy|=0;ship.rect=rect;ship.active=1;return true;
      }
      return false;
    }
    spaceFixedSine(angle) {
      const integer=n=>{n=n<<16>>16;let negative=n<0;if(negative)n=-n;n&=255;
        if(n>128){n-=128;negative=!negative;}const value=n===64?65536:this.data.spaceSource.ships.sineHalf[n];return negative?-value:value;};
      const value=integer(angle>>16),difference=(integer((angle>>16)+1)-value)>>8;
      return value+((difference*((angle&65535)>>>8))<<16>>16);
    }
    spaceNomadPoint(path,index) {
      const [x,y]=path.start,[ex,ey]=path.end,n=path.steps,amplitude=path.amplitude??30,span=path.span??640;
      return [x+Math.trunc((ex-x)*index/n),((y<<8)+Math.trunc((ey-y)*index*256/n)
        +((this.spaceFixedSine(Math.trunc(span*index*256/n)<<8)*amplitude)>>8))>>8];
    }
    spaceShipTick(ship,now,width,height,random=null) {
      now=now>>>0;if(!ship.ready)return false;
      if(ship.factory===3){let moved=false;this.spaceWarpTick(ship,now,(_s,change)=>{moved=moved||change;});return moved;}
      if(ship.factory===2){
        if(!random)throw new Error('Rolling actor requires its owning RNG context');
        return this.spaceRollingTick(random,ship,now);
      }
      if(!ship.active)return false;
      if(ship.factory===12){
        if(!random)throw new Error('Melting actor requires its owning library RNG context');
        return this.spaceMeltTick(random,ship,now);
      }
      if(ship.factory<2)return this.spaceZoomTick(ship,now);
      if(ship.factory===8)return this.spaceBorgTick(ship,now,width,height);
      if(ship.factory===11){
        if(ship.step>ship.path.steps){ship.active=0;return true;}
        const [x,y]=this.spaceNomadPoint(ship.path,ship.step++),w=ship.rect[2]-ship.rect[0],h=ship.rect[3]-ship.rect[1];
        ship.rect=[x-(w>>1),y-(h>>1),x-(w>>1)+w,y-(h>>1)+h];return true;
      }
      if(now<=ship.deadline)return false;
      ship.deadline=(now+ship.period)>>>0;ship.ax=(ship.ax+ship.vx)|0;ship.ay=(ship.ay+ship.vy)|0;
      const dx=ship.ax>>16,dy=ship.ay>>16;ship.ax&=65535;ship.ay&=65535;
      ship.rect=ship.rect.map((v,i)=>(v+(i%2?dy:dx))<<16>>16);
      const r=ship.rect;if(!(r[0]<width&&r[2]>0&&r[1]<height&&r[3]>0))ship.active=0;
      return true;
    }
    spaceCometSound(ship,width) {
      if(ship.factory!==10||!ship.active||ship.cueSent)return false;
      if(ship.flip?ship.rect[2]>120:ship.rect[0]<width-120){ship.cueSent=1;return true;}
      return false;
    }
    spaceZoomCreate(factory,memory,width,height) {
      // SPACE12/19 supply the endpoint rectangles;24:14d0 constructs the
      // fourteen Q16 size/center steps. Raster banks are qualified separately.
      const bounds=this.data.groups['3000'].frameRects[String(factory?3001:3002)],w=bounds[2]-bounds[0],h=bounds[3]-bounds[1],
        smallH=Math.trunc(h*20/w),sx=Math.trunc((width-20)/2),sy=Math.trunc((height-smallH)/2),
        tw=w+(w>>(factory?1:2)),th=h+(h>>(factory?1:2));
      let tx=Math.trunc((width-tw)/2),ty=Math.trunc((height-th)/2);
      if(factory)ty+=height>>1;else{tx+=width>>2;ty-=height>>1;}
      const initial=[20,smallH,sx+10,sy+(smallH>>1)],end=[tw,th,tx+(tw>>1),ty+(th>>1)],
        value=initial.map(v=>v*65536),velocity=[0,0,0,0],step=end.map((v,i)=>Math.trunc((v-initial[i])*131072/182)),frames=[];
      for(let i=0;i<14;i++){
        const [fw,fh,cx,cy]=value.map(v=>v>>16),x=cx-(fw>>1),y=cy-(fh>>1);frames.push([x,y,x+fw,y+fh]);
        for(let j=0;j<4;j++){velocity[j]=(velocity[j]+step[j])|0;value[j]=(value[j]+velocity[j])|0;}
      }
      return{factory,memory,width,height,frames,ready:0,active:0,frame:0,deadline:0,offset:0,pendingFlip:0,
        flipLoading:0,loaded:memory?0:1,progress:memory?0:28,direction:0,rect:frames[13].slice()};
    }
    spaceZoomLoad(ship) {
      // Cached image/mask copies alternate for26 callbacks, then readiness
      // becomes true. Flipping processes one complete frame per callback.
      if(!ship.loaded){
        if(ship.flipLoading){
          if(ship.memory&&ship.progress<14)ship.progress++;
          else{ship.loaded=1;ship.flipLoading=0;ship.direction^=1;}
        }else if(ship.progress<26)ship.progress++;else ship.loaded=1;
      }
      ship.ready=ship.loaded;
    }
    spaceZoomSpawn(random,ship,now) {
      if(!ship.ready||ship.active)return false;
      if(ship.factory===0){
        if(ship.pendingFlip)ship.pendingFlip=0;
        else if(this.spaceRandom(random)%2){
          ship.frames=ship.frames.map(r=>[ship.width-r[2],r[1],ship.width-r[0],r[3]]);
          ship.pendingFlip=1;ship.loaded=0;ship.flipLoading=1;ship.progress=0;ship.ready=0;return false;
        }
      }
      const a=ship.frames[0],b=ship.frames[13],w=ship.factory?b[2]-b[0]:Math.max(a[2],b[2])-Math.min(a[0],b[0]);
      ship.offset=this.spaceRandom(random)%w-(w>>1);ship.frame=0;ship.deadline=now>>>0;
      ship.rect=a.map((v,i)=>v+(i%2?0:ship.offset));ship.active=1;return true;
    }
    spaceZoomTick(ship,now) {
      if(!ship.active||now<ship.deadline)return false;
      ship.deadline=(now+100)>>>0;
      if(++ship.frame===14)ship.active=0;else ship.rect=ship.frames[ship.frame].map((v,i)=>v+(i%2?0:ship.offset));
      return true;
    }
    spaceBorgSpawn(random,ship,now,width,height,canPlace) {
      const w=ship.rect[2]-ship.rect[0],h=ship.rect[3]-ship.rect[1],rand=()=>this.spaceRandom(random);
      // SPACE5:0371 retains the previous frame's dimensions and phase. The
      // first Sprite rectangle is deliberately empty in the original ctor.
      for(let attempt=1;attempt<=5;attempt++){
        const y=rand()%Math.max(1,height-h),left=rand()%2,x=left?-w:width;
        ship.vx=left?1:-1;ship.vy=rand()%2?(rand()%2?-1:1):0;
        const rect=[x,y,x+w,y+h],accepted=canPlace(rect);if(attempt===5)return false;if(!accepted)continue;
        ship.deadline=now>>>0;ship.rect=rect;ship.active=1;return true;
      }
      return false;
    }
    spaceBorgTick(ship,now,width,height) {
      if(now<ship.deadline)return false;
      ship.borgPhase=(ship.borgPhase+1)%3;
      const d=this.data.spaceSource.ships.definitions[8].frames,
        size=d[ship.borgPhase].size,jitter=this.data.spaceSource.ships.borgJitter[ship.borgPhase],
        x=ship.rect[0]+ship.vx+jitter[0],y=ship.rect[1]+ship.vy+jitter[1],r=[x,y,x+size[0],y+size[1]];
      if(r[2]<-20||r[0]>width+20||r[1]>height+20||r[3]<-20)ship.active=0;else ship.rect=r;
      ship.deadline=(now+100)>>>0;return true;
    }
    spaceNomadLamps(random,ship,now) {
      if(now<=ship.lampDeadline)return;
      ship.lampDeadline=(now+300)>>>0;
      ship.lamps=ship.lamps.map(()=>this.spaceRandom(random)%2?1+this.spaceRandom(random)%4:0);
    }
    spaceChooseShip(random,actors,raw,now,deadline) {
      if(!raw||now<=deadline)return -1;
      const active=actors.filter(s=>s.active).length,ready=actors.filter(s=>s.ready).length;
      if(Math.trunc(raw/10)<=active||ready<=active)return -1;
      const weight=s=>s.ready&&!s.active?s.weight:0,total=actors.reduce((n,s)=>n+weight(s),0);if(!total)return -1;
      let choice=this.spaceRandom(random)%total;
      for(let i=0;i<actors.length;i++){const w=weight(actors[i]);if(w>choice)return i;choice-=w;}
      return -1;
    }
    spaceShipPaint(g,ship,random,now,advance=false) {
      if(!ship.active)return;
      const d=this.data.spaceSource.ships.definitions[ship.factory],r=ship.rect;
      if(d.zoom){this.indexedCanvasRop(g,this.spaceZoomRaster(ship),r[0],r[1],!!ship.direction);return;}
      if(d.warp){this.indexedCanvasRop(g,this.spaceWarpRaster(ship),r[0],r[1],!!(ship.warpPart?ship.paintFlip:ship.flip));return;}
      if(d.melt){this.spaceMeltPaint(g,ship);return;}
      if(d.rolling){const image=this.images[String(2000+Math.max(0,ship.heading))];if(image)g.drawImage(image,r[0],r[1]);return;}
      if(ship.factory===8&&(r[0]>=r[2]||r[1]>=r[3]))return;
      if(ship.factory===8){this.indexedCanvasRop(g,this.spaceBorgRaster(ship),r[0],r[1]);return;}
      if(ship.factory===11&&advance)this.spaceNomadLamps(random,ship,now);
      let image;
      if(ship.enterprise){
        if(advance)this.enterprise33Commands(ship.enterprise,now,0,0,0);
        image=this.enterprise33Frame('side',ship.enterprise.phase,!!ship.flip,true);
      }else image=this.images[d.art];
      if(!image)return;
      g.save();g.imageSmoothingEnabled=false;g.translate(r[0],r[1]);
      if(!ship.enterprise){if(ship.flip!==(d.initialFlip||0)){g.translate(d.size[0],0);g.scale(-1,1);}if(ship.verticalFlip){g.translate(0,d.size[1]);g.scale(1,-1);}}
      g.drawImage(image,0,0);g.restore();
      if(ship.factory===11)for(let i=0;i<5;i++){
        const lamp=this.data.spaceSource.ships.nomadLamps[i].rect,c=this.data.spaceSource.ships.nomadColours[ship.lamps[i]];
        g.fillStyle=`rgb(${c[0]},${c[1]},${c[2]})`;g.fillRect(r[0]+lamp[0],r[1]+lamp[1],lamp[2]-lamp[0],lamp[3]-lamp[1]);
      }
    }
    spaceShipsCreate(sky) {
      return {seed:sky.seed,customSeed:sky.customSeed,librarySeed:1,width:sky.width,height:sky.height,clock:0,accum:0,deadline:0,serial:0,
        actors:sky.order.map(id=>this.spaceShipCreate(id,sky.width,sky.height)),background:{maximum:this.data.spaceSource.ships.spriteMaximum.slice(),pending:0,restore:1,sprites:[]}};
    }
    spaceShipDrawTick(state,ship,now) {
      if(ship.factory===11)this.spaceNomadLamps(state,ship,now);
      if(ship.enterprise)this.enterprise33Commands(ship.enterprise,now,0,0,0);
    }
    spaceShipsValidate(state,now,request=null) {
      return this.tholianBackgroundValidate(state.background,event=>{
        if(event.kind==='sprite'&&(event.slot===8||event.slot===12)){
          const ship=this.spaceShipModels(state).find(s=>this.spaceShipId(s)===event.id);if(ship?.active)this.spaceShipDrawTick(state,ship,now);
        }
      },request);
    }
    spaceShipMovement(state,ship,moved,now) {
      const background=state.background,index=background.sprites.findIndex(s=>s.id===this.spaceShipId(ship));
      if(index>=0){
        if(!ship.active){this.spaceShipsValidate(state,now,{rect:background.sprites[index].rect.slice(),exclude:index,drawExcluded:0});background.sprites.splice(index,1);}
        else if(moved)this.tholianBackgroundSprite(background,index,'moveTo',ship.rect);
      }
    }
    spaceShipsTick(state,now,raw) {
      const background=state.background;
      // Original main2 updates each constructor slot, then validates the
      // background immediately. Draw-side RNG therefore follows dirty merges,
      // clipped callbacks and source list order, not a separate render loop.
      for(const ship of state.actors){
        if(ship.factory<2)this.spaceZoomLoad(ship);
        if(!ship.ready)continue;
        if(ship.factory===3)this.spaceWarpTick(ship,now,(s,moved)=>this.spaceShipMovement(state,s,moved,now));
        else this.spaceShipMovement(state,ship,this.spaceShipTick(ship,now,state.width,state.height,state),now);
        if(this.spaceCometSound(ship,state.width))this.cue(1007);
        this.spaceShipsValidate(state,now);
      }
      const chosen=this.spaceChooseShip(state,state.actors,raw,now,state.deadline);
      if(chosen>=0){
        const ship=state.actors[chosen],intersects=(a,b)=>a[0]<b[2]&&a[2]>b[0]&&a[1]<b[3]&&a[3]>b[1];
        if(this.spaceShipSpawn(state,ship,now,state.width,state.height,r=>this.spaceShipModels(state).every(other=>!other.active||!intersects(r,other.rect)))){
          //11 starts its parent, large child, then small child. Equal-order
          // insertion reverses those children in the original foreground list.
          for(const actor of [ship,...(ship.children?[ship.children[1],ship.children[0]]:[])].filter(s=>s.active)){
            actor.serial=++state.serial;const rect=actor.rect.slice(),sprite={id:this.spaceShipId(actor),rect,next:rect.slice(),size:[rect[2]-rect[0],rect[3]-rect[1]],
              image:1,hidden:1,restore:1,saved:1,resize:0,move:1,selected:0};
            const at=background.sprites.findIndex(s=>this.spaceShipModels(state).find(a=>this.spaceShipId(a)===s.id).order<=actor.order);
            background.sprites.splice(at<0?background.sprites.length:at,0,sprite);background.pending=1;
          }
        }
        // The original schedules the next opportunity after the attempt,
        // including an unsuccessful collision/reload admission.
        state.deadline=raw<40?(now+5000+this.spaceRandom(state)%20000)>>>0:now>>>0;
      }
    }
    space(g,dt) {
      if(this.stateTime>this.duration('redraw-every',600)){this.people=[];this.lastSpaceSky=null;this.stateTime=0;}
      const nebulae=clamp(Number(this.setting('nebulae','3'))||0,0,10),width=Math.round(this.w),height=Math.round(this.h);
      const key=[width,height,nebulae].join(':');
      if(this.lastSpaceSky?.key!==key){
        const state=this.spaceGenerateSky(Math.floor(Math.random()*65536),width,height,nebulae);
        const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
        const sky=canvas.getContext('2d');sky.imageSmoothingEnabled=false;this.spacePaintSky(sky,state);
        const output=document.createElement('canvas');output.width=width;output.height=height;
        this.lastSpaceSky={key,canvas,output,state,ships:this.spaceShipsCreate(state)};
      }
      const state=this.lastSpaceSky.ships,raw=clamp(Number(this.setting('ships','3'))||0,0,10)*10;
      state.accum+=clamp(dt,0,.25)*1000;
      const period=this.data.spaceSource.ships.callbackMilliseconds;
      while(state.accum>=period-1e-8){state.accum-=period;state.clock+=period;this.spaceShipsTick(state,state.clock,raw);}
      const output=this.lastSpaceSky.output.getContext('2d');output.imageSmoothingEnabled=false;output.drawImage(this.lastSpaceSky.canvas,0,0);
      for(let i=state.background.sprites.length-1;i>=0;i--){const id=state.background.sprites[i].id,ship=this.spaceShipModels(state).find(s=>this.spaceShipId(s)===id);this.spaceShipPaint(output,ship,state,state.clock);}
      g.drawImage(this.lastSpaceSky.output,0,0);
    }
    final_frontier(g,dt) {
      if(this.firstFrontierState?.layer!==this.layer){
        this.firstFrontierEnter(1);this.firstFrontierState.duration=11.15;
      }
      let remaining=dt;
      // FRONTIER 9:139b rejects the previous rand()%5 selection. States 0/1
      // prepare resources over a moving starfield; they are not a fixed movie.
      for(let transitions=0;transitions<16;transitions++){
        const state=this.firstFrontierState,advance=Math.min(remaining,state.duration-state.age);
        state.age+=advance;remaining-=advance;
        if(state.age<state.duration)break;
        if(state.kind==='stars' && state.target===1)this.firstFrontierEnter(1,true);
        else this.firstFrontierEnter(this.firstFrontierChoose(state.selection));
        if(remaining<=0)break;
      }
      const state=this.firstFrontierState;
      // Original MODULE2 ran on the CPU-bound Win16 idle loop, with no frame
      // budget. Normalize frame-dependent motion to20Hz on modern displays;
      // this is a compatibility policy, not a claimed historical hardwareHz.
      // Scene clocks and the28ms flyby below still use their original timers.
      state.motionPending=(state.motionPending||0)+clamp(dt,0,.25);
      const ticks=Math.floor((state.motionPending+1e-9)/.05);
      state.motionPending-=ticks*.05;
      for(let tick=0;tick<ticks;tick++){
        state.motionClock=(state.motionClock||0)+.05;
        if(state.kind==='partial'){
          const age=state.age;state.age=state.motionClock;this.firstFrontierMoveSide(state);state.age=age;
        }
      }
      this.firstFrontierStarfield(g,ticks);
      if(state.kind==='flyby'){
        const index=Math.min(29,Math.floor(state.age/.028)),frame=this.firstFrontierFlybyFrames()[index];
        const start=index<15?this.w/2:state.flip?this.w:0;
        const end=index<15?state.flip?0:this.w:this.w/2;
        const part=index%15,cx=start+Math.trunc((end-start)*part/15);
        const y0=index<15?this.h/2:this.h/4,y1=index<15?this.h/4:this.h/2;
        const cy=y0+Math.trunc((y1-y0)*part/15),image=this.images[String(frame.id)];
        if(image){g.save();g.translate(cx,cy);if(state.flip)g.scale(-1,1);g.drawImage(image,-frame.w/2,-frame.h/2,frame.w,frame.h);g.restore();}
      } else if(state.kind==='title'){
        if(this.flag('show-title',true))this.draw(g,1880,this.w/2,this.h*.75);
      } else if(state.kind==='partial' || state.kind==='crescent'){
        const crescent=state.kind==='crescent';
        // XGlobe::SpinGlobe subtracts one texture column per DrawFrame,
        // not degrees/second. Preserve that frame-dependent original behavior.
        if(this.flag('spin-planets'))state.angle=(state.angle+ticks*(crescent&&!state.flip?1:-1)+512)%512;
        const id=crescent?2011:2010,key=id+':'+Math.floor(state.angle);
        if(state.key!==key){state.key=key;state.canvas=this.firstFrontierGlobe(id,Math.floor(state.angle),crescent);}
        if(state.canvas)g.drawImage(state.canvas,state.x,state.y);
        //5:0475/0610 uses XEnterprise::DrawFront, whose shared1810/frame1
        // is1811. The blurry1803 belongs only to the flyby receding sequence.
        if(crescent)this.draw(g,1811,state.shipX+90,state.shipY+41,{flip:state.flip});
        else {
          const x=state.shipLeft;
          this.draw(g,1810,x+(state.flip?0:5)+121,state.shipY+37.5,{flip:state.flip});
          if(x>this.w || x+247<0)this.firstFrontierEnter(this.firstFrontierChoose(2));
        }
      }
      // FRONTIER 9:0a52 loads (1000,5) and plays it once during startup.
      if(!this.frontierSoundStarted){this.frontierSoundStarted=true;this.cue(1005);}
    }
    firstFrontierChoose(previous) {
      // Preserve the original Borland sequence and rejection draws. Control0
      // also rejects title state4 (FRONTIER8:0010).
      let choice;
      do{choice=this.firstFrontierRandom()%5;}while(choice===previous || choice===4&&!this.flag('show-title',true));
      return choice;
    }
    firstFrontierRandom() {
      // FRONTIER1:03e8/03fb seeds with a16-bit timer then uses Borland rand.
      // A fresh browser seed preserves stochastic starts; tests may set it.
      this.firstFrontierSeed=(Math.imul(this.firstFrontierSeed??Math.floor(Math.random()*65536),0x15a4e35)+1)>>>0;
      return this.firstFrontierSeed>>>16&32767;
    }
    firstFrontierStarfield(g,ticks=1) {
      // Original callbacks7:0298/035f move stars in integer perspective;
      // partial mode retains a stationary backdrop. Crescent5:0780/0ad0
      // instead scrolls Q16 stars horizontally at a latitude-dependent speed.
      g.fillStyle='#000';g.fillRect(0,0,this.w,this.h);
      const colours=['#ffff66','#aaaaaa','#ffffff','#ff9966'];
      const state=this.firstFrontierState,kind=state?.kind||'stars';
      if(this.firstFrontierStarLayer!==this.layer){this.firstFrontierStarLayer=this.layer;this.firstFrontierStars=null;}
      if(!this.firstFrontierStars)this.firstFrontierStars=Array.from({length:50},()=>this.firstFrontierNewStar(kind));
      for(let tick=0;tick<ticks;tick++){
        for(let index=0;index<this.firstFrontierStars.length;index++){
          const star=this.firstFrontierStars[index];
          if(kind==='crescent'){
            star.fixedX+=star.velocity;star.x=Math.floor(star.fixedX/65536);
            if(star.x<0 || star.x>=this.w)this.firstFrontierStars[index]=this.firstFrontierNewStar(kind,true);
          } else if(kind!=='partial')this.firstFrontierMoveStar(star,kind==='title'?400:800);
        }
      }
      for(const point of this.firstFrontierStars){g.fillStyle=colours[point.colour];g.fillRect(point.x,point.y,1,1);}
    }
    firstFrontierNewStar(kind,atEdge=false,draw) {
      const random=draw?()=>Math.floor(draw()*32768):()=>this.firstFrontierRandom();
      const integer=max=>random()%Math.max(1,Math.floor(max));
      let x=integer(this.w),y=integer(this.h);
      if(kind==='partial')while((x-(this.firstFrontierState.x+128))**2+(y-(this.firstFrontierState.y+128))**2<128**2){x=integer(this.w);y=integer(this.h);}
      if(kind==='crescent')y=clamp(Math.floor(this.h)-y,0,Math.floor(this.h)-1);
      const star={x,y,dx:x-Math.floor(this.w/2),dy:y-Math.floor(this.h/2),z:kind==='title'?400:800,speed:(integer(32768)&2)+1,colour:integer(4)};
      if(kind==='crescent'){
        const sine=this.data.frontierProjection?.sineQ16;
        const velocity=(sine?.[Math.floor(y*64/this.h)]??0)*2+32768;
        const flip=this.firstFrontierState?.flip;
        if(atEdge)star.x=flip?0:Math.floor(this.w)-1;
        star.fixedX=star.x*65536;star.velocity=flip?velocity:-velocity;
      }
      return star;
    }
    firstFrontierMoveStar(star,maxZ) {
      star.z-=star.speed;
      if(star.z!==0){
        star.x=Math.trunc(star.dx*maxZ/star.z)+Math.floor(this.w/2);
        star.y=Math.trunc(star.dy*maxZ/star.z)+Math.floor(this.h/2);
      }
      if(star.z===0 || star.x<0 || star.x>=this.w || star.y<0 || star.y>=this.h)Object.assign(star,this.firstFrontierNewStar(this.firstFrontierState?.kind||'stars'));
    }
    firstFrontierMoveSide(state) {
      //11:08ec-09af: one move after50ms. Ten repeatedly late updates raise
      // speed by one, capped at3; a timely update clears the late counter.
      const now=Math.floor(state.age*1000+1e-6),last=Math.floor(state.lastMove*1000+1e-6);
      if(now<=last+50)return;
      if(now>last+(state.sideSpeed+1)*50){if(state.lateMoves++>8){state.lateMoves=0;state.sideSpeed=Math.min(3,state.sideSpeed+1);}}
      else state.lateMoves=0;
      state.shipLeft+=(state.flip?-1:1)*state.sideSpeed;state.lastMove=state.age;
    }
    firstFrontierEnter(selection,ready=false,draw) {
      const random=draw?()=>Math.floor(draw()*32768):()=>this.firstFrontierRandom();
      const integer=max=>random()%Math.max(1,Math.floor(max));
      this.firstFrontierFlips ||= {flyby:false,partial:false,crescent:false};
      const family=selection===2?'partial':selection===3?'crescent':'flyby';
      if((selection>1 || ready) && integer(2))this.firstFrontierFlips[family]=!this.firstFrontierFlips[family];
      const state={layer:this.layer,selection,age:0,flip:this.firstFrontierFlips[family]};
      if(selection<2 && !ready){state.kind='stars';state.target=selection;state.duration=6.15;}
      else if(selection===1){state.kind='flyby';state.duration=30*.028;}
      else if(selection===2){
        state.kind='partial';state.duration=Infinity;state.shipLeft=state.flip?this.w:-247;
        state.sideSpeed=1;state.lateMoves=0;state.lastMove=-.051;
        state.x=integer(Math.floor(this.w/2)-128)>>1;state.y=this.h-50;
        const half=Math.floor((state.y-75)/2);state.shipY=half+integer(half);
        state.angle=integer(360);
      } else if(selection===3){
        state.kind='crescent';state.duration=15;
        state.x=integer(this.w-(256+180-80))+(state.flip?0:80);state.y=200;
        state.shipX=state.flip?state.x+256-80:state.x-180+80;state.shipY=200-82+20;
        state.angle=integer(360);
      } else {state.kind='title';state.duration=20;}
      this.firstFrontierState=state;
      if(state.kind!=='flyby')this.firstFrontierStars=null;
      return state;
    }
    firstFrontierFlybyFrames() {
      if(this.firstFrontierFrames)return this.firstFrontierFrames;
      const frames=[],sizes=[1800,1801,1802,1803,1804].map(id=>this.data.bitmaps[String(id)]);
      // FRONTIER 10:16b1-18fe constructs 30 bounds using Q16 increments.
      for(let group=0;group<2;group++){
        const a=sizes[group],b=sizes[group+1];
        const dw=Math.trunc((b.w-a.w)*65536/5),dh=Math.trunc((b.h-a.h)*65536/5);
        let w=a.w*65536-(group?0:2*dw),h=a.h*65536-(group?0:2*dh);
        for(let i=0;i<8;i++,w+=dw,h+=dh)frames[group*7+i]={id:1800+group,w:Math.floor(w/65536),h:Math.floor(h/65536)};
      }
      const dw=Math.trunc((sizes[3].w-sizes[4].w)*65536/7),dh=Math.trunc((sizes[3].h-sizes[4].h)*65536/7);
      let w=sizes[3].w*65536+4*dw,h=sizes[3].h*65536+4*dh;
      for(let i=0;i<15;i++,w-=dw,h-=dh)frames[15+i]={id:i<12?1803:1804,w:Math.floor(w/65536),h:Math.floor(h/65536)};
      // The loading code scales each family from its middle frame (indices
      // 2,7,12), avoiding repeated scaling of previously scaled images.
      for(let i=0;i<15;i++)frames[i].id=1800+Math.floor(i/5);
      return this.firstFrontierFrames=frames;
    }
    firstFrontierGlobe(id,angle,crescent) {
      const image=this.images[String(id)];if(!image)return null;
      const projection=this.data.frontierProjection?.[crescent?'crescent':'partial'];
      if(!projection)return null;
      this.firstFrontierTextures ||= {};
      if(!this.firstFrontierTextures[id]){
        const canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height;
        const ctx=canvas.getContext('2d');ctx.drawImage(image,0,0);this.firstFrontierTextures[id]=ctx.getImageData(0,0,image.width,image.height);
      }
      const source=this.firstFrontierTextures[id],canvas=document.createElement('canvas');
      canvas.width=projection.w;canvas.height=projection.h;
      const ctx=canvas.getContext('2d'),pixels=ctx.createImageData(canvas.width,canvas.height);
      // The original star callbacks hide points inside the planet's circle,
      // including its unlit side, while retaining stars beyond its limb.
      if(crescent)for(let y=0;y<256;y++)for(let x=0;x<256;x++)if((x-128)**2+(y-128)**2<128**2)pixels.data[(y*256+x)*4+3]=255;
      const spin=((Math.trunc(angle)%512)+512)%512;
      // Exact discrete sampling from original XGlobe UV tables and the three
      // CIRC masks. No trigonometric reprojection or invented light direction.
      for(let i=0;i<projection.pixels.length;i+=3){
        const to=projection.pixels[i]*4;
        let tx=(projection.pixels[i+1]+spin)%512,ty=projection.pixels[i+2];
        //5:0f8a-1058 duplicates the128-row original then flips its lower
        // half in both axes to construct the512x256 source map.
        if(crescent && ty>=128){tx=511-tx;ty=255-ty;}
        const from=(ty*source.width+tx)*4;
        pixels.data[to]=source.data[from];pixels.data[to+1]=source.data[from+1];pixels.data[to+2]=source.data[from+2];pixels.data[to+3]=255;
      }
      ctx.putImageData(pixels,0,0);return canvas;
    }
    spockPathCreate(start,end,waves=1,step=this.data.spockSource.path.spacing) {
      // Original4:29d9/2ac2: integer cubic-free easing and table sine.
      // The caller supplies constructor endpoints; no guessed release direction.
      const word=value=>value<<16>>16,{amplitude}=this.data.spockSource.path,spacing=word(step);
      return {start:start.map(word),end:end.map(word),steps:Math.abs(Math.trunc(word(start[0]-end[0])/spacing))+1,amplitude,waves:word(waves)};
    }
    spockPathPoint(path,index,mode,out) {
      if(index>path.steps)return 1; // Original leaves the output point untouched.
      const word=value=>value<<16>>16,div=(a,b)=>Math.trunc((a|0)/(b|0))|0,mul=Math.imul,
        base=(a,b)=>{
          const delta=word(b-a),numerator=mode===0?mul(delta,index):mode===-1?mul(mul(delta,index),index):mul(mul(delta,index),path.steps*2-index),
            denominator=mode===0?path.steps:mul(path.steps,path.steps);
          return word(a+div(numerator,denominator));
        };
      let angle=word(div(mul(word(path.waves<<7),index),path.steps)),negative=angle<0;
      if(negative)angle=-angle;angle&=255;
      if(angle>128){angle-=128;negative=!negative;}
      let sine=angle===64?65536:this.data.spockSource.path.sineHalf[angle];if(negative)sine=-sine;
      out[0]=base(path.start[0],path.end[0]);
      out[1]=word(base(path.start[1],path.end[1])+div(sine,div(65536,path.amplitude)));return 0;
    }
    spockPhaserPositionReady(state) {
      // Original8:1640: avoid repeating a shot from the same place, and keep
      // 150 pixels of space on the facing side. This is unrelated to flowers.
      if(!state.present)return 1;
      if(state.x===state.lastPhaserPoint[0]&&state.y===state.lastPhaserPoint[1])return 0;
      const word=n=>n<<16>>16,facing=state.facing??state.direction;
      if(facing===1&&state.x>word(state.viewport[2]-150))return 0;
      if(facing===-1&&state.x<word(state.viewport[0]+150))return 0;return 1;
    }
    spockDirectorChoose(state,now,events=[]) {
      // SPOCK5:1203 normal selection branch. Actor construction/readiness
      // remain explicit contracts until their individual controllers land.
      now>>>=0;if(state.blocked||state.drawingBlocked||now<state.deadline)return 0;
      events.push('cleanup');
      const environment=state.environmentRect??state.viewport;
      if(state.interactive&&environment&&environment[0]!==environment[2]&&environment[1]!==environment[3]){
        // Source5:127e–1323: CapsLock poses an absent Spock, otherwise
        // tracks the cursor every150ms without changing selector history.
        if(!state.present){this.spockPlace(state);events.push('clear',['pose',0,0],['transport']);state.present=1;}
        else{state.deadline=(now+150)>>>0;events.push(['begin','screen'],['look',...state.cursor],['end','screen']);}
        return 1;
      }
      const random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      if(random()%2&&!state.present)events.push('scan');
      state.deadline=(now+500)>>>0;if(!state.present)events.push('clear');
      const actions=[1,0,6,7,2,5,3,4,8,11,12],historyLengths=[7,13,0,2,8,1,10,7,18,15,18],
        constructors={0:'8:0e05',1:'8:12a1',2:'7:0000',3:'7:0f56',4:'7:19a5',5:'7:0a29',6:'8:0168',7:'8:16cd',8:'7:24fc',11:'8:0168',12:'7:2f44'};
      let seen=0;
      for(let attempts=0;attempts<1024;attempts++){
        let choice=random()%11;if(!state.present&&random()%2)choice=2;
        seen|=1<<choice;if(seen===2047&&state.history[0]===-1)throw new Error('Original Spock encounter selection exhausted (0x603)');
        const action=actions[choice];state.current=action;
        let reject=([0,1,5,7].includes(choice)&&state.facing===1&&!!state.present)||
          (choice===1&&!!state.present)||(choice===3&&!(state.phaserPositionReady??state.flowerReady))||
          (choice===5&&!state.present)||(choice===9&&!!state.present);
        if(choice===6&&random()%2)reject=true;
        if(state.history.slice(0,historyLengths[choice]).includes(action))reject=true;
        if(reject)continue;
        events.push('construct:'+constructors[action]);state.previous=action;
        state.history=[action,...state.history.slice(0,19)];return 1;
      }
      throw new Error('Spock encounter selection exceeded bounded retry budget');
    }
    spockPaletteCreate(data) {
      if(!data.profileId||data.mapPalette.length!==246||data.canonical.length!==256||data.displayPalette.length!==256)throw new Error('Incomplete original Spock device palette');
      return {paletteId:data.profileId,palette:data.displayPalette,map:data.mapPalette,canonical:data.canonical,colors:new Map()};
    }
    spockPaletteIndex(profile,rgb) {
      if(rgb.length!==3||rgb.some(value=>!Number.isInteger(value)||value<0||value>65535))throw new RangeError('Original Spock color requires RGB16 WORDs');
      const r=rgb[0]>>>8,g=rgb[1]>>>8,b=rgb[2]>>>8,key=(r<<16)|(g<<8)|b;let result=profile.colors.get(key);
      if(result!==undefined)return result;
      // Actual Canvas.ColorToIndex uses the246-entry hMap, not raw PAL2 or
      // the physical256-entry display table. The first equally near color wins.
      let best=Infinity,index=0;
      for(let i=0;i<246;i++){
        const c=profile.map[i],dr=r-c[0],dg=g-c[1],db=b-c[2],distance=dr*dr+dg*dg+db*db;
        if(distance<best){best=distance;index=i;}
      }
      result=index===0?0:index===245?255:index+9;profile.colors.set(key,result);return result;
    }
    spockPaletteQuantize(profile,rgb) {
      // IndexToColor is a canonical RGB16 query. Reserved physical slots have
      // different RGB values, so never substitute the display palette here.
      return profile.canonical[this.spockPaletteIndex(profile,rgb)].slice();
    }
    spockPenMode(mode) {
      // Actual AD_MOD14:05f7 /17:0ad1 selects these Windows ROP2 codes.
      const code=[13,9,7,12,4,3,10,15][mode];if(code===undefined)throw new RangeError('Invalid original Spock pen mode');return code;
    }
    spockCopyMode(mode) {
      // Actual AD_MOD21:038a has its own transfer-mode table; modes2/6
      // exchange XOR/XNOR compared with DeviceContext's pen table.
      const code=[0x00cc0020,0x008800c6,0x00990066,0x00bb0226,0x00330008,0x00220326,0x00660046,0x00ee0086][mode];
      if(code===undefined)throw new RangeError('Invalid original Spock copy mode');return code;
    }
    spockRop2(mode,source,destination) {
      // Windows ROP2 code-1 is its two-input truth table. Operate on device
      // indices, preserving indexed-DDB behavior for masks and inversion.
      const truth=this.spockPenMode(mode)-1,p=source&255,d=destination&255;
      return ((truth&1?~p&~d:0)|(truth&2?~p&d:0)|(truth&4?p&~d:0)|(truth&8?p&d:0))&255;
    }
    spockRasterSurface(width,height,paletteId,fill=0) {
      if(!Number.isInteger(width)||!Number.isInteger(height)||width<0||height<0||width>8192||height>8192||!paletteId)throw new RangeError('Invalid original Spock raster surface');
      return {width,height,paletteId,indices:new Uint8Array(width*height).fill(fill&255),origin:[0,0],pen:0,mode:0};
    }
    spockRasterFromRgba(width,height,rgba,profile) {
      if(rgba.length!==width*height*4||profile.palette.length!==256)throw new Error('Spock background requires a complete device palette and RGBA image');
      const surface=this.spockRasterSurface(width,height,profile.paletteId);surface.rgba=new Uint8ClampedArray(rgba);surface.modified=new Uint8Array(width*height);
      surface.unquantized=new Uint8Array(width*height).fill(1);surface.profile=profile;
      // A modern screenshot has no Windows device indices. Keep its RGBA
      // intact and defer the explicit nearest-display-color compatibility
      // policy until an indexed operation actually reads a destination pixel.
      return surface;
    }
    spockRasterIndex(surface,p) {
      if(!surface.unquantized?.[p])return surface.indices[p];
      const profile=surface.profile;
      if(!profile.rgbCache){
        profile.rgbCache=new Map();profile.palette.forEach((rgb,index)=>{const key=(rgb[0]<<16)|(rgb[1]<<8)|rgb[2];if(!profile.rgbCache.has(key))profile.rgbCache.set(key,index);});
      }
      const i=p*4,r=surface.rgba[i],g=surface.rgba[i+1],b=surface.rgba[i+2],key=(r<<16)|(g<<8)|b;let index=profile.rgbCache.get(key);
      if(index===undefined){
        let best=Infinity;
        for(let j=0;j<256;j++){const c=profile.palette[j],dr=c[0]-r,dg=c[1]-g,db=c[2]-b,distance=dr*dr+dg*dg+db*db;if(distance<best){best=distance;index=j;}}
        profile.rgbCache.set(key,index);
      }
      surface.indices[p]=index;surface.unquantized[p]=0;return index;
    }
    spockRasterRgba(surface,profile,output=new Uint8ClampedArray(surface.width*surface.height*4)) {
      if(surface.paletteId!==profile.paletteId||output.length!==surface.indices.length*4)throw new Error('Spock output requires the matching device palette');
      if(surface.rgba)output.set(surface.rgba);
      for(let p=0;p<surface.indices.length;p++){
        if(surface.rgba&&surface.modified[p]===0)continue;
        const i=p*4,rgb=profile.palette[surface.indices[p]];output[i]=rgb[0];output[i+1]=rgb[1];output[i+2]=rgb[2];output[i+3]=255;
      }
      return output;
    }
    spockRasterClip(surface,rect) {
      const clip=surface.clip??[0,0,surface.width,surface.height];
      return [Math.max(0,clip[0],rect[0]),Math.max(0,clip[1],rect[1]),Math.min(surface.width,clip[2],rect[2]),Math.min(surface.height,clip[3],rect[3])];
    }
    spockRasterSprite(target,source,x,y,flipX=false,flipY=false) {
      if(!source.paletteId||target.paletteId!==source.paletteId)throw new Error('Spock sprite requires one declared device palette');
      if(!Number.isInteger(x)||!Number.isInteger(y)||source.indices.length!==source.width*source.height||source.mask.length!==source.indices.length)throw new Error('Spock sprite requires integer geometry and complete planes');
      x+=target.origin[0];y+=target.origin[1];const [left,top,right,bottom]=this.spockRasterClip(target,[x,y,x+source.width,y+source.height]);
      for(let dy=top;dy<bottom;dy++)for(let dx=left;dx<right;dx++){
        const sx=flipX?source.width-1-(dx-x):dx-x,sy=flipY?source.height-1-(dy-y):dy-y,s=sy*source.width+sx,p=dy*target.width+dx;
        if(source.mask[s]===255&&source.indices[s]===0)continue;
        target.indices[p]=((source.mask[s]?this.spockRasterIndex(target,p):0)&source.mask[s])|source.indices[s];
        if(target.unquantized)target.unquantized[p]=0;if(target.modified)target.modified[p]=1;
      }
      return target;
    }
    spockRasterPoint(surface,point) {
      const x=point[0]+surface.origin[0],y=point[1]+surface.origin[1],[left,top,right,bottom]=this.spockRasterClip(surface,[x,y,x+1,y+1]);
      if(left>=right||top>=bottom)return;
      // The original Win3.11 screen and DDB assays both show SetPixel honors
      // ROP2. In particular original mode6/black inverts a white destination.
      const p=y*surface.width+x,zero=this.spockRop2(surface.mode,surface.pen,0),one=this.spockRop2(surface.mode,surface.pen,255);
      if(zero===0&&one===255)return;
      surface.indices[p]=this.spockRop2(surface.mode,surface.pen,zero===one?0:this.spockRasterIndex(surface,p));
      if(surface.unquantized)surface.unquantized[p]=0;if(surface.modified)surface.modified[p]=1;
    }
    spockRasterLine(surface,from,to) {
      const dx=to[0]-from[0],dy=to[1]-from[1],length=Math.max(Math.abs(dx),Math.abs(dy));
      if(dx&&dy&&Math.abs(dx)!==Math.abs(dy))throw new Error('Spock line slope requires independent native qualification');
      const sx=Math.sign(dx),sy=Math.sign(dy);
      // Source cloud/symbol lines are axial or45degrees. Native LineTo
      // includes the starting pixel and excludes the final endpoint.
      for(let i=0;i<length;i++)this.spockRasterPoint(surface,[from[0]+i*sx,from[1]+i*sy]);
    }
    spockRasterPolygon(surface,points) {
      // Candidate NULL_PEN coverage for the original convex phaser triangles.
      // Keep integer edges, origin/clip and indexed ROP2; native triangle
      // qualification is required before this renderer is activated.
      if(points.length<3||points.some(point=>point.length!==2||point.some(value=>!Number.isInteger(value))))throw new Error('Spock polygon requires integer vertices');
      for(const [y,x,width]of this.firstMissionTubeSurfaceSpans(points))this.spockRasterFill(surface,[x,y,x+width,y+1]);
    }
    spockRasterFrameEllipse(surface,rect) {
      if(rect[2]-rect[0]!==8||rect[3]-rect[1]!==8)throw new Error('Spock ellipse size requires independent native qualification');
      const rows=['..####..','.#....#.','#......#','#......#','#......#','#......#','.#....#.','..####..'];
      for(let y=0;y<8;y++)for(let x=0;x<8;x++)if(rows[y][x]==='#')this.spockRasterPoint(surface,[rect[0]+x,rect[1]+y]);
    }
    spockRasterFill(surface,rect) {
      const [ox,oy]=surface.origin,[left,top,right,bottom]=this.spockRasterClip(surface,rect.map((value,i)=>value+(i%2?oy:ox))),
        zero=this.spockRop2(surface.mode,surface.pen,0),one=this.spockRop2(surface.mode,surface.pen,255);
      if(zero===0&&one===255)return;
      for(let y=top;y<bottom;y++)for(let x=left;x<right;x++){
        const p=y*surface.width+x;surface.indices[p]=this.spockRop2(surface.mode,surface.pen,zero===one?0:this.spockRasterIndex(surface,p));
        if(surface.unquantized)surface.unquantized[p]=0;if(surface.modified)surface.modified[p]=1;
      }
    }
    spockRasterCopy(target,source,sourceRect,destinationRect,mode=target.mode,sampling=null) {
      if(target.paletteId!==source.paletteId)throw new Error('Spock raster copy requires one declared device palette');
      const sw=sourceRect[2]-sourceRect[0],sh=sourceRect[3]-sourceRect[1],w=destinationRect[2]-destinationRect[0],h=destinationRect[3]-destinationRect[1];
      if(sw!==w||sh!==h){
        if(!sampling||sampling.x.length!==w||sampling.y.length!==h||sampling.x.some(x=>!Number.isInteger(x)||x<0||x>=sw)||sampling.y.some(y=>!Number.isInteger(y)||y<0||y>=sh))throw new Error('Spock stretch copy requires qualified device sampling');
      }
      const pixels=target===source?source.indices.slice():source.indices,modified=target===source?source.modified?.slice():source.modified,rgba=target===source?source.rgba?.slice():source.rgba,
        unquantized=target===source?source.unquantized?.slice():source.unquantized,readSource=target===source?{...source,indices:pixels,rgba,unquantized}:source;
      if(rgba&&!target.rgba){target.rgba=new Uint8ClampedArray(target.indices.length*4);target.modified=new Uint8Array(target.indices.length).fill(1);}
      if(unquantized&&!target.unquantized){target.unquantized=new Uint8Array(target.indices.length);target.profile=source.profile;}
      const dx0=destinationRect[0]+target.origin[0],dy0=destinationRect[1]+target.origin[1],
        [left,top,right,bottom]=this.spockRasterClip(target,[dx0,dy0,dx0+w,dy0+h]),penMode=mode===2?6:mode===6?2:mode;
      for(let dy=top;dy<bottom;dy++)for(let dx=left;dx<right;dx++){
        // Apply sampling before clipping the source. A clipped destination
        // never changes the phase of an original cached stretch operation.
        const sx=sourceRect[0]+source.origin[0]+(sampling?sampling.x[dx-dx0]:dx-dx0),sy=sourceRect[1]+source.origin[1]+(sampling?sampling.y[dy-dy0]:dy-dy0);
        if(sx<0||sy<0||sx>=source.width||sy>=source.height)continue;
        const p=dy*target.width+dx,s=sy*source.width+sx;
        if(mode===0){
          target.indices[p]=pixels[s];if(target.unquantized)target.unquantized[p]=unquantized?.[s]??0;
          if(target.modified){target.modified[p]=modified?.[s]??1;if(!target.modified[p])target.rgba.set(rgba.subarray(s*4,s*4+4),p*4);}
        }else{
          const color=this.spockRasterIndex(readSource,s),zero=this.spockRop2(penMode,color,0),one=this.spockRop2(penMode,color,255);
          if(zero===0&&one===255)continue;
          target.indices[p]=this.spockRop2(penMode,color,zero===one?0:this.spockRasterIndex(target,p));
          if(target.unquantized)target.unquantized[p]=0;if(target.modified)target.modified[p]=1;
        }
      }
    }
    spockRasterStencil(target,mask,sourceRect,destinationRect) {
      // SPOCK8:0000/4:22db uses ROP3 B8: P&~S | D&S, with the target
      // canvas brush as P. Its explicit SRCCOPY staging does not rescale.
      if(target.paletteId!==mask.paletteId)throw new Error('Spock stencil requires one declared device palette');
      const w=Math.min(sourceRect[2]-sourceRect[0],destinationRect[2]-destinationRect[0]),h=Math.min(sourceRect[3]-sourceRect[1],destinationRect[3]-destinationRect[1]);
      for(let y=0;y<h;y++)for(let x=0;x<w;x++){
        const sx=sourceRect[0]+mask.origin[0]+x,sy=sourceRect[1]+mask.origin[1]+y,dx=destinationRect[0]+target.origin[0]+x,dy=destinationRect[1]+target.origin[1]+y;
        if(sx<0||sy<0||dx<0||dy<0||sx>=mask.width||sy>=mask.height||dx>=target.width||dy>=target.height)continue;
        const clip=target.clip;if(clip&&(dx<clip[0]||dy<clip[1]||dx>=clip[2]||dy>=clip[3]))continue;
        const p=dy*target.width+dx,m=mask.indices[sy*mask.width+sx];if(m===255)continue;
        target.indices[p]=((target.pen&~m)|(m?this.spockRasterIndex(target,p)&m:0))&255;
        if(target.unquantized)target.unquantized[p]=0;if(target.modified)target.modified[p]=1;
      }
    }
    spockRasterDecode(record,paletteId) {
      const decode=hex=>Uint8Array.from(hex.match(/../g)||[],value=>Number.parseInt(value,16)),indices=decode(record.indices),packed=decode(record.mask),length=record.w*record.h,
        maskWidth=record.maskWidth??record.w,maskHeight=record.maskHeight??record.h,maskLength=maskWidth*maskHeight;
      if(indices.length!==length||packed.length!==Math.ceil(maskLength/8))throw new Error('Incomplete original Spock bitmap planes');
      return {width:record.w,height:record.h,maskWidth,maskHeight,paletteId,indices,mask:Uint8Array.from({length:maskLength},(_,i)=>packed[i>>3]&(128>>(i&7))?255:0)};
    }
    spockRasterSample(source,sampling=null,flipX=false,flipY=false) {
      const width=sampling?.width??source.width,height=sampling?.height??source.height,
        color=sampling?.color,mask=sampling?.mask,maskWidth=source.maskWidth??source.width,maskHeight=source.maskHeight??source.height;
      if(sampling){
        for(const [plane,w,h]of [[color,source.width,source.height],[mask,maskWidth,maskHeight]])if(!plane||plane.x.length!==width||plane.y.length!==height||plane.x.some(x=>!Number.isInteger(x)||x<0||x>=w)||plane.y.some(y=>!Number.isInteger(y)||y<0||y>=h))throw new Error('Invalid qualified original Spock sampling map');
      }else if(maskWidth!==source.width||maskHeight!==source.height)throw new Error('Unequal original Spock mask bounds require qualified cache upload sampling');
      const target={width,height,paletteId:source.paletteId,indices:new Uint8Array(width*height),mask:new Uint8Array(width*height)};
      for(let y=0;y<height;y++)for(let x=0;x<width;x++){
        const cx=color?color.x[x]:x,cy=color?color.y[y]:y,mx=mask?mask.x[x]:x,my=mask?mask.y[y]:y,p=y*width+x;
        // Original Flower bank mirroring precedes its dynamic DDB stretch.
        // Color and monochrome paths have independent measured sampling phases.
        target.indices[p]=source.indices[(flipY?source.height-1-cy:cy)*source.width+(flipX?source.width-1-cx:cx)];
        target.mask[p]=source.mask[(flipY?maskHeight-1-my:my)*maskWidth+(flipX?maskWidth-1-mx:mx)];
      }
      return target;
    }
    spockRasterBank(id,profile,flip=false,sampling=null) {
      const data=this.data.spockSource.raster;if(!data)throw new Error('Missing original Spock device-index banks');
      if(this.spockBankCache?.data!==data)this.spockBankCache={data,raw:new Map(),sampled:new Map()};
      const cache=this.spockBankCache,key=String(id);let raw=cache.raw.get(key);
      if(!raw){const cached=data.cachedFrames?.[key],record=cached??data.frames[key];if(!record)throw new Error('Missing original Spock bitmap '+key);const original=this.spockRasterDecode(record,profile.paletteId);
        raw=this.spockRasterSample(original,cached?null:data.cacheSampling?.[key]??null);cache.raw.set(key,raw);}
      if(!flip&&!sampling)return raw;
      const sampleKey=key+':'+Number(flip)+':'+JSON.stringify(sampling);let result=cache.sampled.get(sampleKey);
      if(!result){result=this.spockRasterSample(raw,sampling,flip);cache.sampled.set(sampleKey,result);}return result;
    }
    spockRasterFigure(target,figure,profile,suppress=0) {
      const data=this.data.actorData;
      for(const command of this.spockSpriteDrawCommands(figure,suppress)){
        const flip=(figure.direction===1&&command.bank<7)!==data.mirroredBanks.includes(command.bank),
          source=this.spockRasterBank(data.banks[command.bank]+command.frame,profile,flip);
        if(source.width!==command.source[2]||source.height!==command.source[3])throw new Error('Original Spock part geometry disagrees with its device bank');
        this.spockRasterSprite(target,source,command.rect[0],command.rect[1]);
      }
    }
    spockRasterArena(scene,screen,profile) {
      if(!scene.spriteBackground)this.spockGraphicsCreate(scene);
      const surfaces=new Map([['screen',screen]]),saved=new Map(),renderer={scene,profile,dirty:true,services:null};
      const allocate=(name,w,h,fill=0)=>{const surface=this.spockRasterSurface(w,h,profile.paletteId,fill);surfaces.set(name,surface);return surface;};
      allocate('mix',...scene.backgroundMaximum);
      for(const name of ['scratch','white','snapshot'])allocate(name,...scene.figureCapacity,name==='white'?255:0);
      renderer.saved=id=>{
        if(!saved.has(id)){
          const sprite=scene.spriteBackground.sprites.find(sprite=>sprite.id===id);if(!sprite)throw new Error('Missing retained Spock saved canvas '+id);
          saved.set(id,this.spockRasterSurface(sprite.capacity[2]-sprite.capacity[0],sprite.capacity[3]-sprite.capacity[1],profile.paletteId));
        }
        return saved.get(id);
      };
      renderer.surface=name=>{
        if(name==='saved')return renderer.saved('figure');if(surfaces.has(name))return surfaces.get(name);
        if(/^phaser:[1-4]$/.test(name)){
          const polygons=this.data.spockSource.phaser.polygons,w=Math.max(...polygons.map(points=>Math.max(...points.map(p=>p[0]))-Math.min(...points.map(p=>p[0])))),
            h=Math.max(...polygons.map(points=>Math.max(...points.map(p=>p[1]))-Math.min(...points.map(p=>p[1]))));
          return name==='phaser:3'?allocate(name,w,h):allocate(name,130,130);
        }
        if(name==='poof:template'||name==='poof:scratch')return allocate(name,40,40);
        throw new Error('Unknown original Spock canvas '+name);
      };
      renderer.copy=command=>{
        this.spockRasterCopy(renderer.surface(command.to),renderer.surface(command.from),command.source,command.target,command.mode??0,command.sampling??null);
        if(command.to==='screen')renderer.dirty=true;
      };
      renderer.origin=(name,origin)=>{renderer.surface(name).origin=origin.slice();};
      renderer.mode=(name,mode)=>{this.spockPenMode(mode);renderer.surface(name).mode=mode;};
      renderer.quantize=rgb=>this.spockPaletteQuantize(profile,rgb);
      renderer.savedRect=()=>scene.savedRect;
      renderer.move=({id,rect})=>this.spockGraphicsMove(scene,id,rect);
      renderer.draw=(command,_,services=renderer.services)=>this.spockRasterDraw(renderer,command,services);
      const callbacks={
        copy:command=>{
          const mix=renderer.surface('mix'),rect=command.target;mix.origin=[-rect[0],-rect[1]];mix.clip=[0,0,rect[2]-rect[0],rect[3]-rect[1]];
          renderer.copy({...command,mode:0});
        },
        restore:command=>this.spockRasterCopy(renderer.surface('mix'),renderer.saved(command.id),command.source,command.target,0),
        save:command=>this.spockRasterCopy(renderer.saved(command.id),renderer.surface('mix'),command.source,command.target,0),
        draw:command=>renderer.draw({...command,to:'mix'}),
        finish:command=>renderer.copy({...command,mode:0})
      };
      renderer.validate=()=>this.spockGraphicsValidate(scene,callbacks);
      renderer.cleanup=()=>{
        // Source action destructors retain the figure; remove prop sprites
        // through the same committed-rectangle/background protocol.
        const props=scene.spriteBackground.sprites.filter(sprite=>sprite.id!=='figure');
        if(scene.actor?.action===8)props.sort((a,b)=>['flower','poof'].indexOf(a.id)-['flower','poof'].indexOf(b.id));
        for(const sprite of props){
          scene.suppress=1;
          try{
            this.spockGraphicsRemove(scene,sprite.id,callbacks,['horta','poof','nomad'].includes(sprite.id));
            this.spockGraphicsValidate(scene,callbacks);
          }finally{scene.suppress=0;}
          saved.delete(sprite.id);
        }
        // These canvases belong to the current action object. Repeated
        // encounters allocate fresh graphics state; the module canvases persist.
        for(const name of surfaces.keys())if(name.startsWith('phaser:')||name.startsWith('poof:'))surfaces.delete(name);
      };
      renderer.primitive=(command,_,services=renderer.services)=>this.spockRasterPrimitive(renderer,command,services);
      renderer.callbacks=callbacks;renderer.surfaces=surfaces;return renderer;
    }
    spockRasterDraw(renderer,command,services) {
      const scene=renderer.scene,target=renderer.surface(command.to),oldClip=target.clip,
        clip=command.clip?.map((value,i)=>value+target.origin[i%2]);
      if(clip)target.clip=this.spockRasterClip(target,clip);
      try{
        if(command.id==='figure'){this.spockRasterFigure(target,scene.figure,renderer.profile,scene.suppress);return;}
        const actor=scene.actor,id=command.id,sprite=scene.spriteBackground.sprites.find(sprite=>sprite.id===id),raster=this.data.spockSource.raster;
        if(id==='poof'){
          const pen=target.pen,mode=target.mode;
          try{services.withContext('poof',command.to,()=>{for(const event of this.spockPoofDrawCommands(actor.poof))services.emit(event,scene);});}
          finally{target.pen=pen;target.mode=mode;}return;
        }
        if(id==='nomad'){
          // The callback runs even when all final pixels clip offscreen: lamp
          // drawing consumes the original module's shared random stream.
          const pen=target.pen,mode=target.mode;
          try{services.withContext('nomad',command.to,()=>this.spockSceneNomadDraw(scene,scene.clock));}
          finally{target.pen=pen;target.mode=mode;}return;
        }
        if(id==='nomad-body'){
          const prop=actor.prop,source=this.spockRasterBank(scene.depth<4?3310:3006,renderer.profile);
          this.spockRasterSprite(target,source,prop.rect[0],prop.rect[1]);return;
        }
        const prop=id==='horta'?actor.horta:id==='flower'?actor.flower:actor.prop;
        if(!prop)throw new Error('Missing original Spock prop '+id);
        const model={...prop,rect:command.rect??sprite.rect,imageRect:sprite.imageRect,maskRect:sprite.maskRect};
        if(!this.spockPropDrawCommands(id,model,scene.viewport).length)return;
        let source;
        if(id==='flower'){
          const width=model.rect[2]-model.rect[0],height=model.rect[3]-model.rect[1],sampling=raster.samplers.flower.frames.find(frame=>frame.width===width&&frame.height===height);
          if(!sampling)throw new Error('Missing native original Flower size '+width+'x'+height);
          source=this.spockRasterBank(3302,renderer.profile,prop.facing===1,sampling);
        }else if(id==='horta')source=this.spockRasterBank(1640+prop.frame,renderer.profile);
        else if(id==='lyre')source=this.spockRasterBank(3301,renderer.profile);
        else throw new Error('Unknown original Spock prop '+id);
        if(source.width!==model.rect[2]-model.rect[0]||source.height!==model.rect[3]-model.rect[1])throw new Error('Original Spock prop geometry disagrees with its cached bank');
        this.spockRasterSprite(target,source,model.rect[0],model.rect[1]);
      }finally{target.clip=oldClip;}
    }
    spockRasterPrimitive(renderer,request,services) {
      const {kind,to,effect,args,event}=request,scene=renderer.scene;
      if(kind==='add'){
        const [id,rect]=args,profile=id==='nomad'&&scene.depth<4?'nomad-low':id;this.spockGraphicsAdd(scene,id,profile,rect);return;
      }
      if(kind==='copy-body'){renderer.draw({id:'nomad-body',to},scene,services);return;}
      if(kind==='image'||kind==='mask'){
        if(effect==='horta'&&Array.isArray(args[0])){
          const index=scene.spriteBackground.sprites.findIndex(sprite=>sprite.id==='horta');
          if(index>=0)this.tholianBackgroundSprite(scene.spriteBackground,index,kind==='image'?'imageRect':'maskRect',args[0]);
        }
        return;
      }
      if(['begin','end','suppress','frame','sprite-init','mirror-bank','bank','construct-flower','construct-poof','construct-prop','construct-nomad','prop-start','prop-step','prop-release','prop-update','poof-step','poof-next-symbols','poof-hide','nomad-step','nomad-spin'].includes(kind))return;
      if(kind==='canvas-init'){renderer.surface(to);return;}
      const target=renderer.surface(to),color=rgb=>{target.pen=this.spockPaletteIndex(renderer.profile,rgb);};
      if(kind==='color'){color(args[0]);return;}
      if(kind==='fill'){if(Array.isArray(args[1]))color(args[1]);this.spockRasterFill(target,args[0]);}
      else if(kind==='line')this.spockRasterLine(target,args[0],args[1]);
      else if(kind==='point')this.spockRasterPoint(target,args[0]);
      else if(kind==='oval')this.spockRasterFrameEllipse(target,args[0]);
      else if(kind==='polygon')this.spockRasterPolygon(target,args[0]);
      else if(kind==='composite')this.spockRasterStencil(target,renderer.surface(args[0]),args[1],args[2]);
      else if(kind==='bitblt'&&args[0]===0x00b8074a){
        const pen=target.pen;try{target.pen=renderer.surface(services.runtime.to).pen;this.spockRasterStencil(target,renderer.surface(args[1]),args[2],args[3]);}finally{target.pen=pen;}
      }else throw new Error('Unqualified original Spock raster command '+kind+': '+JSON.stringify(event));
      if(to==='screen')renderer.dirty=true;
    }
    spockSpriteCreate(x,y,direction=0) {
      return {x,y,direction,banks:Array(10).fill(-1),images:Array(10).fill(0),rects:Array.from({length:10},()=>[0,0,0,0])};
    }
    spockSpriteClear(figure) {figure.banks.fill(-1);}
    spockSpriteBounds(figure) {
      const visible=figure.rects.filter((_,i)=>figure.banks[i]>=0);if(!visible.length)return[0,0,0,0];
      return [Math.min(...visible.map(r=>r[0])),Math.min(...visible.map(r=>r[1])),Math.max(...visible.map(r=>r[2])),Math.max(...visible.map(r=>r[3]))];
    }
    spockSpriteCenter(figure,slot,x,y) {
      // Original5:232b stores absolute rectangles, centered with truncation.
      const word=n=>n<<16>>16,bank=figure.banks[slot],image=this.data.bitmaps[this.data.actorData.banks[bank]+figure.images[slot]];
      if(!image)throw new Error('Unknown original Spock part image');
      const left=word(figure.x+(figure.direction===1?-x:x)-Math.trunc(image.w/2)),top=word(figure.y+y-Math.trunc(image.h/2));
      figure.rects[slot]=[left,top,word(left+image.w),word(top+image.h)];
    }
    spockSpriteTable(figure,name,column,slot,resolve) {
      // Original5:24a4 resolves EACH field backward independently when asked.
      const table=this.data.actorData.sequences[name];if(!table||slot<0||slot>=table.parts||column<0||column>=table.frames)throw new Error('Invalid original Spock table request');
      const n=slot*table.frames+column,
        scalar=(array,sentinel)=>{let i=n;while(resolve&&array[i]===sentinel){if(i===0)throw new Error('Missing original Spock table predecessor');i--;}return array[i];};
      const bank=scalar(table.groups,-1);if(bank===-2)figure.banks[slot]=-1;else if(bank>=8)return;else if(bank>=0)figure.banks[slot]=bank;
      if(figure.banks[slot]<0)return;
      const image=scalar(table.images,-1);if(image>=0)figure.images[slot]=image;
      let i=n;while(resolve&&table.centers[i][0]===-100&&table.centers[i][1]===-100){if(i===0)throw new Error('Missing original Spock center predecessor');i--;}
      const [x,y]=table.centers[i];if(x!==-100&&y!==-100)this.spockSpriteCenter(figure,slot,x,y);
    }
    spockSpriteLook(figure,x,y) {
      // Original5:2ba9: signed long slope, truncated sqrt distance, then pose.
      const word=n=>n<<16>>16,dy=word(y-figure.y);let dx=word(x-figure.x);
      const squared=(Math.imul(dx,dx)+Math.imul(dy,dy))|0;if(squared<0)throw new Error('Unsupported original Spock look distance overflow');
      const distance=Math.trunc(Math.sqrt(squared));if(!dx)dx=1;
      const slope=Math.trunc(Math.imul(dy,1000)/dx);let selector;
      if(slope>600)selector=dx>=0&&dy>=0?6:7;
      else if(slope< -600)selector=dx<=0&&dy>=0?5:8;
      else if(distance>120)selector=dx>0?4:2;
      else if(distance>20)selector=dx>0?3:1;else selector=0;
      this.spockSpritePose(figure,selector,1);return selector;
    }
    spockSpriteApply(figure,event) {
      // Consume ordered actor edits immediately: later centers/offsets can
      // depend on a rectangle produced by an earlier table request.
      const [kind,a,b,c,d]=event,word=n=>n<<16>>16;
      if(kind==='clear')this.spockSpriteClear(figure);
      else if(kind==='pose')this.spockSpritePose(figure,a,b);
      else if(kind==='table')this.spockSpriteTable(figure,a,b,c,d);
      else if(kind==='look')this.spockSpriteLook(figure,a,b);
      else if(kind==='part-center')this.spockSpriteCenter(figure,a,b,c);
      else if((kind==='bank'||kind==='image')&&Number.isInteger(a)&&Number.isInteger(b)){
        if(a<0||a>=10)throw new RangeError('Invalid original Spock part slot');figure[kind==='bank'?'banks':'images'][a]=word(b);
      }else if(kind==='rect'&&Number.isInteger(a)&&Array.isArray(b))figure.rects[a]=b.map(word);
      else if(kind==='offset-arm')figure.rects[4]=figure.rects[4].map((value,i)=>word(value+(i%2===0?a:b)));
      else return false;return true;
    }
    spockSpriteDrawCommands(figure,suppress=0) {
      // Original4:012e. Mirrored tricorder0 is corrected only while drawing;
      // do not move the stored part rectangle or its union/background bounds.
      if(suppress)return[];const commands=[],word=n=>n<<16>>16,data=this.data.actorData;
      for(let slot=0;slot<10;slot++){
        const bank=figure.banks[slot];if(bank<0)continue;
        const frame=figure.images[slot],rect=figure.rects[slot].slice();let skip=false;
        if(figure.direction===1&&bank===7&&frame===0){
          for(let part=0;part<10;part++){
            const body=figure.banks[part],image=figure.images[part];let dx=0,dy=0;
            if(body===3){if(image===0||image===6)dx=15;else if(image===3)dx=16;else skip=true;}
            if(body===2){if(image===0)dx=12;else if(image===1){dx=11;dy=2;}else if(image===2||image===3)dx=15;else skip=true;}
            if(dx||dy)for(let i=0;i<4;i++)rect[i]=word(rect[i]+(i%2===0?dx:dy));
          }
        }
        if(skip)continue;const image=this.data.bitmaps[data.banks[bank]+frame];if(!image)throw new Error('Unknown original Spock draw image');
        const source=[0,0,image.w,image.h];commands.push({slot,bank,frame,source,mask:source.slice(),rect});
      }
      return commands;
    }
    spockPropDrawCommands(kind,sprite,viewport=sprite.viewport) {
      // Source4:0cab/1957 and base51:0c83. Visibility selection/clipping is
      // still performed by retained Background; these are slot8 call guards.
      if(!['horta','flower','lyre'].includes(kind))throw new Error('Unsupported original Spock prop draw '+kind);
      if(kind==='flower'&&sprite.frame===0)return[];
      if(kind==='horta'&&(sprite.rect[2]<=viewport[0]||sprite.rect[0]>=viewport[2]))return[];
      return[{source:sprite.imageRect.slice(),mask:sprite.maskRect.slice(),rect:sprite.rect.slice()}];
    }
    spockSpritePaint(g,figure) {
      const data=this.data.actorData;g.save();g.imageSmoothingEnabled=false;
      for(let slot=0;slot<10;slot++){
        const bank=figure.banks[slot];if(bank<0)continue;
        const image=this.images[data.banks[bank]+figure.images[slot]];if(!image)throw new Error('Missing original Spock part image');
        const rect=figure.rects[slot],flip=(figure.direction===1&&bank<7)!==data.mirroredBanks.includes(bank);
        g.save();g.translate(rect[0]+(flip?image.width:0),rect[1]);if(flip)g.scale(-1,1);g.drawImage(image,0,0);g.restore();
      }
      g.restore();
    }
    spockSpritePose(figure,selector,mirror=0) {
      // Original5:267d/26ad/2815. Clearing hides banks but preserves old fields.
      const data=this.data.actorData;if(selector>=12)return;
      if(selector<0)throw new Error('Invalid original Spock pose');this.spockSpriteClear(figure);
      if(selector<9){
        if(mirror===1&&figure.direction===1)selector=data.mirroredHeadOrder[selector];
        for(let slot=0;slot<7;slot++){
          const table=slot===2?data.heads:data.pose,n=slot===2?selector:slot;
          figure.banks[slot]=table.groups[n];figure.images[slot]=table.images[n];this.spockSpriteCenter(figure,slot,...table.centers[n]);
        }
      }else{
        const table=data.bending,column=selector-9;
        for(let slot=0;slot<4;slot++){
          const n=slot*table.frames+column,bank=table.groups[n];figure.banks[slot]=bank<0?-1:bank;
          if(bank>=0){figure.images[slot]=table.images[n];this.spockSpriteCenter(figure,slot,...table.centers[n]);}
        }
      }
    }
    spockHortaCreate(state,events=[]) {
      // Original4:038b; only the bitmap preparation/Background calls are services.
      const word=n=>n<<16>>16,random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;},direction=random()%2?-1:1,
        x=direction===1?Math.min(word(state.viewport[0]-100),word(state.x-300)):Math.max(word(state.viewport[2]+100),word(state.x+300)),y=word(state.y+88),
        image=(state.bankAlignment?this.data.spockSource.graphics.native.hortaFrames:this.data.spockSource.horta.bankFrames)[0],left=word(x-Math.trunc(image.w/2)),rect=[left,y,word(left+image.w),word(y+image.h)];
      events.push(['add-horta',rect]);return {x,y,direction,mode:0,frame:0,moving:0,rect,deadline:0,motionDeadline:0,bankAlignment:state.bankAlignment};
    }
    spockMeldCreate(state,now,events=[]) {
      // Original7:0f56 constructs the actual nested scan before Horta.
      const random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      events.push(['load-sound',1504]);state.meldSound=state.soundAvailable?1504:0;state.remaining=2+random()%4;
      const scan={...state};this.spockScanCreate(scan,now,events);for(const key of ['seed','x','y','scanSound','quoteSound'])state[key]=scan[key];scan.quote=0;state.scan=scan;
      state.scanActive=1;state.scanDeadline=0;state.departing=1;state.phase=0;state.frame=0;state.horta=this.spockHortaCreate(state,events);
      if(random()%4===0){state.horta.mode=4;state.horta.motionDeadline=0;state.horta.moving=1;state.phase=4;state.frame=4;}
      state.deadline=(now+1500)>>>0;
    }
    spockLyreCreate(state,now,events=[],actors={}) {
      // Original7:19a5. Mirroring and the prop constructor remain raster services.
      const word=n=>n<<16>>16,random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      if(state.direction===1){if(actors.mirror)actors.mirror(state,events);else{for(let bank=0;bank<7;bank++)events.push(['mirror-bank',bank]);state.direction=-1;}}
      state.propActive=1;if(!state.present){events.push(['clear']);if(actors.place)actors.place(state,events);else this.spockPlace(state);}
      state.phase=0;state.frame=0;state.sounds=[1506,1507,1508].map(cue=>{events.push(['load-sound',cue]);return actors.loadSound?actors.loadSound(cue,state):(state.soundAvailable?cue:0);});
      state.lengths=[3010,1580,940];events.push(['construct-prop']);if(actors.createProp)state.prop=actors.createProp(state,events);
      const [left,,right]=state.viewport,from=[Math.trunc(word(right+left)/2)>state.x?word(right+50):word(left-50),state.y],to=[word(state.x-6),word(state.y+85)];
      const passes=1+random()%3;events.push(['prop-start',from,to,passes]);if(actors.propStart)actors.propStart(state,from,to,passes,events);
      state.phraseIndex=0;state.phraseRow=random()%5;state.headTurn=random()%2;state.armSwung=state.headTurn;state.deadline=(now+1500)>>>0;
    }
    spockPhaserCreate(state,now,events=[]) {
      // Original8:16cd/1a13. All offscreen allocations succeed in the modern
      // renderer; their palette conversion remains a caller-supplied service.
      const word=n=>n<<16>>16,rand=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;},data=this.data.spockSource.phaser;
      state.frame=state.phase=state.aim=state.bursts=state.shade=state.primed=0;state.shotDeadline=0;
      if(!state.present){
        const [left,top,right,bottom]=state.viewport,x=state.direction===1?word(left+150):Math.trunc(word(word(left+150)+word(right-150))/2),
          minY=word(top+10),maxY=word(bottom-Math.trunc(state.marginY/2)),dy=maxY>minY?word(maxY-minY):1;
        rand();state.x=x;state.y=word(minY+rand()%dy);events.push(['clear']);
      }
      state.remaining=1+rand()%3;state.beamColor=state.depth>=4?[59000,15000,15000]:[65535,65535,65535];
      state.polygons=data.polygons.map((points,i)=>points.map(([x,y])=>[word(state.x+word(state.direction*word(x+data.centers[i][0]))),word(state.y+word(y+data.centers[i][1]))]));
      const bounds=points=>[Math.min(...points.map(p=>p[0])),Math.min(...points.map(p=>p[1])),Math.max(...points.map(p=>p[0])),Math.max(...points.map(p=>p[1]))],rects=state.polygons.map(bounds);
      state.maskRect=[0,0,Math.max(...rects.map(r=>r[2]-r[0])),Math.max(...rects.map(r=>r[3]-r[1]))];state.burnRect=[0,0,0,0];state.color=[0,0,0];
      state.line=[[word(state.x+word(state.direction*word(data.centers[0][0]+75))),word(state.y+data.centers[0][1])],[word(state.x+word(state.direction*word(data.centers[0][0]+9))),word(state.y+data.centers[0][1])]];
      state.canvasPens=Array.from({length:state.depth<4?5:4},()=>[0,0,0]);state.canvasModes=Array(state.canvasPens.length).fill(0);
      if(state.depth<4)events.push(['begin',4],['gray',4,100],['end',4]);
      events.push(['load-sound',1902]);state.phaserSound=state.soundAvailable?1902:0;state.deadline=(now+1500)>>>0;state.lastPhaserPoint=[state.x,state.y];
    }
    spockPhaserFire(state,now,events=[],graphics={}) {
      const word=n=>n<<16>>16,rand=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      if(state.frame===0){state.aim=rand()%4;state.shade=state.primed=0;}
      const pose=this.data.actorData.phaserAimRows[state.aim][state.frame];
      if(pose<0){state.remaining=word(state.remaining-1);state.frame=0;if(state.remaining<=0)state.phase=word(state.phase+1);return -1;}
      if(pose!==5&&pose!==6){state.frame=word(state.frame+1);return pose;}
      state.deadline=(now+100)>>>0;if(!state.primed){state.deadline=0;state.primed=1;return pose;}
      const color=(id,rgb)=>{state.canvasPens[id]=rgb.slice();events.push(['color',id,rgb.slice()]);},mode=(id,value)=>{state.canvasModes[id]=value;events.push(['mode',id,value]);},
        begin=id=>events.push(['begin',id]),end=id=>events.push(['end',id]),origin=(id,xy)=>events.push(['origin',id,xy]),
        copy=(id,from,a,b)=>events.push(['copy',id,from,a.slice(),b.slice()]),composite=id=>events.push(['composite',1,id,[0,0,130,130],state.burnRect.slice()]),
        oldColor=state.canvasPens[0].slice(),oldMode=state.canvasModes[0],zero=[0,0,130,130];
      if(state.shade===0){
        const left=word(state.x+word(state.direction*200)-65),top=word(state.y-65+(state.aim<2?-30:16));state.burnRect=[left,top,word(left+130),word(top+130)];
        state.bursts=rand()%2+2;const raw=[rand()%15000,rand()%8000,rand()%10000];state.color=(graphics.quantize?graphics.quantize(raw,state):state.quantizedColor).slice();
        const cloud=[];this.spockCloudMaskCommands(zero,zero,state,cloud);
        for(const event of cloud)events.push(event[0]==='fill'?['fill',1,event[1]]:[event[0],1,...event.slice(1)]);
        state.canvasPens[1]=[0,0,0];
        const polygon=state.polygons[state.aim<2?1:0],xs=polygon.map(p=>p[0]),ys=polygon.map(p=>p[1]);state.maskRect=[Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)];
        begin(3);origin(3,[-state.maskRect[0],-state.maskRect[1]].map(word));mode(3,0);color(3,[0,0,0]);copy(3,0,state.maskRect,state.maskRect);color(3,state.color);mode(3,1);composite(3);end(3);
        begin(1);color(1,[65535,65535,65535]);origin(1,[-state.burnRect[0],-state.burnRect[1]].map(word));events.push(['polygon',1,polygon.map(p=>p.slice())]);origin(1,[0,0]);color(1,[0,0,0]);end(1);
        state.shotDeadline=0;mode(0,0);color(0,state.beamColor);events.push(['polygon',0,polygon.map(p=>p.slice())]);if(state.aim>=2)events.push(['line',0,...state.line.map(p=>p.slice())]);
      }
      const shade=state.shade,red=Math.trunc(60000*shade/7)+100,green=Math.trunc(7000*shade/7)+100,
        flicker=[red,green,green].map(value=>{const divisor=Math.trunc(value/5);if(!divisor)throw new RangeError('Original Spock phaser color divisor is zero');return value-rand()%divisor;});
      if(state.depth<4){
        begin(4);const gray=Math.trunc(65535*shade/7)+10,level=gray-rand()%(Math.trunc(gray/3)+1);mode(4,0);color(4,[level,level,level]);events.push(['fill',4,zero]);color(4,[0,0,0]);mode(4,5);copy(4,1,zero,zero);end(4);
        color(0,state.depth>2?this.data.spockSource.phaser.lineColor:[0,0,0]);mode(0,0);events.push(['copy-mask',0,4,1,zero,zero,state.burnRect.slice()]);
      }else{color(0,flicker);mode(0,1);composite(0);}
      if(now<state.shotDeadline)state.shade=Math.min(word(state.shade+1),6);
      else{
        state.bursts=word(state.bursts-1);
        if(state.bursts>0){state.shotDeadline=(now+880)>>>0;if(state.phaserSound&&(state.shade!==0||state.asyncCapable))events.push(['play',state.phaserSound]);state.shade=Math.min(word(state.shade+1),6);}
        else{
          color(0,state.color);mode(0,1);composite(0);color(0,[0,0,0]);mode(0,0);copy(0,3,state.maskRect,state.maskRect);state.shade=state.primed=0;state.frame=word(state.frame+1);
        }
      }
      color(0,oldColor);mode(0,oldMode);return -1;
    }
    spockPhaserStep(state,now,events=[],graphics={}) {
      now>>>=0;if(now<state.deadline||state.blocked||state.drawingBlocked)return 0;
      const word=n=>n<<16>>16,rand=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      state.deadline=(now+200)>>>0;let pose,depart=false;
      if(state.phase===0){pose=state.frame;if(state.frame===0)events.push(['clear']);if(state.frame===3){state.phase++;state.frame=0;return 1;}state.frame=word(state.frame+1);}
      else if(state.phase===1){pose=this.spockPhaserFire(state,now,events,graphics);if(pose<0)return 1;}
      else if(state.phase===2){pose=word(3-state.frame);if(state.frame===3){depart=rand()%6===0||state.figureBottom>=state.viewport[3];state.current=13;}state.frame=word(state.frame+1);}
      else throw new Error('Invalid original Spock phaser phase');
      if(pose===0)events.push(['pose',0,0]);else for(let part=0;part<7;part++)events.push(['table','phaser',pose-1,part,1]);
      if(!state.present){events.push(['transport']);state.present=1;}if(depart){events.push(['transport-out']);state.present=0;}return 1;
    }
    spockTransport(state,operation,now,events=[]) {
      // Original5:18bd/1c69/1d79/1eac. Raster/backing-store services consume
      // these ordered requests; no generic-duration fade is substituted.
      now>>>=0;state.clock=now;
      const move=rect=>{state.spriteRect=rect.slice();events.push(['move','figure',rect.slice()]);},
        mode=(canvas,value)=>events.push(['mode',canvas,value]),begin=canvas=>events.push(['begin',canvas]),end=canvas=>events.push(['end',canvas]),
        copy=(to,from,source,target)=>events.push(['copy',to,from,source.slice(),target.slice()]),
        dissolve=(from,target,source)=>events.push(['dissolve','screen',from,null,target.slice(),source.slice(),0,0,50,0]);
      if(operation==='in'){
        state.present=1;if(state.soundEnabled&&state.asyncCapable&&state.transportSound)events.push(['play',state.transportSound]);
        const rect=state.bounds.slice(),zero=[0,0,(rect[2]-rect[0])<<16>>16,(rect[3]-rect[1])<<16>>16],word=n=>n<<16>>16;
        begin('scratch');mode('scratch',0);copy('scratch','screen',rect,zero);
        events.push(['origin','scratch',[word(-rect[0]),word(-rect[1])]],['draw','figure','scratch'],['origin','scratch',state.origin.slice()]);end('scratch');
        state.suppress=1;events.push(['suppress',1]);move(rect);events.push(['validate']);state.suppress=0;events.push(['suppress',0]);
        begin('snapshot');copy('snapshot','saved',state.savedRect,state.savedRect);end('snapshot');dissolve('scratch',rect,zero);
        state.blocked=1;state.drawingDeadline=0;state.transportRect=rect;
      }else if(operation==='in-finish'){
        move(state.transportRect);events.push(['validate']);begin('saved');copy('saved','snapshot',state.savedRect,state.savedRect);end('saved');
        state.blocked=0;state.deadline=(now+300)>>>0;
      }else if(operation==='out'){
        state.present=0;state.soundPending=0;move(state.bounds);events.push(['validate']);
        // The source spins until500ms elapse. The browser will schedule this
        // wait while retaining the same logical clock and actor exclusion.
        state.clock=((now+500)>>>0)<now?now:(now+500)>>>0;dissolve('saved',state.bounds,state.savedRect);
        state.drawingBlocked=1;state.drawingDeadline=(state.clock+1000)>>>0;
      }else if(operation==='out-finish'){
        state.suppress=1;events.push(['suppress',1],['clear']);this.spockSpriteClear(state.figure);
        state.deadline=(now+300)>>>0;state.drawingBlocked=0;
      }else throw new Error('Unknown original Spock transport operation');
    }
    spockMasterTick(state,now,events=[],actors={}) {
      // Original5:0ec3, including transport before actor dispatch. The actor
      // binder supplies inline state changes at these original call sites.
      now>>>=0;state.clock=now;state.suppress=0;state.soundEnabled=1;events.push(['suppress',0]);
      const dissolve=()=>{events.push(['dissolve-step']);return actors.dissolve?actors.dissolve(state,now,events):state.dissolveResult;};
      if(state.blocked&&now>state.drawingDeadline){
        state.drawingDeadline=(now+30)>>>0;if(dissolve()===2)this.spockTransport(state,'in-finish',now,events);
      }
      if(state.drawingBlocked&&now>state.drawingDeadline){
        state.drawingDeadline=(now+30)>>>0;
        if(state.soundEnabled&&state.asyncCapable&&!state.soundPending&&state.transportSound){events.push(['play',state.transportSound]);state.soundPending=1;}
        if(dissolve()===2)this.spockTransport(state,'out-finish',now,events);
      }
      const entries=['8:0f18','8:13e6','7:0454','7:1336','7:1f11','7:0d3d','8:0643','8:2146','7:2a11',null,null,'8:0643','7:32f5'];
      if(state.current===13){events.push(['choose']);actors.choose?.(state,now,events);if(state.blocked)return;}
      else if(entries[state.current]){events.push(['actor',entries[state.current]]);actors.update?.(state,now,events);}
      else return;
      if(state.blocked||state.drawingBlocked)return;
      const rect=actors.bounds?actors.bounds(state):state.bounds;state.bounds=rect.slice();
      if(rect[0]<rect[2]&&rect[1]<rect[3]){state.spriteRect=rect.slice();events.push(['move','figure',rect.slice()]);}
      events.push(['validate']);
    }
    spockPlace(state) {
      // Original5:2286 uses the torso bank's padded bounds for head placement.
      const word=n=>n<<16>>16,random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;},
        [vl,vt,vr,vb]=state.viewport,left=word(vl+state.marginX),top=word(vt+10),right=word(vr-state.marginX),bottom=word(vb-state.marginY),
        width=word(right-left),height=word(bottom-top);
      if(!width||!height)throw new Error('Original Spock placement requires nonzero usable bounds');
      state.x=word(left+random()%width);state.y=word(top+random()%height);
    }
    spockScanCreate(state,now,events=[],actors={}) {
      // Original7:0000 with explicit subordinate Flower/Sound services.
      const random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      if(!state.present){this.spockPlace(state);events.push(['clear']);}
      state.remaining=10+random()%10;state.propActive=+(random()%4===0&&state.current===2);
      state.phase=0;state.frame=0;state.pose=0;state.pulse=0;state.scanDeadline=0;state.propDeadline=0;state.propReturning=0;
      events.push(['load-sound',1907]);state.scanSound=state.soundAvailable?1907:0;
      const quote=1500+(!(random()%2)&&state.current!==12?1:0);events.push(['load-sound',quote]);state.quoteSound=state.soundAvailable?quote:0;
      if(state.propActive){events.push(['construct-flower']);actors.createFlower?.(state,events);state.propDeadline=(now+random()%3000+3000)>>>0;state.propReturning=1;}
      state.quote=1;state.deadline=(now+1500)>>>0;
    }
    spockCommunicatorCreate(state,now,events=[],actors={}) {
      // Original7:0a29 poses absent figures immediately without transport.
      if(state.direction===1){if(actors.mirror)actors.mirror(state,events);else{for(let bank=0;bank<7;bank++)events.push(['mirror-bank',bank]);state.direction=-1;}}
      state.phase=0;state.frame=0;
      for(const[key,cue]of [['scanSound',1908],['quoteSound',1502]]){
        events.push(['load-sound',cue]);state[key]=actors.loadSound?actors.loadSound(cue,state):(state.soundAvailable?cue:0);
      }
      state.chirpSound=state.scanSound;
      if(!state.present){if(actors.place)actors.place(state,events);else this.spockPlace(state);events.push(['pose',0,0]);state.present=1;}
      state.deadline=(now+1500)>>>0;
    }
    spockDropCreate(state,now,events=[],actors={}) {
      // Original7:24fc constructs Scan before the independent flower/Poof.
      // Its second placement when absent is original behavior.
      state.phase=0;state.frame=0;state.replyDeadline=0;
      if(!state.present){events.push(['clear']);if(actors.place)actors.place(state,events);else this.spockPlace(state);}
      const load=cue=>{events.push(['load-sound',cue]);return actors.loadSound?actors.loadSound(cue,state):(state.soundAvailable?cue:0);};
      state.dropSound=load(1909);state.replySound=state.asyncCapable?load(1006):0;
      events.push(['construct-scan']);const scan={...state};this.spockScanCreate(scan,now,events);
      for(const key of ['seed','x','y','scanSound','quoteSound'])state[key]=scan[key];scan.quote=0;state.scan=scan;state.scanActive=1;state.scanDeadline=0;
      const flower={x:state.x,y:state.y,facing:state.direction};events.push(['construct-flower']);this.spockFlowerCreate(flower,events);state.flower=flower;
      const poof={x:state.x,y:state.y,facing:state.direction,depth:state.depth,seed:state.seed};events.push(['construct-poof']);this.spockPoofCreate(poof,events);state.seed=poof.seed;delete poof.seed;state.poof=poof;
      state.deadline=(now+1500)>>>0;
    }
    spockDropStep(state,now,events=[],actors={}) {
      // Original7:2a11, with separate scan and Flower/Poof service boundaries.
      now>>>=0;const scan=state.scan,word=n=>n<<16>>16,
        random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      if(state.scanActive){
        Object.assign(scan,{seed:state.seed,deadline:state.scanDeadline,current:state.current,present:state.present,blocked:state.blocked,drawingBlocked:state.drawingBlocked,
          asyncCapable:state.asyncCapable,scanSound:state.scanSound,quoteSound:state.quoteSound,soundLength:state.soundLength,propDone:state.propDone});
        this.spockScanStep(scan,now,events);state.scanDeadline=scan.deadline;state.seed=scan.seed;state.current=scan.current;state.present=scan.present;
      }
      let propDone=false;if(!state.blocked&&!state.drawingBlocked){events.push(['prop-step']);propDone=actors.flowerStep?actors.flowerStep(state,now,events):state.propDone;}
      if(now<state.deadline||state.blocked||state.drawingBlocked)return 0;
      state.deadline=(now+200)>>>0;if(!state.present)events.push(['clear']);let column=-1,depart=false;
      if(state.phase===0){scan.remaining=5;if(propDone){state.phase++;state.frame=3+random()%3;}}
      else if(state.phase===1){scan.remaining=5;state.frame=word(state.frame-1);if(state.frame<0){state.frame=0;state.phase++;}}
      else if(state.phase===2){scan.remaining=5;if(scan.pose===7){state.scanActive=0;state.frame=0;state.phase++;}}
      else if(state.phase===3){
        if(state.frame===0){events.push(['stop']);if(state.dropSound)events.push(['play',state.dropSound]);state.frame=word(state.frame+1);}
        if(state.frame===0)events.push(['clear']);events.push(['poof-step']);
        if(actors.poofStep?actors.poofStep(state,events):state.poofDone){state.phase++;state.frame=0;}state.deadline=(now+155)>>>0;
      }else if(state.phase===4){
        if(state.frame===0){events.push(['stop']);if(state.replySound)events.push(['play',state.replySound]);state.replyDeadline=(now+6260)>>>0;}
        column=this.data.actorData.dropTricorderFrames[state.frame];
        if(column===7&&now<state.replyDeadline){column=6;state.frame=word(state.frame-1);}
        events.push([column<7?'poof-next-symbols':'poof-hide']);
        if(column<7)actors.poofNextSymbols?.(state,events);else actors.poofHide?.(state,events);
        if([7,8,9].includes(column))state.deadline=(now+30)>>>0;
        state.frame=word(state.frame+1);if(state.frame===24){state.frame=0;state.phase++;}
      }else if(state.phase===5){
        if(state.frame===0){events.push(['prop-release']);actors.flowerRelease?.(state);}
        events.push(['pose',this.data.actorData.dropSetdown[state.frame],0]);
        if(state.frame<4){state.heldBank=4;state.heldFrame=6;events.push(['bank',9,4],['image',9,6],['part-center',9,4,108]);}
        state.frame=word(state.frame+1);if(state.frame===7){state.frame=0;state.phase++;}
      }else if(state.phase===6){state.current=13;depart=random()%6===0;}
      else throw new Error('Invalid original Spock drop phase');
      if(column>=0)for(let part=0;part<7;part++)events.push(['table','drop-tricorder',column,part,1]);
      if(!state.present){events.push(['transport']);state.present=1;}if(depart){events.push(['transport-out']);state.present=0;}return 1;
    }
    spockNomadPathStart(state,start,end) {
      // Original4:323e supplies spacing5, amplitude75 and one wave.
      state.path=this.spockPathCreate(start,end,1,5);state.index=0;
    }
    spockNomadMotionStep(state,mode,events=[]) {
      // Original4:3276 keeps the previous point and anchor when already done.
      const point=[state.x,state.y];if(this.spockPathPoint(state.path,state.index,mode,point))return 1;
      state.index=state.index+1<<16>>16;[state.x,state.y]=point;state.anchorX=state.x;state.anchorY=state.y;
      this.spockNomadCenter(state,events);return 0;
    }
    spockNomadCenter(state,events=[]) {
      const word=n=>n<<16>>16,w=word(state.rect[2]-state.rect[0]),h=word(state.rect[3]-state.rect[1]),left=word(state.x-Math.trunc(w/2)),top=word(state.y-Math.trunc(h/2));
      state.rect=[left,top,word(left+w),word(top+h)];events.push(['move',state.rect.slice()]);
    }
    spockNomadSpin(state,events=[]) {
      // Original4:3343 is anchor-relative jitter, with two RNG draws per call.
      const word=n=>n<<16>>16,random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      state.dx=1-random()%3;state.dy=1-random()%3;state.offsetX=word(state.offsetX+state.dx);state.offsetY=word(state.offsetY+state.dy);
      state.x=word(state.anchorX+state.dx);state.y=word(state.anchorY+state.dy);this.spockNomadCenter(state,events);
    }
    spockNomadDrawStep(state,now,events=[]) {
      // Original4:344c. Keep this on actual dirty draws: its color RNG is a
      // drawing side effect, and must not be advanced independently per frame.
      now>>>=0;events.push(['copy-body']);const data=this.data.spockSource.nomad,word=n=>n<<16>>16,
        random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      if(now>state.colorDeadline){
        state.colorDeadline=(now+300)>>>0;
        for(let i=0;i<5;i++){
          state.colors[i]=random()%2?data.lampColors[random()%4].slice():data.black.slice();
          if(state.depth<4)state.colors[i]=(random()%2?data.black:data.white).slice();
        }
      }
      for(let i=0;i<5;i++){
        const [x,y]=data.lampPositions[i],[w,h]=data.lampSizes[i],left=word(state.rect[0]+x),top=word(state.rect[1]+y);
        events.push(['fill',[left,top,word(left+w),word(top+h)],state.colors[i].slice()]);
      }
      events.push(['pen-mode',0]);
    }
    spockCloudMaskCommands(bounds,canvasBounds,randomState,events=[]) {
      // Original5:29d2. Two Spock RNG draws per scanline, also used by the
      // phaser target. Original x87 sqrt is truncated before jitter is added.
      const word=n=>n<<16>>16,width=word(bounds[2]-bounds[0]),radius=Math.trunc(width/2),
        random=()=>{randomState.seed=(Math.imul(randomState.seed,0x015a4e35)+1)>>>0;return(randomState.seed>>>16)&32767;};
      events.push(['begin'],['color',[65535,65535,65535]],['fill',bounds.slice(),[65535,65535,65535]],['color',[0,0,0]]);
      let leftOffset=0,rightOffset=0;
      for(let row=0;row<width;row++){
        const half=Math.trunc(Math.sqrt(Math.imul(row,radius*2-row)));
        leftOffset=word(leftOffset+1-random()%3);rightOffset=word(rightOffset+1-random()%3);
        const left=word(radius+leftOffset-half),right=word(radius+rightOffset+half),y=word(row+word(bounds[1]-canvasBounds[1]));
        if(word(canvasBounds[0]+4)>left)leftOffset=word(leftOffset+1);
        if(word(canvasBounds[2]-4)<right)rightOffset=word(rightOffset-1);
        if(left<right)events.push(['line',[left,y],[right,y]]);
      }
      events.push(['end']);return events;
    }
    spockFlowerCreate(state,events=[]) {
      // Original4:140a. Bank3302 is mirrored only for facing==1.
      const word=n=>n<<16>>16,[w,h]=state.size||this.data.spockSource.flower.dimensions,
        left=word(state.x+word(state.facing*64)-Math.trunc(w/2)),top=word(state.y+70-Math.trunc(h/2));
      state.bounds=[left,top,word(left+w),word(top+h)];state.frame=0;state.deadline=0;state.growing=1;
      events.push(['bank',3300,2,2,+(state.facing===1),0,0,0],['sprite-init'],['add',state.bounds.slice()]);
    }
    spockFlowerRelease(state) {
      // Original4:19fd deliberately preserves the previous deadline.
      state.frame=0;state.growing=0;
    }
    spockPoofGeometry(state) {
      const word=n=>n<<16>>16,data=this.data.spockSource.poof;
      state.rects=data.sizes.map(([w,h],i)=>{
        const [x,y]=data.centers[i],left=word(state.x-word(state.facing*x)-Math.trunc(w/2)),top=word(state.y+y-Math.trunc(h/2));
        return [left,top,word(left+w),word(top+h)];
      });
      state.imageRect=data.imageRect.slice();state.symbolBounds=data.symbolBounds.slice();state.types=data.symbolTypes.flat();state.positions=data.symbolPositions.flat();
    }
    spockPoofCreate(state,events=[]) {
      // Original4:1a16. Source5:29d2 consumes80 RNG draws before the two
      // initial dissolve requests; construction is part of the random stream.
      const data=this.data.spockSource.poof;this.spockPoofGeometry(state);
      state.frame=-1;state.symbols=-1;state.rect=[0,0,0,0];
      events.push(['canvas-init',state.imageRect.slice(),state.depth],['canvas-init',state.imageRect.slice(),state.depth]);
      this.spockCloudMaskCommands(state.imageRect,state.imageRect,state,events);
      events.push(['begin'],['color',[65535,65535,65535]],['fill',state.imageRect.slice(),[65535,65535,65535]],['color',[0,0,0]],['end'],
        ['dissolve-init',40,40,data.dissolveChunk,0],['dissolve-step'],['dissolve-step'],['sprite-init'],['add',data.initialRect.slice()]);
    }
    spockPoofStep(state,events=[]) {
      // Original4:21a5 advances on supplied callbacks, without a timer gate.
      if(state.frame===0)events.push(['begin'],['color',[65535,65535,65535]],['fill',this.data.spockSource.poof.imageRect.slice(),[65535,65535,65535]],['end']);
      state.frame=state.frame+1<<16>>16;if(state.frame>=15)return 1;
      events.push(['dissolve-step']);state.rect=state.rects[state.frame].slice();events.push(['move',state.rect.slice()]);return 0;
    }
    spockPoofNextSymbols(state,events=[]) {
      // Original4:275f advances the head symbols; it does not hide them.
      if(state.symbols<0){
        const word=n=>n<<16>>16,[,,w,h]=this.data.spockSource.poof.symbolBounds,
          left=word(state.x-Math.trunc(w/2)+word(state.facing*-7)),top=word(state.y-Math.trunc(h/2)-10);
        state.rect=[left,top,word(left+w),word(top+h)];
      }
      state.symbols=state.symbols+1<<16>>16;if(state.symbols>=8)state.symbols=0;events.push(['move',state.rect.slice()]);
    }
    spockPoofHide(state,events=[]) {
      const word=n=>n<<16>>16;state.symbols=-1;state.rect=this.data.spockSource.poof.hiddenRect.map((v,i)=>word(v+state.viewport[i%2]));events.push(['move',state.rect.slice()]);
    }
    spockPoofSymbol(state,type,offset,events=[]) {
      const word=n=>n<<16>>16;if(type<0||type>2)return;
      const center=[word(state.x-word(state.facing*offset[0])),word(state.y+offset[1])];
      for(const command of this.data.spockSource.poof.symbols.commands[type])events.push([command[0],...command.slice(1).map(point=>point.map((v,i)=>word(v+center[i%2])))]);
    }
    spockPoofDrawCommands(state,events=[]) {
      // Original4:22db/2871. Logical DC1=target,2=template,3=scratch.
      // These are exact primitive requests, not a native GDI raster claim.
      const word=n=>n<<16>>16,data=this.data.spockSource.poof;
      if(state.frame>=0&&state.frame<15){
        const [x,y,r,b]=state.rect,w=word(r-x),h=word(b-y);
        events.push(['color',data.color.slice()],['pen-mode',1]);if(state.depth<4)events.push(['pen-mode',2]);
        events.push(['bitblt',0x00cc0020,3,0,0,w,h,1,x,y],['bitblt',0x00b8074a,3,0,0,w,h,2,0,0],['bitblt',0x00cc0020,1,x,y,w,h,3,0,0]);
      }
      if(state.symbols>=0){
        events.push(['color',[0,0,0]],['pen-mode',6]);
        for(let i=0;i<3;i++)this.spockPoofSymbol(state,data.symbolTypes[i][state.symbols],data.symbolPositions[i],events);
      }
      events.push(['pen-mode',0],['color',[0,0,0]]);return events;
    }
    spockDropGraphStep(state,now,events=[]) {
      // Original7:2a11 with actual4 Flower/Poof readiness, no chosen durations.
      const flower=state.flower,poof=state.poof;
      Object.assign(poof,{x:state.x,y:state.y,facing:state.facing,depth:state.depth,viewport:state.viewport});
      if(!poof.rects)this.spockPoofGeometry(poof);
      return this.spockDropStep(state,now,events,{
        flowerStep:(_,time,out)=>this.spockFlowerStep(flower,time,out),
        flowerRelease:()=>this.spockFlowerRelease(flower),
        poofStep:(_,out)=>this.spockPoofStep(poof,out),
        poofNextSymbols:(_,out)=>this.spockPoofNextSymbols(poof,out),
        poofHide:(_,out)=>this.spockPoofHide(poof,out)
      });
    }
    spockFlowerStep(state,now,events=[]) {
      // Original4:1801: the prop grows/shrinks from a baseline rectangle.
      // Two frame increments per normal update are intentional source behavior.
      const word=n=>n<<16>>16;if(state.frame>15)return 1;now>>>=0;if(now<state.deadline)return 0;
      state.deadline=(now+200)>>>0;
      if(state.growing&&state.frame===0)state.deadline=(now+3000)>>>0;
      else{
        const index=state.growing?state.frame:15-state.frame,w=word(state.bounds[2]-state.bounds[0]),h=word(state.bounds[3]-state.bounds[1]),center=Math.trunc(word(state.bounds[2]+state.bounds[0])/2),
          width=Math.trunc(word(w*index)/30),height=Math.trunc(word(h*index)/15);
        state.frame=word(state.frame+1);state.rect=[word(center-width),word(state.bounds[3]-height),word(center+width),state.bounds[3]];events.push(['move',state.rect.slice()]);
      }
      state.frame=word(state.frame+1);return 0;
    }
    spockGreetingCreate(state,now,events=[],actors={}) {
      // Original8:0e05. The pose helper and transport remain drawing requests.
      state.phase=0;state.frame=0;state.finishDeadline=0;
      if((state.facing??state.direction)===1){if(actors.mirror)actors.mirror(state,events);else events.push(['scan']);}
      events.push(['load-sound',1001]);state.sound=actors.loadSound?actors.loadSound(1001,state):state.soundAvailable===false?0:1001;state.deadline=(now+1500)>>>0;
    }
    spockGreetingStep(state,now,events=[],actors={}) {
      // Original8:0f18/1121; seven arm positions, not a generic pose cycle.
      now>>>=0;if(now<state.deadline||state.blocked||state.drawingBlocked)return 0;
      const pose=()=>{
        const i=state.frame>3?6-state.frame:state.frame;
        state.deadline=(now+[250,250,250,500][i])>>>0;
        if(state.frame===0){
          events.push(['clear']);state.banks.splice(0,3,6,3,0);state.images.splice(0,3,0,4,4);
          events.push(['bank',0,6],['bank',1,3],['bank',2,0],['image',0,0],['image',1,4],['image',2,4]);
          events.push(['part-center',0,12,73],['part-center',1,8,29],['part-center',2,0,0]);
        }
        state.banks[3]=5;state.images[3]=[5,8,6,7][i];events.push(['bank',3,5],['image',3,state.images[3]],['part-center',3,...[[20,32],[2,32],[2,20],[-6,21]][i]]);
      };
      if(state.phase===0){if(actors.place)actors.place(state,events);else events.push(['point']);pose();events.push(['transport']);state.present=1;state.phase++;}
      else if(state.phase===1){
        if(state.frame===1){state.finishDeadline=(now+3930)>>>0;if(state.asyncCapable&&state.sound)events.push(['play',state.sound]);}
        if(state.frame===4&&!state.asyncCapable&&state.sound)events.push(['get-rect'],['move-spock'],['validate'],['play',state.sound]);
        pose();state.frame++;if(state.frame>=7){state.phase++;state.frame=0;state.deadline=(state.finishDeadline+400)>>>0;}
      }else if(state.phase===2){events.push(['transport-out']);state.present=0;state.current=13;}
      return 1;
    }
    spockSaluteCreate(state,now,events=[],actors={}) {
      // Original8:12a1. Cue1503 is separate from the greeting's1001.
      state.phase=0;state.frame=0;if((state.facing??state.direction)===1){if(actors.mirror)actors.mirror(state,events);else events.push(['scan']);}
      events.push(['load-sound',1503]);state.sound=actors.loadSound?actors.loadSound(1503,state):state.soundAvailable===false?0:1503;
      if(!state.present){if(actors.place)actors.place(state,events);else events.push(['point']);events.push(['clear']);}
      state.deadline=(now+1500)>>>0;
    }
    spockSaluteStep(state,now,events=[]) {
      // Original8:13e6. The lifted hand is bank5/frame1, not a head frame.
      now>>>=0;if(now<state.deadline||state.blocked||state.drawingBlocked)return 0;
      const random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      state.deadline=(now+150)>>>0;let depart=false;
      if(state.phase===0){
        events.push(['pose',0,0]);
        if(state.frame===1||state.frame===3){state.images[3]=18;events.push(['image',3,18],['part-center',3,14,29]);}
        if(state.frame===2){
          if(state.sound&&state.asyncCapable)events.push(['play',state.sound]);
          state.images[3]=1;events.push(['image',3,1],['part-center',3,14,13]);state.deadline=(state.deadline+1240+random()%100)>>>0;
          if(!state.asyncCapable&&state.sound)events.push(['get-rect'],['move-spock'],['validate'],['play',state.sound]);
        }
        state.frame++;if(state.frame===5){state.phase++;state.frame=0;}
      }else if(state.phase===1){depart=random()%6===0;state.current=13;}
      if(!state.present){events.push(['transport']);state.present=1;}
      if(depart){events.push(['transport-out']);state.present=0;}return 1;
    }
    spockNomadCreate(state,now,events=[],actors={}) {
      // Original7:2f44. Nested actor constructors are explicit requests; their
      // own initialization must be performed by the unified caller in order.
      const word=n=>n<<16>>16,random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      if(state.viewport?.length===4)[state.left,,state.width,state.height]=state.viewport;
      state.arrive=+!state.present;if(state.arrive){if(actors.place)actors.place(state,events);else events.push(['point']);events.push(['clear']);state.present=1;}
      events.push(['construct-scan']);actors.createScan?.(state,now,events);
      events.push(['construct-nomad']);actors.createNomad?.(state,now,events);
      const from=[Math.trunc(state.width/2)>state.x?word(state.width+50):word(state.left-50),random()%state.height],to=[word(state.x+(state.facing??state.direction)*60),word(state.y+30)];
      events.push(['nomad-path',from,to]);actors.path?.(state,from,to,events);
      events.push(['load-sound',1912]);state.nomadSound=actors.loadSound?actors.loadSound(1912,state):state.soundAvailable===false?0:1912;
      state.phase=0;state.spinDeadline=0;state.quoteDeadline=0;state.plays=state.asyncCapable?0:2;state.deadline=(now+1000)>>>0;
    }
    spockNomadStep(state,now,events=[],actors={}) {
      // Original7:32f5. Motion/scan completion and points are supplied actor
      // contracts; no invented duration replaces either readiness predicate.
      now>>>=0;const word=n=>n<<16>>16,random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      if(state.arrive){events.push(['pose',0,0]);state.present=0;state.arrive=0;events.push(['transport']);state.present=1;return 1;}
      let result=1,depart=false;
      if(state.phase===0){
        if(now<state.deadline||state.blocked||state.drawingBlocked)return 0;
        state.deadline=(now+50)>>>0;events.push(['nomad-step',1]);if(actors.move?actors.move(state,1,events):state.propDone)state.phase++;
        events.push(['look',state.propPoint[0],word(state.propPoint[1]-45)]);
      }else if(state.phase===1){
        if(now>state.spinDeadline){state.spinDeadline=(now+180)>>>0;events.push(['nomad-spin']);actors.spin?.(state,events);}
        events.push(['nested-scan']);
        if(actors.scan)result=actors.scan(state,now,events);
        else{state.current=state.scanCurrent;state.deadline=state.scanDeadline;result=state.scanResult;}
        if(state.current===13){
          state.current=12;const to=[random()%2?word(state.width+50):word(state.left-50),random()%state.height];
          const from=state.propPoint.slice();events.push(['nomad-path',from,to]);actors.path?.(state,from,to,events);state.phase++;
        }
      }else if(state.phase===2){
        if(now<state.deadline||state.blocked||state.drawingBlocked)return 0;
        if(now>state.quoteDeadline&&state.plays<3&&state.nomadSound){state.plays++;state.quoteDeadline=(now+state.soundLength+random()%500+500)>>>0;events.push(['play',state.nomadSound]);}
        state.deadline=(now+50)>>>0;events.push(['nomad-step',-1]);
        if(actors.move?actors.move(state,-1,events):state.propDone){state.current=13;depart=random()%6===0;}
        events.push(['look',...state.propPoint]);
      }
      if(depart){events.push(['transport-out']);state.present=0;}return result;
    }
    spockNomadGraphStep(state,now,events=[]) {
      // Original7/4 graph. All nested helpers share the caller's RNG, including
      // the two jitter draws before scan and the optional subsequent draw.
      const prop=state.prop,scan=state.scan;
      const point=()=>state.propPoint=[prop.x,prop.y];point();
      prop.path=this.spockPathCreate(prop.start,prop.end,1,5);
      const result=this.spockNomadStep(state,now,events,{
        move:(_,mode,out)=>{const done=this.spockNomadMotionStep(prop,mode,out);point();return done;},
        spin:(_,out)=>{prop.seed=state.seed;this.spockNomadSpin(prop,out);state.seed=prop.seed;delete prop.seed;point();},
        scan:(_,time,out)=>{
          const shared=['seed','deadline','current','present','blocked','drawingBlocked','asyncCapable','scanSound','quoteSound'];
          for(const key of shared)scan[key]=state[key];scan.soundLength=state.scanSoundLength;
          const done=this.spockScanStep(scan,time,out);
          for(const key of ['seed','deadline','current','present'])state[key]=scan[key];
          for(const key of [...shared,'soundLength'])delete scan[key];return done;
        },
        path:(_,start,end)=>{prop.start=start.slice();prop.end=end.slice();this.spockNomadPathStart(prop,start,end);}
      });
      if(state.draw){prop.seed=state.seed;prop.depth=state.depth;this.spockNomadDrawStep(prop,now,events);state.seed=prop.seed;delete prop.seed;delete prop.depth;}
      delete prop.path;delete state.propPoint;return result;
    }
    spockLyrePropCreate(state,events=[]) {
      // Original4:0d49 initializes bank7/frame1 (3301),26x55 offscreen.
      const word=n=>n<<16>>16,[,,right,bottom]=state.viewport,rect=[right,bottom,word(right+26),word(bottom+55)];
      events.push(['add-lyre',rect]);return {x:0,y:0,remaining:0,direction:0,deadline:0,index:0,start:[0,0],target:[0,0],rect,viewport:state.viewport.slice()};
    }
    spockLyreGraphCreate(state,now,events=[],actors={}) {
      // Portable policy for undefined original stack inputs, supported by
      // one native right-to-left constructor observation, not a source rule.
      state.legacyDirection??='toward-target';
      return this.spockLyreCreate(state,now,events,{...actors,
        createProp:()=>this.spockLyrePropCreate(state,events),
        propStart:(_,from,to,passes)=>{
          const direction=state.legacyDirection==='toward-target'?(to[0]>from[0]?1:-1):state.legacyDirection;
          this.spockLyrePropStart(state.prop,from,to,passes,direction,state);
        }
      });
    }
    spockLyrePropStart(prop,start,target,passes,legacyDirection,randomState) {
      // Original4:10c2 compares uninitialized caller stack words. Its result
      // must be supplied explicitly; emulator selector order is not evidence
      // for the native direction. Subsequent controller/path operations are
      // source-qualified separately from the native bitmap compositor.
      if(legacyDirection!==-1&&legacyDirection!==1)throw new RangeError('Flying lyre requires an explicit legacy start direction');
      const word=n=>n<<16>>16,random=()=>{randomState.seed=(Math.imul(randomState.seed,0x015a4e35)+1)>>>0;return(randomState.seed>>>16)&32767;},
        [left,,right,bottom]=prop.viewport;
      prop.start=start.slice();prop.target=target.slice();prop.direction=legacyDirection;prop.remaining=passes;prop.index=0;
      const end=passes===1?target.slice():[legacyDirection===1?word(right+50):word(left-50),random()%bottom];
      prop.path=this.spockPathCreate(start,end,1+random()%2,10);
    }
    spockLyrePropStep(prop,now,randomState,events=[]) {
      // Original4:11c0: final approach eases, other passes are linear.
      if(prop.remaining<=0)return 1;now>>>=0;if(now<prop.deadline)return 0;prop.deadline=(now+45)>>>0;
      const word=n=>n<<16>>16,random=()=>{randomState.seed=(Math.imul(randomState.seed,0x015a4e35)+1)>>>0;return(randomState.seed>>>16)&32767;},
        point=[prop.x,prop.y],[left,,right,bottom]=prop.viewport;
      if(this.spockPathPoint(prop.path,prop.index,prop.remaining===1?1:0,point)){
        prop.remaining=word(prop.remaining-1);
        if(prop.remaining){
          prop.direction=word(-prop.direction);prop.index=0;
          const start=[prop.direction===-1?word(right+50):word(left-50),random()%bottom],
            end=prop.remaining===1?prop.target.slice():[prop.direction===1?word(right+50):word(left-50),random()%bottom];
          prop.path=this.spockPathCreate(start,end,1+random()%2,10);
        }
      }
      prop.index=(prop.index+1)>>>0;[prop.x,prop.y]=point;this.spockNomadCenter(prop,events);return 0;
    }
    spockLyrePropHide(prop,events=[]) {
      // Original4:13af leaves the timer and pass state alone.
      const word=n=>n<<16>>16,[,,right,bottom]=prop.viewport,w=word(prop.rect[2]-prop.rect[0]),h=word(prop.rect[3]-prop.rect[1]);
      prop.rect=[right,bottom,word(right+w),word(bottom+h)];events.push(['move',prop.rect.slice()]);
    }
    spockLyreStep(state,now,events=[],actors={}) {
      // Original7:1f11. Look/flight and sprite requests are declared contracts.
      now>>>=0;const word=n=>n<<16>>16,data=this.data.actorData,
        random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      if(state.propActive&&!state.blocked&&!state.drawingBlocked&&state.present&&(state.frame!==0||state.phase!==0)){
        events.push(['prop-step']);if(actors.propStep?actors.propStep(state,now,events):state.propDone){
          if(state.phase===0){state.phase=1;state.frame=1;}
          if(state.phase===4){state.phase=5;state.frame=0;}
        }
      }
      if(now<state.deadline||state.blocked||state.drawingBlocked)return 0;
      state.deadline=(now+175)>>>0;let selector=-1,depart=false;
      if(state.phase===0){if(state.frame===0)events.push(['clear']);events.push(['look',...state.propPoint]);state.frame=word(state.frame+1);}
      else if(state.phase===1){
        if(state.frame===2&&state.propActive){state.propActive=0;events.push(['prop-update']);if(actors.propHide)actors.propHide(state,events);}
        selector=state.frame;state.frame=word(state.frame+1);if(state.frame>8){state.frame=0;state.phase++;}
      }else if(state.phase===2){
        events.push(['clear']);for(let part=0;part<6;part++)events.push(['table','lyre',1,part,1]);
        if(state.armSwung){
          const dx=word(-state.direction);state.armRect=state.armRect.map((v,i)=>word(v+(i%2===0?dx:3)));events.push(['offset-arm',dx,3]);
        }
        if(state.headTurn){state.headFrame=3;events.push(['image',2,3],['part-center',2,-1,3]);}
        state.armSwung=+!state.armSwung;state.headTurn=random()%2;
        const slot=data.lyrePhrases[state.phraseRow][state.phraseIndex];
        if(slot<0){state.phase++;state.frame=0;}
        else{state.deadline=(now+word(state.lengths[slot])+random()%150+100)>>>0;if(state.sounds[slot])events.push(['play',state.sounds[slot]]);state.phraseIndex=word(state.phraseIndex+1);}
      }else if(state.phase===3){
        selector=word(7-state.frame);state.frame=word(state.frame+1);
        if(selector<0){
          if(random()%6===0){depart=true;state.current=13;}
          else{
            const margin=Math.trunc(word(state.width)/10),y=word(state.y+margin-random()%(margin*2)),x=random()%2?-40:word(state.width+40),from=[word(state.x-6),word(state.y+85)];
            events.push(['prop-start',from,[x,y],1]);if(actors.propStart)actors.propStart(state,from,[x,y],1,events);
            state.propActive=1;state.frame=0;state.phase++;events.push(['prop-step']);if(actors.propStep)actors.propStep(state,now,events);events.push(['look',...from]);
          }
        }
      }else if(state.phase===4)events.push(['look',...state.propPoint]);
      else if(state.phase===5){state.current=13;events.push(['pose',0,0]);depart=random()%6===0;}
      else throw new Error('Invalid original Spock lyre phase');
      if(selector>=0)events.push(['clear']);
      if(selector>=7)for(let part=0;part<6;part++)events.push(['table','lyre',0,part,1]);
      else if(selector>=0){events.push(['pose',data.lyreHandFrames[selector],1]);state.heldBank=7;events.push(['bank',9,7]);state.heldFrame=1;events.push(['image',9,1],['part-center',9,...data.lyreHandCenters[selector]]);}
      if(!state.present){events.push(['pose',0,0],['transport']);state.present=1;}
      if(depart){events.push(['transport-out']);state.present=0;}return 1;
    }
    spockLyreGraphStep(state,now,events=[]) {
      // Original7:1f11 +4:10c2/11c0/13af share the module random stream.
      // The legacy comparison policy is explicit: native Start reads two
      // uninitialized stack words, unrelated to its endpoint coordinates.
      const prop=state.prop;
      return this.spockLyreStep(state,now,events,{
        propStep:()=>{const result=this.spockLyrePropStep(prop,now,state,events);state.propPoint=[prop.x,prop.y];return result;},
        propHide:()=>this.spockLyrePropHide(prop,events),
        propStart:(_,from,to,passes)=>{
          const direction=state.legacyDirection==='toward-target'?(to[0]>from[0]?1:-1):state.legacyDirection;
          this.spockLyrePropStart(prop,from,to,passes,direction,state);
        }
      });
    }
    spockMeldStep(state,now,events=[]) {
      // Original7:1336, including its independently scheduled Horta and scan.
      now>>>=0;const horta=state.horta,scan=state.scan,word=n=>n<<16>>16,
        random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;},
        mode=value=>{events.push(['horta-mode',value]);horta.mode=value;if(value===4){horta.motionDeadline=0;horta.moving=1;}};
      if(!state.blocked&&!state.drawingBlocked){horta.seed=state.seed;this.spockHortaStep(horta,now,events);state.seed=horta.seed;delete horta.seed;}
      let scanResult=0;
      if(state.scanActive){
        Object.assign(scan,{seed:state.seed,deadline:state.scanDeadline,current:state.current,present:state.present,blocked:state.blocked,drawingBlocked:state.drawingBlocked,
          asyncCapable:state.asyncCapable,scanSound:state.scanSound,quoteSound:state.quoteSound,soundLength:state.soundLength,propDone:state.propDone});
        scanResult=this.spockScanStep(scan,now,events);state.scanDeadline=scan.deadline;state.seed=scan.seed;state.current=scan.current;state.present=scan.present;
      }
      if(now<state.deadline&&state.current===3)return scanResult;
      if(state.blocked||state.drawingBlocked)return 0;
      state.deadline=(now+175)>>>0;let pose,draw=false;
      if(state.phase===0){
        if(state.current===13){state.frame=0;state.phase++;state.current=3;state.scanActive=0;}
        scan.remaining=word(state.x-50)<horta.x&&word(state.x+50)>horta.x?-1:5;
        if(word(state.x-5)<horta.x&&horta.direction===1||word(state.x+5)>horta.x&&horta.direction===-1){state.departing=0;mode(1);}
      }else if(state.phase===1){
        if(state.frame===0)events.push(['clear']);pose=word(state.frame+1);state.frame=word(state.frame+1);
        if(pose>4){state.phase++;state.frame=0;}else draw=true;
      }else if(state.phase===2){
        if(state.frame===0)state.frame=4;pose=state.frame;
        if(state.frame===4){state.frame=5;state.deadline=(now+random()%500+500)>>>0;mode(1);}
        else if(state.frame===5){state.frame=4;if(state.meldSound)events.push(['play',state.meldSound]);mode(3);state.deadline=(now+1590)>>>0;}
        state.remaining=word(state.remaining-1);if(state.remaining<0){state.phase++;state.frame=0;}draw=true;
      }else if(state.phase===3){
        pose=word(4-state.frame);state.frame=word(state.frame+1);
        if(pose<2){state.phase++;state.frame=0;state.departing=1;}else draw=true;
      }else if(state.phase===4){
        const outside=radius=>word(state.x+radius)<horta.x||word(state.x-radius)>horta.x;
        if(state.frame===0){mode(0);events.push(['pose',horta.direction===1?6:5,1]);state.frame++;}
        else if(state.frame===1&&outside(50)){events.push(['pose',horta.direction===1?3:1,1]);state.frame++;}
        else if(state.frame===2&&outside(120)){events.push(['pose',horta.direction===1?4:2,1]);state.frame++;}
        else if(state.frame===3&&outside(190)){events.push(['pose',horta.direction===1?3:1,1]);state.frame++;scan.phase=0;scan.frame=0;state.scanActive=1;}
        else if(state.frame===4)scan.remaining=5;
        if(horta.direction===1&&horta.rect[0]>640||horta.direction===-1&&horta.rect[2]<0){
          if(state.scanActive){state.frame=word(state.frame+1);scan.remaining=-1;}else state.current=13;
        }
      }else throw new Error('Invalid original Spock mind-meld phase');
      if(draw){
        if(pose===0)events.push(['pose',0,0]);else if(pose===1)events.push(['pose',random()%2?5:6,0]);
        else for(let part=0;part<7;part++)events.push(['table','mind-meld',pose-1,part,1]);
      }
      return 1;
    }
    spockHortaStep(state,now,events=[]) {
      // Original4:0a8b: mode2 freezes the pose; mode3 animates at25ms.
      now>>>=0;if(now<state.deadline)return;
      const word=n=>n<<16>>16,random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      state.deadline=(now+200)>>>0;
      if(state.mode===0)state.x=word(state.x+state.direction*9);
      else if(state.mode===2)return;
      else if(state.mode===3)state.deadline=(now+25)>>>0;
      else if(state.mode===4){
        if(state.moving){
          if(now>state.motionDeadline){state.moving=0;state.motionDeadline=(now+random()%600+1200)>>>0;}
          state.x=word(state.x+state.direction*9);
        }else if(now>state.motionDeadline){state.moving=1;state.motionDeadline=(now+random()%2000+4000)>>>0;}
      }
      state.frame=word(state.frame+1);if(state.frame===3)state.frame=0;
      const image=(state.bankAlignment?this.data.spockSource.graphics.native.hortaFrames:this.data.spockSource.horta.bankFrames)[state.frame],w=image.w,h=image.h,rect=[0,0,w,h],left=word(state.x-Math.trunc(w/2));
      events.push(['frame',state.frame],['image',rect],['mask',rect]);
      state.rect=[left,state.y,word(left+w),word(state.y+h)];events.push(['destination',state.rect]);
    }
    spockCommunicatorStep(state,now,events=[]) {
      // Original7:0d3d returns0 for its quote-only and departure callbacks.
      now>>>=0;if(now<state.deadline||state.blocked||state.drawingBlocked)return 0;
      const word=n=>n<<16>>16;state.deadline=(now+200)>>>0;if(!state.present)events.push(['clear']);
      let pose,force=1;
      if(state.phase===0){
        pose=state.frame;state.frame=word(state.frame+1);
        if(state.frame===6){state.phase++;state.frame=0;}
        if(state.frame===4&&state.asyncCapable&&state.chirpSound)events.push(['play',state.chirpSound]);force=0;
      }else if(state.phase===1){
        state.deadline=(now+940)>>>0;if(state.quoteSound)events.push(['play',state.quoteSound]);state.phase++;return 0;
      }else if(state.phase===2){
        pose=word(3-state.frame);
        if(pose<0){events.push(['transport-out']);state.present=0;state.current=13;return 0;}
        state.frame=word(state.frame+1);
      }else throw new Error('Invalid original Spock communicator phase');
      if(pose===0)events.push(['pose',0,0]);else for(let part=0;part<7;part++)events.push(['table','communicator',pose-1,part,force]);return 1;
    }
    spockScanStep(state,now,events=[],actors={}) {
      // Original7:0454. The moving prop and raster requests remain contracts.
      now>>>=0;if(state.blocked||state.drawingBlocked)return 0;
      const word=n=>n<<16>>16,random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      if(now>state.scanDeadline&&state.phase===1){
        state.scanDeadline=(now+540)>>>0;if(state.scanSound&&state.asyncCapable)events.push(['play',state.scanSound]);
      }
      if(state.propActive){
        state.remaining=5;
        if(now>state.propDeadline){
          events.push(['prop-step']);
          if(actors.flowerStep?actors.flowerStep(state,now,events):state.propDone){
            if(state.propReturning){state.propReturning=0;state.propDeadline=(now+random()%3000+3000)>>>0;events.push(['prop-release']);actors.flowerRelease?.(state);}
            else state.propActive=0;
          }
        }
      }
      if(now<state.deadline)return 0;state.deadline=(now+200)>>>0;
      if(!state.present)events.push(['clear']);let pose,force=1;
      if(state.phase===0){
        pose=state.frame;
        if(state.frame===5){
          state.frame=4;state.phase++;state.deadline=(now+100)>>>0;state.scanDeadline=(now+640)>>>0;
          if(state.scanSound)events.push(['play',state.scanSound]);state.pulse=0;return 1;
        }
        state.frame=word(state.frame+1);force=0;
      }else if(state.phase===1){
        if(state.pulse){
          state.deadline=(now+200)>>>0;pose=state.pulse===2?4:5;
          if(state.pulse===3)state.pulse=-1;state.pulse=word(state.pulse+1);
        }else{
          state.deadline=(now+random()%600+600)>>>0;pose=random()%2?6:7;
          if(random()%3===0)state.pulse=1;
        }
        const old=state.remaining;state.remaining=word(old-1);if(old<0&&state.pulse===0){state.phase++;state.frame=0;}
      }else if(state.phase===2){
        pose=word(4-state.frame);if(pose===3)events.push(['stop']);state.frame=word(state.frame+1);
        if(state.frame===5){
          state.phase++;if(state.asyncCapable&&state.quote&&state.quoteSound){state.deadline=(now+state.soundLength+200)>>>0;events.push(['play',state.quoteSound]);}
        }
      }else if(state.phase===3){
        if(!state.asyncCapable&&state.quoteSound&&state.quote)events.push(['play',state.quoteSound]);
        random();state.current=13;return 1;
      }else throw new Error('Invalid original Spock scan phase');
      state.pose=pose;
      if(pose===0)events.push(['pose',0,0]);else for(let part=0;part<7;part++)events.push(['table','scan',pose-1,part,force]);
      if(!state.present){events.push(['transport']);state.present=1;}return 1;
    }
    spockWalkCreate(state,now,events=[]) {
      // Original8:0168. In particular action11 always starts beyond an edge;
      // its discarded random coin and doubled-X target are source behavior.
      const word=n=>n<<16>>16,random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;},
        [left,,right]=state.viewport,direction=state.direction;
      state.left=left;state.width=right;
      state.boundaryMargin=Math.trunc(this.data.bitmaps['3276'].w/2)+10;state.pattern=random()%4;state.phase=0;state.frame=0;state.carryQuoted=0;
      const cue=state.current===6?1004:1200;events.push(['load-sound',cue]);state.walkSound=state.soundAvailable?cue:0;
      if(state.current===6){
        if(!state.present){
          this.spockPlace(state);if(random()%2){state.present=1;state.x=direction===1?word(left-state.marginX):word(right+state.marginX);}
          state.carryQuoted=+(random()%3===0);
        }
        const distance=direction===1?word(right-state.x):word(state.x-left);
        state.remaining=Math.min(Math.trunc(Math.trunc(distance/44)/2),20);
        const divisor=word(state.remaining+1);if(!divisor)throw new RangeError('Original Spock walk constructor has no valid round divisor');
        state.remaining=1+random()%divisor;
        const target=word(state.x+word(direction*word(word((state.remaining-1)*44)+86))),margin=state.boundaryMargin,
          inside=word(left+margin)<target&&word(right-margin)>target,
          beyond=word(left-margin)>target&&direction===-1||word(right+margin)<target&&direction===1;
        if(!inside&&!beyond)state.remaining=word(state.remaining+5);
      }else{
        state.remaining=500;state.phase=2;this.spockPlace(state);state.carryQuoted=0;random();
        state.x=direction===1?word(left-50):word(right+50);state.present=1;
      }
      state.target=[word(word(state.x*2)+word(direction*word(word((state.remaining-1)*44)+86))),state.y];state.soundDeadline=0;state.quote=random()%3;
      if(!state.asyncCapable&&state.present&&state.walkSound)events.push(['play',state.walkSound]);
    }
    spockWalkStep(state,now,events=[],actors={}) {
      // Original8:0643 actions6/11. Post-constructor inputs and rendering/sound
      // services are explicit until the complete Spock scene is integrated.
      now>>>=0;if(now<state.deadline||state.blocked||state.drawingBlocked)return 0;
      const word=value=>value<<16>>16,move=delta=>state.x=word(state.x+state.direction*delta),
        random=()=>{state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      state.deadline=(now+100)>>>0;let column=-1,depart=false;
      if(state.phase===0){
        const pose=this.data.actorData.walkIntro[state.pattern][state.frame];
        if(pose<0){state.frame=0;state.phase++;}
        else{state.deadline=(now+([0,1,3].includes(pose)?120:500))>>>0;events.push(['pose',pose,0]);state.frame++;}
      }else if(state.phase===1){
        if(state.frame===6){state.frame=3;state.phase++;move(16);state.deadline=0;return 0;}
        column=state.frame++;
      }else if(state.phase===2){
        if(state.frame===0)move(44);column=state.frame+6;state.frame++;
        if(state.frame===7){
          state.frame=0;state.remaining=word(state.remaining-1);
          if(now>state.soundDeadline&&state.quote&&state.asyncCapable){
            state.soundDeadline=(now+state.soundLength+random()%1000+1000)>>>0;events.push(['play']);
          }
          if(state.remaining<=0)state.phase++;
        }
      }else if(state.phase===3){
        if(state.frame<=4){if(state.frame===0)move(42);column=state.frame+6;}
        else if(state.frame===5)column=13;
        else if(state.frame===6){column=14;state.frame=0;state.phase++;}
        state.frame++;
      }else if(state.phase===4){
        move(28);if(state.soundDeadline>state.deadline)state.deadline=state.soundDeadline;
        events.push(['pose',0,0]);depart=random()%6===0;state.current=13;
      }
      if(column>=0)for(let part=0;part<8;part++)events.push(['table','walk',column,part,1]);
      if(state.current===11){
        events.push(['image',5,2]);if(actors.carryArm)actors.carryArm(state,events);else events.push(['walk-phaser-arm']);
        events.push(['bank',9,1],['image',9,8]);if(actors.carryHeld)actors.carryHeld(state,events);else events.push(['walk-phaser-held']);
        state.deadline=(state.deadline+50)>>>0;
        if(!state.carryQuoted&&state.asyncCapable&&
          (state.direction===1&&Math.trunc(word(state.width)/3)<state.x||state.direction===-1&&Math.trunc(word(state.width*2)/3)>state.x)){
          if(state.walkSound)events.push(['play']);state.carryQuoted=1;
        }
      }
      if(!state.present){events.push(['transport']);state.present=1;}
      if(depart){events.push(['transport-out']);state.present=0;}
      const left=state.left??state.viewport?.[0]??0,right=state.viewport?.length===4?state.viewport[2]:state.width,margin=state.boundaryMargin??39;
      if(state.x<word(left-margin)&&state.direction===-1||state.x>word(right+margin)&&state.direction===1){state.current=13;state.present=0;}
      return 1;
    }
    spockWalkPhaserArm(figure) {
      // Original8:0a29–0b12, after the walking table updated the head rect.
      const word=n=>n<<16>>16,r=figure.rects[2],image=this.data.bitmaps['3247'],
        x=Math.trunc(word(r[0]+r[2])/2),y=Math.trunc(word(r[1]+r[3])/2),
        left=word(x-Math.trunc(image.w/2)-word(figure.direction*4)),top=word(y-Math.trunc(image.h/2)+8);
      return figure.rects[5]=[left,top,word(left+image.w),word(top+image.h)];
    }
    spockWalkPhaserHeld(figure) {
      // Original8:0b15–0c18, source head-bank image8 is the small phaser.
      const word=n=>n<<16>>16,r=figure.rects[3],image=this.data.bitmaps['3208'],
        x=Math.trunc(word(r[0]+r[2])/2),y=Math.trunc(word(r[1]+r[3])/2),
        left=word(x-Math.trunc(image.w/2)-word(figure.direction*2)),top=word(y-Math.trunc(image.h/2)-5);
      return figure.rects[9]=[left,top,word(left+image.w),word(top+image.h)];
    }
    spockWalkPhaserGraphStep(state,now,events=[]) {
      const figure=state.figure;let applied=0;
      const apply=()=>{
        figure.x=state.x;figure.y=state.y;figure.direction=state.direction;
        for(;applied<events.length;applied++)this.spockSpriteApply(figure,events[applied]);
      };
      const result=this.spockWalkStep(state,now,events,{
        carryArm:(_,out)=>{apply();out.push(['rect',5,this.spockWalkPhaserArm(figure).slice()]);},
        carryHeld:(_,out)=>{apply();out.push(['rect',9,this.spockWalkPhaserHeld(figure).slice()]);}
      });
      apply();figure.bounds=this.spockSpriteBounds(figure);return result;
    }
    spockSceneCreate(width,height,seed,services={}) {
      // Source5:0a73–0b46 constants; caller supplies the seed and modern
      // graphics/sound capabilities. This is not a Windows host-timing claim.
      const bankAlignment=services.bankAlignment!==false,figureWidth=bankAlignment?93:88;
      const scene={width,height,viewport:[0,0,width,height],seed:seed>>>0,x:100,y:100,direction:-1,bankAlignment,
        current:13,previous:13,history:Array(20).fill(-2),deadline:0,present:0,blocked:0,drawingBlocked:0,
        drawingDeadline:0,suppress:0,soundEnabled:0,soundPending:0,lastPhaserPoint:[0,0],
        asyncCapable:services.asyncCapable===false?0:1,soundAvailable:services.soundAvailable!==false,depth:services.depth??8,
        marginX:figureWidth,marginY:123,clock:0,origin:[0,0],bounds:[0,0,0,0],spriteRect:[0,0,10,10],savedRect:[0,0,10,10],
        figureCapacity:[figureWidth,123],backgroundMaximum:[300,300],
        transportSound:services.soundAvailable===false?0:1900,scanSound:0,quoteSound:0,thirdSound:0,dropSound:0,replySound:0,nomadSound:0,actor:null};
      Object.defineProperty(scene,'facing',{enumerable:true,get:()=>scene.direction,set:value=>{scene.direction=value;}});
      Object.defineProperty(scene,'services',{value:services,writable:true});scene.figure=this.spockSpriteCreate(100,100,-1);return scene;
    }
    spockSceneSoundLength(scene,cue,services=scene.services) {
      if(!cue)return 0;const value=services.soundLength?services.soundLength(cue,scene):this.data.spockSource.soundMilliseconds?.[String(cue)];
      if(!Number.isFinite(value)||value<0)throw new Error('Missing original Spock cue length '+cue);return Math.trunc(value);
    }
    spockSceneActorState(scene,action) {
      const actor={action,phase:0,frame:0,figure:scene.figure};
      const keys=['seed','x','y','direction','facing','current','present','deadline','blocked','drawingBlocked','asyncCapable','soundAvailable','depth','viewport','marginX','marginY','bankAlignment','lastPhaserPoint','scanSound','quoteSound','dropSound','replySound','nomadSound'];
      for(const key of keys)Object.defineProperty(actor,key,{enumerable:true,configurable:true,get:()=>scene[key],set:value=>{scene[key]=value;}});
      for(const key of ['sound','chirpSound','walkSound','phaserSound'])Object.defineProperty(actor,key,{enumerable:true,configurable:true,get:()=>scene.scanSound,set:value=>{scene.scanSound=value;}});
      Object.defineProperty(actor,'meldSound',{enumerable:true,configurable:true,get:()=>scene.dropSound,set:value=>{scene.dropSound=value;}});
      actor.images=scene.figure.images;actor.banks=scene.figure.banks;return actor;
    }
    spockSceneRefreshFigure(scene) {
      const figure=scene.figure;figure.x=scene.x;figure.y=scene.y;figure.direction=scene.direction;
      const actor=scene.actor;if(actor){actor.armRect=figure.rects[4].slice();actor.headFrame=figure.images[2];actor.heldBank=figure.banks[9];actor.heldFrame=figure.images[9];}
    }
    spockSceneEvents(scene,now,services=scene.services) {
      const events=[];
      events.push=(...incoming)=>{
        for(const event of incoming){
          Array.prototype.push.call(events,event);this.spockSceneRefreshFigure(scene);
          const a=Array.isArray(event)?event:[event],kind=a[0];
          if(typeof event==='string'&&event==='cleanup'){services.cleanup?.(scene,events);scene.actor=null;}
          else if(typeof event==='string'&&event==='scan'){
            for(let bank=0;bank<7;bank++)services.emit?.(['mirror-bank',bank],scene);scene.direction=-scene.direction;
          }else if(typeof event==='string'&&event.startsWith('construct:'))this.spockSceneActorCreate(scene,scene.current,now,services,events);
          else {
            const body=['clear','pose','table','look','part-center','offset-arm'].includes(kind)||
              (['bank','image'].includes(kind)&&a.length===3&&Number.isInteger(a[1])&&a[1]>=0&&a[1]<10&&Number.isInteger(a[2]))||
              (kind==='rect'&&Number.isInteger(a[1])&&Array.isArray(a[2]));
            if(body)this.spockSpriteApply(scene.figure,a);
          }
          this.spockSceneRefreshFigure(scene);
          let emitted=event;
          if(kind==='play'&&a.length===1)emitted=['play',scene.actor?.walkSound??0];
          services.emit?.(emitted,scene);
          if(kind==='transport'||kind==='transport-out'){
            scene.bounds=this.spockSpriteBounds(scene.figure);
            if(services.savedRect)scene.savedRect=services.savedRect(scene).slice();
            if(services.transport)services.transport(scene,kind==='transport'?'in':'out',now,events);
            else this.spockTransport(scene,kind==='transport'?'in':'out',now,events);
          }else if(kind==='validate')services.validate?.(scene,events);
          else if(kind==='move-spock')scene.spriteRect=this.spockSpriteBounds(scene.figure);
        }
        return events.length;
      };
      return events;
    }
    spockSceneActorCreate(scene,action,now,services=scene.services,events=this.spockSceneEvents(scene,now,services)) {
      if(![0,1,2,3,4,5,6,7,8,11,12].includes(action))throw new Error('Unsupported original Spock action '+action);
      scene.current=action;const actor=this.spockSceneActorState(scene,action);scene.actor=actor;
      const mirror=(state,out)=>{for(let bank=0;bank<7;bank++)out.push(['mirror-bank',bank]);state.direction=-state.direction;},
        place=state=>this.spockPlace(state),loadSound=cue=>scene.soundAvailable?cue:0,
        flower=state=>{state.flower={x:state.x,y:state.y,facing:state.direction};this.spockFlowerCreate(state.flower,events);},
        callbacks={mirror,place,loadSound};
      if(action===0)this.spockGreetingCreate(actor,now,events,callbacks);
      else if(action===1)this.spockSaluteCreate(actor,now,events,callbacks);
      else if(action===2)this.spockScanCreate(actor,now,events,{createFlower:flower});
      else if(action===3)this.spockMeldCreate(actor,now,events);
      else if(action===4){actor.width=scene.viewport[2];actor.legacyDirection=services.lyreDirection??'toward-target';this.spockLyreGraphCreate(actor,now,events,callbacks);[scene.scanSound,scene.quoteSound,scene.thirdSound]=actor.sounds;actor.propPoint=[actor.prop.x,actor.prop.y];}
      else if(action===5)this.spockCommunicatorCreate(actor,now,events,callbacks);
      else if(action===6||action===11)this.spockWalkCreate(actor,now,events);
      else if(action===7)this.spockPhaserCreate(actor,now,events);
      else if(action===8)this.spockDropCreate(actor,now,events,callbacks);
      else if(action===12)this.spockNomadCreate(actor,now,events,{...callbacks,
        createScan:state=>{const scan={...state};this.spockScanCreate(scan,now,events);for(const key of ['seed','x','y','scanSound','quoteSound'])state[key]=scan[key];state.scan=scan;},
        createNomad:state=>{
          const [,,right,bottom]=scene.viewport,composition=this.data.spockSource.nomad.composition,[w,h]=scene.depth<4?composition.lowColorDimensions:scene.bankAlignment?composition.dimensions:composition.unalignedDimensions;
          state.prop={x:0,y:0,index:0,dx:0,dy:0,offsetX:0,offsetY:0,anchorX:0,anchorY:0,colorDeadline:0,colors:Array.from({length:5},()=>[0,0,0]),rect:[right,bottom,right+w,bottom+h]};events.push(['sprite-init'],['add-nomad',state.prop.rect.slice()]);
        },
        path:(state,start,end)=>{state.prop.start=start.slice();state.prop.end=end.slice();this.spockNomadPathStart(state.prop,start,end);state.propPoint=[state.prop.x,state.prop.y];}
      });
      this.spockSceneRefreshFigure(scene);return actor;
    }
    spockSceneActorStep(scene,now,services=scene.services,events=this.spockSceneEvents(scene,now,services)) {
      const actor=scene.actor;if(!actor||actor.action!==scene.current)throw new Error('Original Spock actor/global state mismatch');
      this.spockSceneRefreshFigure(scene);
      const length=cue=>this.spockSceneSoundLength(scene,cue,services);
      if(actor.action===0)return this.spockGreetingStep(actor,now,events,{place:state=>this.spockPlace(state)});
      if(actor.action===1)return this.spockSaluteStep(actor,now,events);
      if(actor.action===2){actor.soundLength=length(actor.quoteSound);return this.spockScanStep(actor,now,events,{
        flowerStep:()=>this.spockFlowerStep(actor.flower,now,events),flowerRelease:()=>this.spockFlowerRelease(actor.flower)
      });}
      if(actor.action===3){actor.soundLength=length(actor.quoteSound);return this.spockMeldStep(actor,now,events);}
      if(actor.action===4)return this.spockLyreGraphStep(actor,now,events);
      if(actor.action===5)return this.spockCommunicatorStep(actor,now,events);
      if(actor.action===6||actor.action===11){
        actor.soundLength=length(actor.walkSound);
        return this.spockWalkStep(actor,now,events,{
          carryArm:(_,out)=>out.push(['rect',5,this.spockWalkPhaserArm(scene.figure).slice()]),
          carryHeld:(_,out)=>out.push(['rect',9,this.spockWalkPhaserHeld(scene.figure).slice()])
        });
      }
      if(actor.action===7){actor.figureBottom=scene.spriteRect[3];return this.spockPhaserStep(actor,now,events,{quantize:rgb=>{if(!services.quantize)throw new Error('Original Spock phaser needs a declared palette service');return services.quantize(rgb,scene);}});}
      if(actor.action===8){actor.soundLength=length(actor.quoteSound);return this.spockDropGraphStep(actor,now,events);}
      if(actor.action===12){
        actor.soundLength=length(actor.nomadSound);actor.scanSoundLength=length(actor.quoteSound);actor.draw=false;
        return this.spockNomadGraphStep(actor,now,events);
      }
    }
    spockSceneNomadDraw(scene,now,events=this.spockSceneEvents(scene,now)) {
      // Renderer calls only on original-equivalent dirty draws: lamp RNG is
      // part of the next actor selection, not an independent frame animation.
      if(scene.actor?.action!==12)return;
      const prop=scene.actor.prop;prop.seed=scene.seed;prop.depth=scene.depth;this.spockNomadDrawStep(prop,now,events);scene.seed=prop.seed;delete prop.seed;delete prop.depth;
    }
    spockSceneTick(scene,now,services=scene.services) {
      now>>>=0;scene.services=services;const events=this.spockSceneEvents(scene,now,services);
      scene.interactive=typeof services.interactive==='function'?!!services.interactive(scene):!!services.interactive;
      scene.environmentRect=services.environmentRect?services.environmentRect(scene):scene.viewport;
      if(scene.interactive)scene.cursor=services.cursor?services.cursor(scene):scene.cursor??[scene.x,scene.y];
      this.spockMasterTick(scene,now,events,{
        choose:()=>{scene.phaserPositionReady=this.spockPhaserPositionReady(scene);return this.spockDirectorChoose(scene,now,events);},
        update:()=>this.spockSceneActorStep(scene,now,services,events),
        dissolve:()=>{if(!services.dissolve)throw new Error('Original Spock transport needs a declared dissolve service');return services.dissolve(scene,now,events);},
        bounds:()=>this.spockSpriteBounds(scene.figure)
      });
      return events;
    }
    spockGraphicsCreate(scene) {
      // Original47/49/51 retained sprite geometry; the caller supplies pixels.
      scene.spriteBackground={maximum:scene.backgroundMaximum.slice(),restore:1,pending:0,sprites:[]};
      this.spockGraphicsAdd(scene,'figure','figure',[0,0,10,10]);return scene.spriteBackground;
    }
    spockGraphicsAdd(scene,id,profile,rect=null) {
      const bg=scene.spriteBackground,graphics=this.data.spockSource.graphics,definition=typeof profile==='string'?(scene.bankAlignment?graphics.native?.sprites[profile]:null)??graphics.sprites[profile]:profile;
      if(!definition)throw new Error('Unknown original Spock sprite profile '+profile);
      if(bg.sprites.some(sprite=>sprite.id===id))throw new Error('Duplicate original Spock sprite '+id);
      const imageRect=definition.imageRect.slice(),capacity=definition.capacity?.slice()??[0,0,0,0];
      const signed=n=>(n<<16)>>16,size=[signed(imageRect[2]-imageRect[0]),signed(imageRect[3]-imageRect[1])];
      const saved=!!(bg.restore&&definition.background&&capacity[2]>capacity[0]&&capacity[3]>capacity[1]);
      const sprite={id,profile:typeof profile==='string'?profile:definition.sprite,capacity,
        imageRect,maskRect:definition.maskRect.slice(),hasImage:definition.image,hasMask:definition.mask,
        rect:(rect??imageRect).slice(),next:[0,0,0,0],size:saved?size:[0,0],savedRect:saved?[0,0,...size]:[0,0,0,0],
        saved,resize:0,image:1,move:0,selected:0,hidden:1,restore:+saved};
      // NULL predecessor is the list HEAD; drawing later traverses in reverse.
      bg.sprites.unshift(sprite);bg.pending=1;this.spockGraphicsSync(scene);return sprite;
    }
    spockGraphicsSync(scene) {
      for(const sprite of scene.spriteBackground.sprites){
        const origin=sprite.savedRect?.slice(0,2)??[0,0];
        sprite.savedRect=[...origin,origin[0]+sprite.size[0],origin[1]+sprite.size[1]];
        if(sprite.id==='figure'){scene.spriteRect=sprite.rect.slice();scene.savedRect=sprite.savedRect.slice();}
      }
    }
    spockGraphicsMove(scene,id,rect) {
      const bg=scene.spriteBackground,index=bg.sprites.findIndex(sprite=>sprite.id===id);
      if(index<0)throw new Error('Missing original Spock sprite '+id);
      this.tholianBackgroundSprite(bg,index,'moveTo',rect);return bg.sprites[index];
    }
    spockGraphicsCopy(sprite,slot,clip=null) {
      // Actual51 Save/Restore(Part): partial copies translate, full copies may
      // stretch when AddSprite changed current bounds without resizing storage.
      if(!sprite.saved)return null;
      const save=slot===28||slot===32,partial=slot===24||slot===32;
      if(![20,24,28,32].includes(slot))throw new Error('Unknown original Spock saved-copy slot '+slot);
      const world=(partial?clip:sprite.rect).slice(),stored=partial?world.map((n,i)=>((n+sprite.savedRect[i%2]-sprite.rect[i%2])<<16)>>16):sprite.savedRect.slice();
      return {id:sprite.id,slot,from:save?'mix':'saved',to:save?'saved':'mix',source:save?world:stored,target:save?stored:world};
    }
    spockGraphicsSavedCopy(sprite,slot,clip,callback=()=>{}) {
      const command=this.spockGraphicsCopy(sprite,slot,clip);if(!command)return null;
      if(slot===32&&sprite.rect.every((n,i)=>n===clip[i]))sprite.restore=0;
      callback(command);if(slot===28)sprite.restore=0;return command;
    }
    spockGraphicsValidate(scene,callbacks={},request=null) {
      const bg=scene.spriteBackground;
      const events=this.tholianBackgroundValidate(bg,event=>{
        callbacks.event?.(event,scene);this.spockGraphicsSync(scene);
        if(event.kind==='background')callbacks.copy?.({from:'screen',to:'mix',source:event.rect.slice(),target:event.rect.slice()},scene);
        else if(event.kind==='finish')callbacks.finish?.({from:'mix',to:'screen',source:event.rect.slice(),target:event.rect.slice()},scene);
        else if(event.kind==='sprite'){
          const sprite=bg.sprites.find(sprite=>sprite.id===event.id);
          if(!sprite)throw new Error('Missing retained Spock callback sprite '+event.id);
          if(event.slot===24||event.slot===32){
            // SavePart clears BEFORE its CopyPixels sink; full Save clears
            // after. The source boundary fixture checks both observations.
            this.spockGraphicsSavedCopy(sprite,event.slot,event.rect,command=>callbacks[event.slot===32?'save':'restore']?.(command,scene));
          }else if(event.slot===8||event.slot===12){const rect=sprite.move?sprite.next:sprite.rect;callbacks.draw?.({id:sprite.id,slot:event.slot,rect:rect.slice(),
            imageRect:sprite.imageRect?.slice(),maskRect:sprite.maskRect?.slice(),clip:(event.rect??rect).slice()},scene);}
          // All six original Spock vtables use the base NOOP at slot16.
        }
      },request);
      this.spockGraphicsSync(scene);return events;
    }
    spockGraphicsRemove(scene,id,callbacks={},drawExcluded=false) {
      const bg=scene.spriteBackground,index=bg.sprites.findIndex(sprite=>sprite.id===id);
      if(index<0)return null;
      const sprite=bg.sprites[index];
      // Actual47:0406 validates COMMITTED bounds before unlinking, even if a
      // different pending MoveSprite rectangle exists. Pending is unchanged.
      const events=this.spockGraphicsValidate(scene,callbacks,{rect:sprite.rect.slice(),exclude:index,drawExcluded});
      if(sprite.saved)sprite.restore=1;bg.sprites.splice(index,1);this.spockGraphicsSync(scene);return {sprite,events};
    }
    spockRendererServices(renderer,options={}) {
      // A renderer supplies qualified indexed surfaces and retained sprite
      // callbacks. These services translate source events; they never choose
      // actors, advance the module RNG or manufacture a transport duration.
      const runtime={effect:null,to:'screen',scope:0,poofConstruction:null,transport:null,poof:null};
      const services={...options,runtime,
        emit:(event,scene)=>this.spockRendererEvent(renderer,runtime,event,scene,services),
        withContext:(effect,to,fn)=>{
          const previous={effect:runtime.effect,to:runtime.to,scope:runtime.scope};
          Object.assign(runtime,{effect,to,scope:runtime.scope+1});
          try{return fn();}finally{Object.assign(runtime,previous);}
        },
        transport:(scene,operation,now,events)=>this.spockTransport(scene,operation,now,events),
        dissolve:()=>this.spockRendererDissolve(renderer,runtime.transport),
        savedRect:scene=>(renderer.savedRect?.(scene)??scene.savedRect).slice(),
        validate:(scene,events)=>renderer.validate?.(scene,events,services),
        cleanup:(scene,events)=>{renderer.cleanup?.(scene,events,services);runtime.effect=null;runtime.to='screen';},
        quantize:(colour,scene)=>{
          if(!renderer.quantize)throw new Error('Spock renderer needs a declared palette quantizer');
          return renderer.quantize(colour,scene);
        }
      };
      return services;
    }
    spockRendererDissolveCreate(event) {
      const [,to,from,mask,target,source,maskOffset,maskSelector,chunk,fill]=event;
      if(mask!==null||maskOffset||maskSelector||fill)throw new Error('Spock transport requires the original unmasked source-copy dissolve');
      const width=target[2]-target[0],height=target[3]-target[1];
      // The saved backing canvas may be larger than the figure rectangle.
      // XDissolve traverses destination dimensions, using source origin only.
      return {to,from,target:target.slice(),source:source.slice(),state:this.dissolveCreate(width,height,chunk)};
    }
    spockRendererDissolve(renderer,job) {
      if(!job)throw new Error('Spock dissolve step has no source Cue');
      const result=this.dissolveStep(job.state),copy=(x,y,tail=false)=>{
        //32:02f9's final raster tail drops destination offsets for tiny
        // out-of-bounds coordinates. Preserve it and let the canvas clip.
        const outside=tail&&(x>=job.state.width||y>=job.state.height),dx=(outside?0:job.target[0])+x,dy=(outside?0:job.target[1])+y,
          sx=job.source[0]+x,sy=job.source[1]+y;
        renderer.copy({to:job.to,from:job.from,source:[sx,sy,sx+1,sy+1],target:[dx,dy,dx+1,dy+1],mode:0});
      };
      for(const [x,y]of result.points)copy(x,y);if(result.tail)copy(...result.tail,true);return result.result;
    }
    spockRendererEvent(renderer,runtime,event,scene,services) {
      const a=Array.isArray(event)?event:[event],kind=a[0];
      const primitive=(name,to,args)=>{
        if(!renderer.primitive)throw new Error('Spock renderer has no primitive sink for '+name);
        renderer.primitive({kind:name,to,effect:runtime.effect,args,event:a},scene,services);
      },canvas=value=>typeof value==='number'?(value===0?'screen':'phaser:'+value):value,
        setEffect=effect=>{runtime.effect=effect;runtime.to='screen';};
      renderer.event?.(event,scene,{effect:runtime.effect,to:runtime.to});
      if(kind==='play'){
        if(a[1]&&scene.soundAvailable&&this.flag('sound',true))this.cue(a[1]);return;
      }
      if(kind==='stop'){window.AfterDarkAudio?.stopChannel?.('star-trek:'+this.mode);return;}
      if(kind==='load-sound')return;
      if(kind==='suppress'){
        if(!runtime.scope){runtime.effect=null;runtime.to='screen';}
        primitive(kind,'screen',a.slice(1));return;
      }
      if(kind==='actor'){
        if(scene.current===3)setEffect('horta');else if(scene.current===7)setEffect('phaser');
        return;
      }
      const markers={'construct-flower':'flower','construct-poof':'poof','construct-prop':'lyre','construct-nomad':'nomad',
        'poof-step':'poof','poof-next-symbols':'poof','poof-hide':'poof','nomad-step':'nomad','nomad-spin':'nomad'};
      if(markers[kind]){
        setEffect(markers[kind]);
        if(kind==='construct-poof'){runtime.poofConstruction={canvases:0,cloud:true};runtime.to='poof:template';}
        else if(markers[kind]==='poof')runtime.to='white';
        primitive(kind,runtime.to,a.slice(1));return;
      }
      if(kind==='prop-step'||kind==='prop-release'||kind==='prop-start'||kind==='prop-update'){
        setEffect(scene.current===4?'lyre':'flower');primitive(kind,runtime.to,a.slice(1));return;
      }
      if(kind==='add-horta'||kind==='add-lyre'||kind==='add-nomad'){
        const id=kind.slice(4);setEffect(id);primitive('add',runtime.to,[id,a[1]]);return;
      }
      if(kind==='add'){if(!runtime.effect)throw new Error('Spock prop AddSprite has no constructor context');primitive('add',runtime.to,[runtime.effect,a[1]]);return;}
      if(kind==='move'){
        const named=typeof a[1]==='string',id=named?a[1]:runtime.effect,rect=named?a[2]:a[1];
        if(!id)throw new Error('Spock prop MoveSprite has no source context');renderer.move({id,rect:rect.slice()},scene);return;
      }
      if(kind==='destination'){
        if(runtime.effect!=='horta')throw new Error('Spock Horta destination has no source context');
        renderer.move({id:'horta',rect:a[1].slice()},scene);return;
      }
      if(kind==='copy'){
        const to=canvas(a[1]);renderer.copy({to,from:canvas(a[2]),source:a[3].slice(),target:a[4].slice(),mode:renderer.surface(to).mode},scene);return;
      }
      if(kind==='origin'){renderer.origin(canvas(a[1]),a[2].slice(),scene);return;}
      if(kind==='mode'){renderer.mode(canvas(a[1]),a[2],scene);return;}
      if(kind==='draw'){renderer.draw({id:a[1],to:canvas(a[2])},scene,services);return;}
      if(kind==='dissolve'){runtime.transport=this.spockRendererDissolveCreate(a);return;}
      if(kind==='dissolve-init'){
        if(runtime.effect!=='poof')throw new Error('Spock Poof dissolve has no constructor context');
        runtime.poof=this.spockRendererDissolveCreate(['dissolve','poof:template','white',null,[0,0,a[1],a[2]],[0,0,a[1],a[2]],0,0,a[3],a[4]]);
        runtime.poofConstruction=null;runtime.to='white';return;
      }
      if(kind==='dissolve-step'){
        // The master emits this marker before invoking services.dissolve.
        // Only a declared Poof context advances its separate template here.
        if(runtime.effect==='poof')this.spockRendererDissolve(renderer,runtime.poof);return;
      }
      if(kind==='canvas-init'&&runtime.poofConstruction){
        const index=runtime.poofConstruction.canvases++;
        if(index>1)throw new Error('Unexpected third original Poof canvas');
        primitive(kind,index===0?'poof:template':'poof:scratch',a.slice(1));return;
      }
      if(kind==='begin'||kind==='end'){
        const to=a.length>1?canvas(a[1]):runtime.to;primitive(kind,to,[]);
        if(kind==='end'&&a.length===1&&runtime.poofConstruction?.cloud){runtime.poofConstruction.cloud=false;runtime.to='white';}
        return;
      }
      if(kind==='color'||kind==='fill'||kind==='line'||kind==='point'||kind==='oval'||kind==='polygon'||kind==='gray'){
        if(a.length===1)return;
        const explicit=Number.isInteger(a[1]),to=explicit?canvas(a[1]):runtime.to;
        primitive(kind,to,a.slice(explicit?2:1));return;
      }
      if(kind==='pen-mode'){renderer.mode(runtime.to,a[1],scene);return;}
      if(kind==='bitblt'){
        // Poof's original local DCs:1=current draw destination,2=template,
        //3=scratch. Keep the B8 ternary operation explicit for the arena.
        const local=id=>id===1?runtime.to:id===2?'poof:template':id===3?'poof:scratch':null;
        const [,rop,dest,x,y,w,h,from,sx,sy]=a,to=local(dest),source=local(from);
        if(runtime.effect!=='poof'||!to||!source)throw new Error('Spock Poof BitBlt has no local canvas contract');
        if(rop===0x00cc0020)renderer.copy({to,from:source,source:[sx,sy,sx+w,sy+h],target:[x,y,x+w,y+h],mode:0},scene);
        else primitive('bitblt',to,[rop,source,[sx,sy,sx+w,sy+h],[x,y,x+w,y+h]]);return;
      }
      if(kind==='composite'){primitive(kind,canvas(a[2]),[canvas(a[1]),a[3],a[4]]);return;}
      if(kind==='copy-mask'){primitive(kind,canvas(a[1]),[canvas(a[2]),canvas(a[3]),...a.slice(4)]);return;}
      // Figure pose/table/bank operations were already applied synchronously
      // by spockSceneEvents. Retained prop/frame and bank-mirror requests
      // still go to the arena; diagnostic/controller markers have no pixels.
      if((kind==='bank'||kind==='image')&&a.length===3&&Number.isInteger(a[1])&&a[1]>=0&&a[1]<10&&Number.isInteger(a[2]))return;
      if(['bank','image','mask','frame','sprite-init','mirror-bank','copy-body'].includes(kind))primitive(kind,runtime.to,a.slice(1));
    }
    spockSourceEpoch() {
      return (typeof performance==='undefined'?Date.now():Math.floor(performance.now()))>>>0;
    }
    spockSourceFrame(g,dt) {
      const width=Math.floor(this.w),height=Math.floor(this.h),clear=this.flag('clear-screen-first',false);
      let scene=this.sourceSpockScene;
      if(!scene||scene.layer!==this.layer||scene.width!==width||scene.height!==height||scene.clear!==clear){
        const profile=this.spockPaletteCreate(this.data.spockSource.raster.profile),now=this.spockSourceEpoch(),canvas=document.createElement('canvas');
        canvas.width=width;canvas.height=height;const context=canvas.getContext('2d');context.imageSmoothingEnabled=false;
        if(clear){context.fillStyle='#000';context.fillRect(0,0,width,height);}else context.drawImage(this.desktop,0,0,width,height);
        scene=this.spockSceneCreate(width,height,now&65535);scene.clock=now;
        Object.assign(scene,{layer:this.layer,clear,accumulator:0,output:canvas,outputContext:context,outputPixels:context.createImageData(width,height)});
        const screen=this.spockRasterFromRgba(width,height,context.getImageData(0,0,width,height).data,profile),renderer=this.spockRasterArena(scene,screen,profile),
          services=this.spockRendererServices(renderer,{
            interactive:()=>window.AfterDarkInteraction?.active??this.interactive,
            cursor:()=>{
              const [x,y]=this.spockPointer??[this.nativeW/2,this.nativeH/2],rect=this.el.getBoundingClientRect?.()??{left:0,top:0};
              return [Math.trunc((x-rect.left)/this.scale),Math.trunc((y-rect.top)/this.scale)];
            }
          });
        renderer.services=services;scene.services=services;scene.raster=renderer;this.sourceSpockScene=scene;
        window.AfterDarkAudio?.stopChannel?.('star-trek:'+this.mode);
        this.spockSceneTick(scene,now,services);
      }
      scene.accumulator+=Math.max(0,Math.min(.25,dt||0))*1000;
      // This20ms modern caller policy is independent of display refresh.
      // Source actor/dissolve comparisons keep their original strict clocks.
      while(scene.accumulator+1e-7>=20){scene.accumulator-=20;scene.clock=(scene.clock+20)>>>0;this.spockSceneTick(scene,scene.clock,scene.services);}
      const renderer=scene.raster;
      if(renderer.dirty){
        this.spockRasterRgba(renderer.surface('screen'),renderer.profile,scene.outputPixels.data);
        scene.outputContext.putImageData(scene.outputPixels,0,0);renderer.dirty=false;
      }
      g.drawImage(scene.output,0,0,width,height);
    }
    spock(g,dt) {
      if(this.data.spockSource?.raster?.ready)return this.spockSourceFrame(g,dt);
      if(!this.firstSpockPresentation || this.firstSpockPresentation.layer!==this.layer){this.firstSpockPresentation={layer:this.layer,start:0,round:0};this.lastSpockSound=null;this.lastSpockShot=null;}
      const presentation=this.firstSpockPresentation;let age=this.stateTime-presentation.start;
      let music=this.firstSpockLyre(age),extension=Math.max(0,7+music.duration+3-24);
      if(age>=170+extension){presentation.start+=170+extension;presentation.round++;age=this.stateTime-presentation.start;this.firstSpockMusic=null;this.lastSpockShot=null;music=this.firstSpockLyre(age);extension=Math.max(0,7+music.duration+3-24);}
      const opening=age<24+extension,cycle=opening?age:age-extension,feet=this.h*.853;
      let x=this.w*.272,pose='standing',walk=0,flip=false,lyre=false;
      // Separate encounters and walking match the recording. Resource 3215 is
      // a bending pose, not the idle standing sprite.
      if(opening){
        if(cycle>=4 && cycle<7)this.draw(g,3301,x+(7-cycle)*55,feet-25-(7-cycle)*30);
        lyre=cycle>=7 && cycle<7+music.duration;
        if(cycle>=7+music.duration && cycle<10+music.duration)this.draw(g,3301,x+(cycle-7-music.duration)*75,feet-35+(cycle-7-music.duration)*15);
      } else if(cycle<36){x=this.w*.272-(cycle-24)*45;pose='walking';walk=cycle*8;flip=true;}
      else if(cycle<70){
        const phase=cycle-36;x=Math.min(this.w*.34,-40+phase*42);pose=phase<7?'walking':'scanning';walk=cycle*8;
        const hx=Math.max(x+5,this.w+70-phase*24);this.draw(g,1640+Math.floor(this.t*5)%3,hx,feet+12,{scale:1.8});
        if(phase>20)pose='mindmeld';
      } else if(cycle<100){
        x=this.w*.34;this.draw(g,3310,Math.max(x+125,this.w+50-(cycle-70)*30),feet-45);pose=cycle>76?'scanning':'standing';
      } else if(cycle<120){x=this.w*.65;this.draw(g,3302,x-55,feet-30);pose=cycle>105?'scanning':'standing';}
      else if(cycle<150){
        x=this.w*.72;pose='phaser';const shot=Math.floor((cycle-120)/6);
        if((cycle-120)%6>=.45 && this.lastSpockShot!==shot){this.lastSpockShot=shot;if(this.flag('sound',true))this.cue(this.data.actorData.sequenceSounds.phaser.cue);this.marks.push({x:rand(this.w*.1,this.w*.5),y:rand(this.h*.25,this.h*.7),rx:rand(40,70),ry:rand(55,90),colour:pick(['#292820','#30201b','#310d23','#15182d']),seed:rand(0,20)});if(this.marks.length>24)this.marks.shift();}
      } else {x=this.w*.72+(cycle-150)*40;pose='walking';walk=cycle*8;}
      for(const mark of this.marks){
        g.fillStyle=mark.colour;g.beginPath();
        for(let i=0;i<32;i++){const angle=i*Math.PI/16,r=1+.045*Math.sin(i*2.7+mark.seed),px=mark.x+Math.cos(angle)*mark.rx*r,py=mark.y+Math.sin(angle)*mark.ry*r;if(i)g.lineTo(px,py);else g.moveTo(px,py);}
        g.closePath();g.fill();
      }
      const alpha=cycle<3?clamp((cycle-.5)/2.5,0,1):1;
      this.lastSpockFigure(g,x,feet,{pose,walk:pose==='walking'?walk:cycle*5,flip,lyre,alpha,actionTime:cycle-120,lyreTime:cycle-7});
      if(cycle<3){g.fillStyle='#000';for(let i=0;i<180;i++){const px=x-25+((i*37)%51),py=feet-120+((i*59)%121);if((i+this.frame)%10>alpha*10)g.fillRect(px,py,2,2);}}
      if(pose==='phaser' && (cycle-120)%6>=.45 && (cycle-120)%6<.63 && this.marks.length){const target=this.marks.at(-1);g.strokeStyle='#efb3b5';g.lineWidth=1;g.beginPath();g.moveTo(x-31,feet-80);g.lineTo(target.x,target.y);g.stroke();}
      // Bind identified effects to their visible actions. Unmapped dialogue
      // remains quiet instead of cycling through every available Spock quote.
      const soundEvent=cycle<3?'beam':null;
      const soundKey=presentation.round+':'+soundEvent;
      if(this.flag('sound',true) && soundEvent && this.lastSpockSound!==soundKey){this.lastSpockSound=soundKey;this.cue(1900);}
    }
    firstSpockLyre(cycle,draw=Math.random) {
      const generation=this.firstSpockPresentation?.round??Math.floor(this.stateTime/170),data=this.data.actorData;
      if(this.firstSpockMusic?.generation!==generation || this.firstSpockMusic.layer!==this.layer){
        const row=data.lyrePhrases[Math.floor(draw()*data.lyrePhrases.length)],events=[],cadence=data.lyreCadenceMilliseconds/1000;let time=9*cadence;
        for(const slot of row){if(slot<0)break;events.push({time,id:data.lyreSounds.cues[slot],headTurn:draw()<.5});time+=(data.lyreSounds.milliseconds[slot]+100+Math.floor(draw()*150))/1000;}
        this.firstSpockMusic={layer:this.layer,generation,events,phraseEnd:time,duration:time+9*cadence,next:0};
      }
      const music=this.firstSpockMusic;
      if(cycle>=7+music.phraseEnd){music.next=music.events.length;return music;}
      while(music.next<music.events.length && cycle>=7+music.events[music.next].time){
        const event=music.events[music.next++];if(this.flag('sound',true))this.cue(event.id);
      }
      return music;
    }
    firstSpockPose(selector) {
      const data=this.data.actorData;
      if(selector>=9)return this.firstSpockParts(data.bending,selector-9);
      const parts=this.firstSpockParts(data.pose,0);parts[2]=this.firstSpockParts(data.heads,selector)[0];return parts;
    }
    firstSpockLyreParts(age) {
      const data=this.data.actorData,music=this.firstSpockMusic,cadence=data.lyreCadenceMilliseconds/1000;
      let selector,prop,parts;
      if(age<9*cadence){
        const step=Math.floor(age/cadence);
        if(step<7){selector=data.lyreHandFrames[step];prop=data.lyreHandCenters[step];}
        else parts=this.firstSpockParts(data.sequences.lyre,0);
      } else if(age>=music.phraseEnd){
        const step=Math.min(8,Math.floor((age-music.phraseEnd)/cadence));
        if(step<2)parts=this.firstSpockParts(data.sequences.lyre,step?0:1);
        else {const n=8-step;selector=data.lyreHandFrames[n];prop=data.lyreHandCenters[n];}
      } else {
        parts=this.firstSpockParts(data.sequences.lyre,1);
        const n=Math.max(0,music.next-1),event=music.events[n];
        if(n%2)parts[4].y+=3;
        if(event?.headTurn)parts[2]={bank:0,frame:3,x:-1,y:3};
      }
      if(selector!==undefined)parts=this.firstSpockPose(selector);
      if(prop)parts.push({bank:7,frame:1,x:prop[0],y:prop[1]});
      return parts;
    }
    firstSpockParts(table,column) {
      // 5:24a4: -1 preserves the previous value, -2 hides a slot;
      // (-100,-100) preserves its center. Tables are slot-major, not movies
      // containing one complete character bitmap per column.
      const parts=Array.from({length:table.parts},()=>({bank:-1,frame:0,x:0,y:0}));
      const last=Math.min(table.frames-1,Math.max(0,column));
      for(let frame=table.independentColumns?last:0;frame<=last;frame++){
        for(let slot=0;slot<table.parts;slot++){
          const n=slot*table.frames+frame,part=parts[slot],bank=table.groups[n],image=table.images[n],xy=table.centers[n];
          if(bank===-2 || table.independentColumns&&bank<0)part.bank=-1;else if(bank>=0)part.bank=bank;
          if(image>=0)part.frame=image;
          if(xy[0]!==-100 || xy[1]!==-100){part.x=xy[0];part.y=xy[1];}
        }
      }
      return parts;
    }
    lastSpockFigure(g,x,feet,{pose='standing',walk=0,flip=false,lyre=false,alpha=1,actionTime=Math.max(0,(this.stateTime%170)-120),lyreTime=0}={}) {
      const data=this.data.actorData;if(!data)return;
      let parts;
      if(pose==='mindmeld')parts=this.firstSpockParts(data.sequences['mind-meld'],3);
      else if(pose==='walking')parts=this.firstSpockParts(data.sequences.walk,6+Math.floor(walk)%6);
      else if(pose==='phaser'){
        const phase=actionTime%6,aim=data.phaserAimRows[Math.floor(actionTime/6)%4];
        const image=phase<.45?Math.min(2,Math.floor(phase/.15)):aim[Math.min(6,Math.floor((phase-.45)/.25))];
        parts=this.firstSpockParts(data.sequences.phaser,image<0?2:image);
      }
      else if(lyre)parts=this.firstSpockLyreParts(lyreTime);
      else {
        parts=this.firstSpockParts(data.pose,0);
        const head=this.firstSpockParts(data.heads,pose==='scanning'?Math.floor(walk)%7:0)[0];parts[2]=head;
      }
      // The original anchor is the head CENTER. 5:232b computes each raster
      // destination as center + table offset - integer(width/2,height/2).
      const headY=Math.round(feet)-107;
      g.save();g.translate(Math.round(x),headY);if(flip)g.scale(-1,1);g.globalAlpha=alpha;
      for(const part of parts){
        if(part.bank<0)continue;
        const id=data.banks[part.bank]+part.frame,image=this.images[String(id)];if(!image)continue;
        g.save();g.translate(part.x,part.y);if(data.mirroredBanks.includes(part.bank))g.scale(-1,1);
        g.drawImage(image,-Math.trunc(image.width/2),-Math.trunc(image.height/2));g.restore();
      }
      g.restore();
    }
    tholianRandom(state) {
      state.seed=(Math.imul(state.seed,0x015a4e35)+1)>>>0;
      return state.seed>>>16&32767;
    }
    tholianEnterpriseCreate(random) {
      return {random,rect:[0,0,180,82],directions:[this.tholianRandom(random)%2,this.tholianRandom(random)%2]};
    }
    tholianEnterprisePlace(state,viewport) {
      const positions=[0,0];
      for(let axis=0;axis<2;axis++){
        const size=axis?82:180,gap=viewport[axis+2]-viewport[axis]-size-150;
        // The original divides by zero at an exact150-pixel margin. Keep
        // that exceptional modern viewport safe instead of trapping the UI.
        if(gap>0){const candidate=this.tholianRandom(state.random)%gap+75;
          if(candidate>=0)positions[axis]=this.tholianRandom(state.random)%gap+75;}
      }
      const x=viewport[0]+positions[0],y=viewport[1]+positions[1];
      return [x,y,x+180,y+82];
    }
    tholianEnterpriseMove(state,large,due,cache) {
      const events=[];
      if(!large&&!due)return events;
      if(!due)return events;
      const rect=state.rect;
      for(let i=0;i<4;i++)rect[i]+=state.directions[i%2];
      events.push({kind:'move',rect:rect.slice()});
      for(let axis=0;axis<2;axis++){
        const direction=state.directions[axis];let distance;
        if(direction===1)distance=cache[axis+2]-rect[axis+2];
        else if(direction===-1)distance=rect[axis]-cache[axis];
        else distance=this.tholianRandom(state.random)%30;
        distance=Math.max(1,distance);
        if(this.tholianRandom(state.random)%distance<5){
          if(direction===-1||direction===1)state.directions[axis]=0;
          else if(rect[axis+2]+5>cache[axis+2])state.directions[axis]=-1;
          else if(rect[axis]-5<cache[axis])state.directions[axis]=1;
          else {const odd=this.tholianRandom(state.random)%2;state.directions[axis]=axis?(odd?-1:1):(odd?1:-1);}
        }
      }
      return events;
    }
    tholianEnterpriseDeadline(state,now) {
      return state.directions.every(value=>value!==0)?Math.trunc(now+212.1):now+150;
    }
    tholianEnterpriseDraw(state,cache) {
      const source=state.rect.map((value,i)=>value-cache[i%2]);
      return [{kind:'draw-sprite',rect:state.rect.slice()},
        {kind:'masked-copy',canvas:'screen',fromCanvas:'cache-large',maskCanvas:'cache-large-mask',
          source,mask:source.slice(),rect:state.rect.slice()}];
    }
    tholianStarsCreate(random,viewport) {
      const state={random,small:[],active:[],large:[],events:[]},
        point=()=>[viewport[0]+this.tholianRandom(random)%(viewport[2]-viewport[0]),viewport[1]+this.tholianRandom(random)%(viewport[3]-viewport[1])];
      for(let i=0;i<250;i++){
        const position=point(),on=this.tholianRandom(random)%2;state.small.push(position);state.active.push(on);
        if(on)state.events.push({kind:'point',canvas:'screen',point:position.slice(),rgb:[65535,65535,65535]});
      }
      for(let i=0;i<25;i++){
        const position=point();state.large.push(position);
        state.events.push(this.tholianStarImage('screen',position));
      }
      return state;
    }
    tholianStarImage(canvas,point) {
      return {kind:'masked-copy',canvas,sourceCanvas:'star-image',maskCanvas:'star-mask',source:[0,0,5,5],mask:[0,0,5,5],rect:[point[0],point[1],point[0]+5,point[1]+5]};
    }
    tholianStarBlink(state,protectedRect) {
      const index=this.tholianRandom(state.random)%250,point=state.small[index],inside=(p,r)=>p[0]>=r[0]&&p[1]>=r[1]&&p[0]<r[2]&&p[1]<r[3];
      if(inside(point,protectedRect))return [];
      const value=state.active[index]?0:65535;state.active[index]=state.active[index]?0:1;
      return [{kind:'point',canvas:'screen',point:point.slice(),rgb:[value,value,value]}];
    }
    tholianCacheDeparture(stars,cache,spriteRect) {
      const inside=p=>p[0]>=cache[0]&&p[1]>=cache[1]&&p[0]<cache[2]&&p[1]<cache[3],
        relative=p=>[p[0]-cache[0],p[1]-cache[1]],events=[];
      for(let i=0;i<250;i++)if(stars.active[i]&&inside(stars.small[i]))events.push({kind:'point',canvas:'cache-small',point:relative(stars.small[i]),rgb:[65535,65535,65535]});
      for(const point of stars.large)if(inside(point))events.push(this.tholianStarImage('cache-small',relative(point)));
      const all=[0,0,cache[2]-cache[0],cache[3]-cache[1]],zero=[0,0,spriteRect[2]-spriteRect[0],spriteRect[3]-spriteRect[1]],source=spriteRect.map((value,i)=>value-cache[i%2]);
      events.push({kind:'masked-copy',canvas:'cache-small',sourceCanvas:'cache-large',maskCanvas:'cache-large-mask',source:all.slice(),mask:all.slice(),rect:all.slice()},
        {kind:'copy',canvas:'cache-large',sourceCanvas:'cache-small',source,rect:zero.slice()},
        {kind:'dissolve',canvas:'screen',sourceCanvas:'cache-large',maskCanvas:null,rect:spriteRect.slice(),source:zero.slice(),mask:zero.slice(),fill:0});
      return {result:0,events,seed:stars.random.seed};
    }
    tholianShipGeometry(large) {
      //5:02fb/1e57 use different original art bounds, not a2x scale.
      return large?{width:55,height:55,squareRect:[0,0,55,55],flatRect:[0,0,74,26],flatWidth:74,flatHeight:26,
        flatOffset:[6,6],diagonalOffset:[1,1],flatCache:[0,0,80,32],diagonalCache:[0,0,56,56]}:
        {width:46,height:46,squareRect:[0,0,46,46],flatRect:[0,0,62,22],flatWidth:62,flatHeight:22,
        flatOffset:[2,2],diagonalOffset:[2,2],flatCache:[0,0,64,24],diagonalCache:[0,0,48,48]};
    }
    tholianShipCreate(large=false,mode=0,rowFill=mode===0?1:0) {
      return {phase:0,direction:0,counter:0,rowFill,diag:0,large:+large,inactive:0,mode,rect:[0,0,0,0],
        ...this.tholianShipGeometry(large)};
    }
    tholianShipInitialRect(ship,viewport) {
      const [left,top,right,bottom]=viewport,x=left+Math.trunc((right-left)/2)+(ship.mode===0?150:-150-ship.flatWidth+1),
        y=top+Math.trunc((bottom-top)/2)-Math.trunc(ship.flatHeight/2);
      return [x,y,x+ship.flatWidth,y+ship.flatHeight];
    }
    tholianShipOperation(ship,viewport,speed,offset,args=[]) {
      //Offsets name the exact original5 entry points qualified by the oracle.
      const m=tholianShipMath;
      switch(offset){
      case 0xbd1:return m.horizontal(ship,viewport,speed);
      case 0xc64:return m.vertical(ship,viewport,args[0]);
      case 0xd72:return m.toMiddle(ship,viewport,speed);
      case 0x1446:return m.startDiagonal(ship,viewport,2);
      case 0x15e9:return m.startDiagonal(ship,viewport,4);
      case 0x16a6:return m.startDiagonal(ship,viewport,5);
      case 0x176d:return m.startDiagonal(ship,viewport,3);
      case 0x1818:return m.startHorizontal(ship,viewport);
      case 0x18ca:return m.diagonal(ship,viewport,speed);
      case 0x1979:return m.diagonal(ship,viewport,speed,true);
      case 0x1a28:return m.turn(ship,viewport);
      case 0x1c49:return m.turn(ship,viewport,true);
      case 0x1e57:Object.assign(ship,this.tholianShipGeometry(args[0]),{large:+!!args[0]});return;
      case 0x1f73:return m.select(ship,args[0]);
      default:throw Error('Unqualified original Tholian ship operation '+offset);
      }
    }
    tholianShipPhase(director,index,callbacks) {
      return tholianShipPhaseModel(director,index,callbacks.operation,callbacks.validate,callbacks.play,callbacks.warp);
    }
    tholianBackgroundSprite(state,index,kind,value) {
      // AD_MOD51 setters: image/mask pointers mark the sprite invalid but only
      // rectangle setters, MoveSprite(To) and InvalidateSprite notify Background.
      const sprite=state.sprites[index],signed=n=>(n<<16)>>16;
      if(kind==='move'||kind==='moveTo'){
        const previous=sprite.move?sprite.next:sprite.rect;
        sprite.next=kind==='move'?previous.map((n,i)=>signed(n+value[i%2])):value.slice();
        sprite.resize=+(signed(sprite.next[2]-sprite.next[0])!==signed(sprite.rect[2]-sprite.rect[0])||signed(sprite.next[3]-sprite.next[1])!==signed(sprite.rect[3]-sprite.rect[1]));
        sprite.move=1;state.pending=1;
      }else if(kind==='image'||kind==='mask')sprite.image=1;
      else if(kind==='imageRect'||kind==='maskRect'||kind==='invalidate'){
        if(kind!=='invalidate')sprite[kind]=value.slice();
        sprite.image=1;state.pending=1;
      }else throw new Error('Unknown original sprite operation '+kind);
    }
    tholianBackgroundValidate(state,callback=()=>{},request=null) {
      // AD_MOD47:0b23/0701,49 list order and51:0873/08bc/0910. Sprite
      // virtual drawing is the caller's job; dirty selection and commits are
      // kept here so clipped DrawToBackground calls consume the native RNG.
      const events=[],sprites=state.sprites,emit=event=>{events.push(event);callback(event);},excluded=request?.exclude??null;
      const signed=value=>(value<<16)>>16;
      const empty=r=>r[0]>=r[2]||r[1]>=r[3];
      const union=(a,b)=>empty(a)?b.slice():empty(b)?a.slice():[Math.min(a[0],b[0]),Math.min(a[1],b[1]),Math.max(a[2],b[2]),Math.max(a[3],b[3])];
      const intersection=(a,b)=>{const r=[Math.max(a[0],b[0]),Math.max(a[1],b[1]),Math.min(a[2],b[2]),Math.min(a[3],b[3])];return r[0]<r[2]&&r[1]<r[3]?r:null;};
      const changed=s=>s.image||s.resize||s.move||s.restore||s.hidden;
      const dirty=s=>s.move?union(s.rect,s.next):s.rect.slice();
      const fits=r=>signed(r[2]-r[0])<=state.maximum[0]&&signed(r[3]-r[1])<=state.maximum[1];
      const spriteEvent=(slot,index,rect)=>{const event={kind:'sprite',slot,id:sprites[index].id??index};if(rect)event.rect=rect.slice();emit(event);};
      const validateRect=rect=>{
        emit({kind:'background',rect:rect.slice()});
        if(state.restore)for(let i=0;i<sprites.length;i++){const s=sprites[i],clip=intersection(s.rect,rect);if(!s.restore&&clip)spriteEvent(24,i,clip);}
        for(let i=sprites.length-1;i>=0;i--){const s=sprites[i];if(!s.selected){if(i===excluded&&request?.drawExcluded)spriteEvent(8,i);continue;}
          spriteEvent(16,i);
          if(s.move){s.rect=s.next.slice();s.move=0;}
          if(s.resize){s.size=[signed(s.rect[2]-s.rect[0]),signed(s.rect[3]-s.rect[1])];s.resize=0;}
          s.image=0;if(s.saved)s.restore=1;s.hidden=0;s.selected=0;
        }
        if(state.restore)for(let i=0;i<sprites.length;i++){const s=sprites[i],clip=intersection(s.rect,rect);if(i!==excluded&&clip){spriteEvent(32,i,clip);if(s.saved&&s.restore&&s.rect.every((n,j)=>n===clip[j]))s.restore=0;}}
        for(let i=sprites.length-1;i>=0;i--){const s=sprites[i];if(s.hidden||i===excluded)continue;const r=s.move?s.next:s.rect,clip=intersection(r,rect);if(clip)spriteEvent(r.every((n,j)=>n===clip[j])?8:12,i,r.every((n,j)=>n===clip[j])?null:clip);}
        emit({kind:'finish',rect:rect.slice()});
      };
      if(request){validateRect(request.rect);return events;}
      if(!state.pending)return events;
      for(let i=0;i<sprites.length;i++){
        const first=sprites[i];if(!changed(first)){first.selected=0;continue;}
        let rect=dirty(first),contiguous=true;first.selected=1;
        if(!fits(rect)){validateRect(first.rect.slice());rect=first.rect.slice();}
        else for(let j=i+1;j<sprites.length;j++){
          const candidate=sprites[j];if(!changed(candidate)){candidate.selected=0;continue;}
          const merged=union(rect,dirty(candidate));
          if(fits(merged)){rect=merged;candidate.selected=1;if(contiguous)i=j;}
          else {contiguous=false;candidate.selected=0;}
        }
        validateRect(rect);
      }
      state.pending=0;return events;
    }
    tholianDirectorCreate(now,viewport,slider=50) {
      const state={random:{seed:0},viewport:viewport.slice(),slider,speed:slider<33?2:slider<66?4:6,rowCount:0};
      this.tholianDirectorResetTimers(state,now);
      const rowFill=this.tholianRandom(state.random)%2;
      state.enterprise=this.tholianEnterpriseCreate(state.random);state.enterprise.phase=0;
      state.enterprise.rect=this.tholianEnterprisePlace(state.enterprise,viewport);
      state.protected=state.enterprise.rect.slice();state.cache=state.protected.map((n,i)=>n+(i<2?-75:75));
      const diagonal=this.tholianRandom(state.random)%2;
      state.ships=[this.tholianShipCreate(false,0,!rowFill?1:0),this.tholianShipCreate(false,1,rowFill)];
      state.ships.forEach((ship,i)=>{ship.diag=i?diagonal:!diagonal?1:0;ship.rect=this.tholianShipInitialRect(ship,viewport);});
      state.order=[2,1,0];return state;
    }
    tholianDirectorReset(state,now,callbacks={}) {
      const operation=callbacks.operation??((offset,index,args)=>this.tholianShipOperation(state.ships[index],state.viewport,state.speed,offset,args));
      operation(0x1e57,0,[0]);operation(0x1e57,1,[0]);
      operation(0x1f73,0,[0]);operation(0x1f73,1,[1]);
      callbacks.remove?.(0,0);callbacks.remove?.(1,0);callbacks.validate?.();
      state.refresh=false;callbacks.blank?.();
      state.enterprise.rect=this.tholianEnterprisePlace(state.enterprise,state.viewport);
      state.protected=state.enterprise.rect.slice();state.cache=state.protected.map((n,i)=>n+(i<2?-75:75));
      callbacks.add?.(2,null,state.protected.slice());
      state.ships[1].diag=this.tholianRandom(state.random)%2;state.ships[0].diag=state.ships[1].diag?0:1;
      state.ships[1].rect=this.tholianShipInitialRect(state.ships[1],state.viewport);callbacks.add?.(1,2,state.ships[1].rect.slice());
      state.ships[0].rect=this.tholianShipInitialRect(state.ships[0],state.viewport);callbacks.add?.(0,1,state.ships[0].rect.slice());
      state.order=[2,1,0];state.enterprise.phase=0;state.ships.forEach(ship=>{ship.phase=0;});
      this.tholianDirectorResetTimers(state,now);state.ships.forEach(ship=>{ship.inactive=0;});
    }
    tholianDirectorResetTimers(state,now) {
      state.nextShip=(now+50)>>>0;state.nextBlink=(now+400)>>>0;
      state.nextEnterprise=(now+150)>>>0;state.nextPalette=(now+200)>>>0;state.refresh=true;
      state.random.seed=now&65535;state.maximumRows=this.tholianRandom(state.random)%10+6;
    }
    tholianDirectorTick(state,now,callbacks) {
      //2:17c9 uses a signed32-bit deadline difference, including wraparound.
      now>>>=0;state.now=now;const due=deadline=>((deadline-now)|0)<=0;
      const slider=callbacks.control();
      if(slider!==state.slider){
        state.slider=slider;state.speed=slider<33?2:slider<66?4:6;
        callbacks.speed(0,slider);callbacks.speed(1,slider);
        callbacks.invalidate(0);callbacks.validate();callbacks.invalidate(1);callbacks.validate();return;
      }
      if(state.refresh){callbacks.background();callbacks.stars();callbacks.validate();state.refresh=false;}
      if(due(state.nextPalette)&&state.ships[0].phase>=2){callbacks.palette(now);state.nextPalette=(now+200)>>>0;}
      if(due(state.nextBlink)&&state.enterprise.phase<3){callbacks.blink();state.nextBlink=(now+400)>>>0;}
      if(due(state.nextShip)){
        state.nextShip=(now+50)>>>0;
        this.tholianShipPhase(state,0,callbacks);this.tholianShipPhase(state,1,callbacks);
        if(state.ships[1].phase!==100&&state.enterprise.phase===0){
          callbacks.enterpriseMove(state.ships[1].large,due(state.nextEnterprise));callbacks.validate();
          if(due(state.nextEnterprise))state.nextEnterprise=callbacks.enterpriseDeadline(now)>>>0;
        }
      }
      callbacks.enterpriseDraw();
      if(due(state.nextEnterprise)){
        if(state.enterprise.phase===0&&state.ships[1].phase===100){state.enterprise.phase=2;callbacks.removeEnterprise();callbacks.validate();}
        else if(state.enterprise.phase===2&&state.ships[1].phase===100){
          if(!callbacks.departure()){state.enterprise.phase=3;state.nextEnterprise=(now+5000)>>>0;}
        }else if(state.enterprise.phase===3)callbacks.reset(now);
      }
    }
    tholianCachePrepare(state,clear,cache) {
      const rect=[0,0,cache[2]-cache[0],cache[3]-cache[1]],events=[];
      if(clear||state.captured)events.push({kind:'fill',canvas:'cache-small',rect:rect.slice(),rgb:[0,0,0]});
      else {events.push({kind:'copy',canvas:'cache-small',sourceCanvas:'screen',source:cache.slice(),rect:rect.slice()});state.captured=1;}
      events.push({kind:'fill',canvas:'cache-large',rect:rect.slice(),rgb:[0,0,0]},
        {kind:'raster',canvas:'cache-large-mask',rect:rect.slice(),rop:0xff0062});
      return events;
    }
    tholianCopySurface(target,source,from,to,clip=null,mask=null,transparent=false) {
      if(from[0]>=from[2]||from[1]>=from[3]||to[0]>=to[2]||to[1]>=to[3])return;
      const intersect=(a,b)=>[Math.max(a[0],b[0]),Math.max(a[1],b[1]),Math.min(a[2],b[2]),Math.min(a[3],b[3])],
        area=intersect(intersect(to,[0,0,target.width,target.height]),clip||to);
      const axis=(size,destination,horizontal)=>{
        if(size===destination)return null;
        if(destination>=size)return Array.from({length:destination},(_,i)=>Math.floor((2*i+1)*size/(2*destination)));
        const missing=size-destination,dropped=new Set(Array.from({length:missing},(_,i)=>Math.floor(((2*i+1)*size-missing-+horizontal)/(2*missing))));
        return Array.from({length:size},(_,i)=>i).filter(i=>!dropped.has(i));
      };
      const xx=axis(from[2]-from[0],to[2]-to[0],true),yy=axis(from[3]-from[1],to[3]-to[1],false);
      for(let y=area[1];y<area[3];y++)for(let x=area[0];x<area[2];x++){
        const sx=from[0]+(xx?xx[x-to[0]]:x-to[0]),sy=from[1]+(yy?yy[y-to[1]]:y-to[1]);
        if(sx<0||sy<0||sx>=source.width||sy>=source.height)continue;
        const at=sy*source.width+sx,value=source.pixels[at];
        if((mask&&mask.pixels[at])||(transparent&&value===255))continue;
        target.pixels[y*target.width+x]=value;
      }
    }
    tholianAttachGraphics(state,clear=true,raster=true) {
      const [,,width,height]=state.viewport,make=(w,h,fill=0)=>this.tholianWebSurface(w,h,fill),
        cacheWidth=state.cache[2]-state.cache[0],cacheHeight=state.cache[3]-state.cache[1];
      const model=id=>id===2?state.enterprise:state.ships[id];
      state.graphics={raster,dirty:true,clear,front:this.enterprise33Create('front'),clip:null,
        palette:this.data.webSource.palette.map(rgb=>rgb.slice()),paletteState:{phase:0,direction:1,indices:[23,24]},
        surfaces:raster?{screen:make(width,height,clear?0:255),mix:make(width,height),
          'cache-small':make(cacheWidth,cacheHeight),'cache-large':make(cacheWidth,cacheHeight),'cache-large-mask':make(cacheWidth,cacheHeight,255)}:{},
        background:{maximum:[360,184],pending:1,restore:1,sprites:state.order.map(id=>{
          const rect=model(id).rect.slice();return {id,rect,next:rect.slice(),image:1,hidden:1,restore:1,saved:1,resize:0,move:0,selected:0,
            size:[rect[2]-rect[0],rect[3]-rect[1]],saveSize:id===2?[180,82]:[80,72]};
        })}};
      for(const ship of state.ships){ship.mesh=this.tholianMeshCreate(state.random);this.tholianMeshConfigure(ship.mesh,ship.mode,ship.large,state.speed);}
      state.graphics.byId=new Map(state.graphics.background.sprites.map(sprite=>[sprite.id,sprite]));
      return state;
    }
    tholianSceneValidate(state,request=null) {
      return this.tholianBackgroundValidate(state.graphics.background,event=>this.tholianBackgroundPaint(state,event),request);
    }
    tholianSceneChange(state,id,kind,value) {
      const background=state.graphics.background,sprite=state.graphics.byId.get(id),index=background.sprites.indexOf(sprite);
      if(index>=0)this.tholianBackgroundSprite(background,index,kind,value);
      else {const detached={...background,sprites:[sprite]};this.tholianBackgroundSprite(detached,0,kind,value);background.pending=detached.pending;}
    }
    tholianSceneRemove(state,id,drawExcluded) {
      const background=state.graphics.background,sprite=state.graphics.byId.get(id),index=background.sprites.indexOf(sprite);
      if(index<0)return;
      this.tholianSceneValidate(state,{rect:sprite.rect.slice(),exclude:index,drawExcluded});
      if(sprite.saved)sprite.restore=1;background.sprites.splice(index,1);
    }
    tholianSceneAdd(state,id,after,rect) {
      const background=state.graphics.background,sprite=state.graphics.byId.get(id);
      sprite.rect=rect.slice();sprite.hidden=1;background.pending=1;
      const index=after===null?-1:background.sprites.findIndex(value=>value.id===after);
      background.sprites.splice(index+1,0,sprite);
    }
    tholianSceneOperation(state,offset,id,args=[]) {
      const ship=state.ships[id],before=ship.mode,result=this.tholianShipOperation(ship,state.viewport,state.speed,offset,args);
      if(ship.mode!==before||offset===0x1f73||offset===0x1e57){
        const diagonal=ship.mode>=2,padding=diagonal?ship.diagonalOffset:ship.flatOffset,
          width=diagonal?ship.width:ship.flatWidth,height=diagonal?ship.height:ship.flatHeight,
          left=([0,2,4].includes(ship.mode)?padding[0]:0),top=([2,5].includes(ship.mode)?padding[1]:0),rect=[left,top,left+width,top+height];
        for(const kind of ['imageRect','maskRect','image','mask'])this.tholianSceneChange(state,id,kind,rect);
      }
      const moves=![0x1e57,0x1f73].includes(offset)&&(offset!==0xc64||result)&&
        (offset!==0x1a28||[2,3].includes(before))&&(offset!==0x1c49||[4,5].includes(before));
      if(moves)this.tholianSceneChange(state,id,'moveTo',ship.rect);
      this.tholianMeshConfigure(ship.mesh,ship.mode,ship.large,state.speed);return result;
    }
    tholianSceneCallbacks(state) {
      const graphics=state.graphics,raster=events=>{if(graphics.raster)this.tholianRasterEvents(graphics,events);};
      return {control:()=>this.tholianSpeedControl(),
        speed:id=>this.tholianMeshConfigure(state.ships[id].mesh,state.ships[id].mode,state.ships[id].large,state.speed),
        invalidate:id=>this.tholianSceneChange(state,id,'move',[0,0]),validate:()=>this.tholianSceneValidate(state),
        operation:(offset,id,args)=>this.tholianSceneOperation(state,offset,id,args),
        play:cue=>this.cue(cue),
        warp:()=>{
          this.cue(1001);const sprite=graphics.byId.get(2),rect=(sprite.move?sprite.next:sprite.rect).slice();
          this.tholianSceneRemove(state,2,0);this.tholianSceneAdd(state,2,0,rect);
        },
        background:()=>raster(this.tholianCachePrepare(state,graphics.clear,state.cache)),
        stars:()=>{state.stars=this.tholianStarsCreate(state.random,state.viewport);raster(state.stars.events);},
        palette:now=>{for(const event of this.tholianPaletteStep(graphics.paletteState,now))graphics.palette[event.index]=event.rgb.map(value=>Math.round(value/257));graphics.dirty=true;},
        blink:()=>raster(this.tholianStarBlink(state.stars,state.protected)),
        enterpriseMove:(large,due)=>{for(const event of this.tholianEnterpriseMove(state.enterprise,large,due,state.cache))this.tholianSceneChange(state,2,'moveTo',event.rect);},
        enterpriseDeadline:now=>this.tholianEnterpriseDeadline(state.enterprise,now),
        enterpriseDraw:()=>this.enterprise33Commands(graphics.front,state.now,0,0,0),
        removeEnterprise:()=>this.tholianSceneRemove(state,2,1),
        departure:()=>{const result=this.tholianCacheDeparture(state.stars,state.cache,state.enterprise.rect);raster(result.events);return result.result;},
        reset:now=>this.tholianDirectorReset(state,now,{operation:(offset,id,args)=>this.tholianSceneOperation(state,offset,id,args),
          remove:(id,flag)=>this.tholianSceneRemove(state,id,flag),validate:()=>this.tholianSceneValidate(state),
          blank:()=>{if(graphics.raster&&graphics.clear){graphics.surfaces.screen.pixels.fill(0);graphics.dirty=true;}},
          add:(id,after,rect)=>this.tholianSceneAdd(state,id,after,rect)})};
    }
    tholianSpeedControl() {
      const value=this.setting('ship-speed','50'),number=Number(value);
      return Number.isFinite(number)?clamp(Math.trunc(number),0,100):({Slow:0,Medium:50,Fast:100}[value]??50);
    }
    tholianDissolveTick(graphics) {
      const job=graphics.dissolve;if(!job)return;
      const output=this.dissolveStep(job.state),source=graphics.surfaces[job.sourceCanvas],target=graphics.surfaces[job.canvas];
      const pixels=output.tail?[...output.points,output.tail]:output.points;
      for(const [x,y] of pixels){
        const tx=job.rect[0]+x,ty=job.rect[1]+y,sx=job.source[0]+x,sy=job.source[1]+y;
        if(tx<0||ty<0||tx>=target.width||ty>=target.height||sx<0||sy<0||sx>=source.width||sy>=source.height)continue;
        target.pixels[ty*target.width+tx]=source.pixels[sy*source.width+sx];
      }
      graphics.dirty=true;if(output.result===2)graphics.dissolve=null;
    }
    tholianSourceFrame(g,dt) {
      const width=Math.floor(this.w),height=Math.floor(this.h);let scene=this.tholianScene;
      if(!scene||scene.layer!==this.layer){
        const now=Math.floor(Math.random()*65536),clear=this.flag('clear-screen-first',true);
        scene=this.tholianAttachGraphics(this.tholianDirectorCreate(now,[0,0,width,height],this.tholianSpeedControl()),clear);
        Object.assign(scene,{layer:this.layer,clock:now,accumulator:0});this.tholianScene=scene;
        scene.callbacks=this.tholianSceneCallbacks(scene);this.tholianDirectorTick(scene,now,scene.callbacks);
        const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
        scene.graphics.output=canvas;scene.graphics.outputContext=canvas.getContext('2d');
        scene.graphics.outputPixels=scene.graphics.outputContext.createImageData(width,height);
      }
      scene.accumulator+=clamp(dt,0,.25)*1000;
      // The host supplies original Time calls.50ms is the explicit modern
      // cadence policy; all internal guards retain their original deadlines.
      while(scene.accumulator+1e-7>=50){
        scene.accumulator-=50;scene.clock=(scene.clock+50)>>>0;
        // Native XDissolve blocks its caller. Yield its raster work to the
        // browser, while keeping controller updates blocked until completion.
        if(!scene.graphics.dissolve)this.tholianDirectorTick(scene,scene.clock,scene.callbacks);
        this.tholianDissolveTick(scene.graphics);
      }
      const graphics=scene.graphics;
      if(graphics.dirty){
        this.tholianWebRgba(graphics.surfaces.screen,graphics.palette,graphics.outputPixels.data);
        graphics.outputContext.putImageData(graphics.outputPixels,0,0);graphics.dirty=false;
      }
      if(!graphics.clear)g.drawImage(this.desktop,0,0,width,height);
      g.drawImage(graphics.output,0,0);
    }
    tholianBackgroundPaint(state,event) {
      const graphics=state.graphics,{surfaces,background}=graphics,mix=surfaces.mix;
      if(event.kind==='background'){
        graphics.clip=event.rect.slice();if(graphics.raster)this.tholianCopySurface(mix,surfaces.screen,event.rect,event.rect);
      }else if(event.kind==='finish'){
        if(graphics.raster)this.tholianCopySurface(surfaces.screen,mix,event.rect,event.rect);
        graphics.dirty=true;graphics.clip=null;
      }else if(event.kind==='sprite'){
        const sprite=background.sprites.find(s=>s.id===event.id),model=event.id===2?state.enterprise:state.ships[event.id];
        if(event.slot===16){
          // The original subclass stamps during DrawToBackground, before
          // AdvanceFrame; its getter already exposes a pending move.
          if(event.id===2||![1,2,4,6,8,10,12].includes(model.phase))return;
          const rect=(sprite.move?sprite.next:sprite.rect).slice(),commands=this.tholianMeshDraw(model.mesh,rect,state.viewport,state.cache);
          if(graphics.raster)for(const command of commands){
            const target=command.canvas==='screen'?'mix':command.canvas;
            this.tholianWebApply({...command,canvas:target},surfaces,this.tholianWebBanks(),target==='mix'?graphics.clip:null);
          }
        }else if(graphics.raster&&(event.slot===24||event.slot===32)){
          const rect=event.rect;
          if(event.slot===24){
            if(sprite.savedSurface)this.tholianCopySurface(mix,sprite.savedSurface,rect.map((v,i)=>v-sprite.rect[i%2]),rect,graphics.clip);
          }else{
            //5:0770 allocates a fixed80x72 saved background. Rebuilding
            // ship art on a size change does not discard that saved canvas.
            if(!sprite.savedSurface)sprite.savedSurface=this.tholianWebSurface(...sprite.saveSize,0);
            this.tholianCopySurface(sprite.savedSurface,mix,rect,rect.map((v,i)=>v-sprite.rect[i%2]));
          }
        }else if(graphics.raster&&(event.slot===8||event.slot===12)){
          const image=event.id===2?this.enterprise33Frame('front',graphics.front.phase,false,true):
            this.images[this.data.webSource.shipBanks[+!!model.large][model.mode].bitmap],
            key=event.id===2?'enterprise:'+graphics.front.phase:'ship:'+model.large+':'+model.mode,
            body=this.tholianIndexedImage(image,key),clip=event.rect||graphics.clip;
          this.tholianCopySurface(mix,body,[0,0,body.width,body.height],sprite.rect,clip,null,true);
          if(event.id===2){
            const source=sprite.rect.map((v,i)=>v-state.cache[i%2]);
            this.tholianCopySurface(mix,surfaces['cache-large'],source,sprite.rect,clip,surfaces['cache-large-mask']);
          }
        }
      }
    }
    tholianIndexedImage(image,key) {
      const cache=this.tholianImagePixels||(this.tholianImagePixels=new Map());if(cache.has(key))return cache.get(key);
      const canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height;
      const g=canvas.getContext('2d');g.drawImage(image,0,0);const rgba=g.getImageData(0,0,canvas.width,canvas.height).data;
      const palette=new Map(this.data.webSource.palette.map((rgb,i)=>[rgb.join(','),i])),surface=this.tholianWebSurface(canvas.width,canvas.height,255);
      for(let i=0;i<surface.pixels.length;i++)if(rgba[i*4+3]){
        const colour=Array.from(rgba.slice(i*4,i*4+3)).join(','),index=palette.get(colour);
        if(index===undefined)throw new Error('Original Tholian artwork color is absent from PALETTE: '+colour);
        surface.pixels[i]=index;
      }
      cache.set(key,surface);return surface;
    }
    tholianRasterEvents(scene,events) {
      const surfaces=scene.surfaces,palette=this.data.webSource.palette;
      for(const event of events){
        const target=surfaces[event.canvas];
        if(event.kind==='point'){
          const [x,y]=event.point;if(x<0||y<0||x>=target.width||y>=target.height)continue;
          target.pixels[y*target.width+x]=palette.findIndex(rgb=>rgb.every((v,i)=>v===Math.round(event.rgb[i]/257)));
        }else if(event.kind==='fill'||event.kind==='raster'){
          const value=event.kind==='raster'?255:palette.findIndex(rgb=>rgb.every((v,i)=>v===Math.round(event.rgb[i]/257)));
          const [l,t,r,b]=event.rect,left=Math.max(0,l),right=Math.min(target.width,r);
          if(right>left)for(let y=Math.max(0,t);y<Math.min(target.height,b);y++)target.pixels.fill(value,y*target.width+left,y*target.width+right);
        }else if(event.kind==='copy'||event.kind==='masked-copy'){
          if(event.sourceCanvas==='star-image'){
            const image=this.tholianIndexedImage(this.image(4000,'#ffffff'),'star');
            this.tholianCopySurface(target,image,event.source,event.rect,null,null,true);
          }else this.tholianCopySurface(target,surfaces[event.sourceCanvas],event.source,event.rect,null,event.maskCanvas?surfaces[event.maskCanvas]:null);
        }else if(event.kind==='dissolve'){
          // The Win16 call blocks until completion. A bounded browser job
          // retains its original pixel order while keeping the lock responsive.
          scene.dissolve={...event,state:this.dissolveCreate(event.rect[2]-event.rect[0],event.rect[3]-event.rect[1],400)};
        }
        if(event.canvas==='screen')scene.dirty=true;
      }
    }
    tholianMeshCreate(seedState) {
      return {random:seedState,x:10,xCount:0,diagonal:0,diagonalCount:0};
    }
    tholianMeshConfigure(mesh,mode,large,speed) {
      Object.assign(mesh,{mode,large:!!large,speed});
      const size=large?'large':'small';
      mesh.bank=(mode<2?'h':mode<4?'down-right':'down-left')+'-'+size;
      mesh.thickness=mode<2?(large?5:3):(large?67:59);
      mesh.sourceRect=[0,0,mode<2?(large?90:81):mesh.thickness,mesh.thickness];
      return mesh;
    }
    tholianMeshDraw(mesh,rect,viewport,cacheRect) {
      const intersects=(a,b)=>Math.max(a[0],b[0])<Math.min(a[2],b[2])&&Math.max(a[1],b[1])<Math.min(a[3],b[3]);
      if(!intersects(rect,viewport))return [];
      const halfHeight=Math.trunc((rect[3]-rect[1])/2),mode=mesh.mode;
      let source;
      // THOLIAN6:1147 stamps the leading edge, then moves the caller's
      // rectangle ten pixels behind the ship for the diagonal pieces.
      if(mode<2){
        if(mode===0)rect[2]=rect[0]+mesh.speed;else rect[0]=rect[2]-mesh.speed;
        rect[1]+=halfHeight-Math.trunc(mesh.thickness/2);rect[3]=rect[1]+mesh.thickness;
        source=[mesh.x,0,mesh.x+mesh.speed,mesh.thickness];
      }else{
        if(mode===2||mode===4)rect[2]=rect[0]+10;else rect[0]=rect[2]-10;
        if(mode===2||mode===5)rect[3]=rect[1]+10;else rect[1]=rect[3]-10;
        const d=mesh.diagonal,t=mesh.thickness;
        source=mode<4?[d,d,d+10,d+10]:[d,t-10-d,d+10,t-d];
        const dx=(mode===2||mode===4)?10:-10,dy=(mode===2||mode===5)?10:-10;
        for(let i=0;i<4;i++)rect[i]+=i%2?dy:dx;
      }
      const commands=[],append=canvas=>commands.push({kind:'masked-copy',canvas,sourceBank:mesh.bank,maskBank:mesh.bank+'-mask',source:source.slice(),mask:source.slice(),rect:rect.slice()});
      append('screen');
      if(intersects(rect,cacheRect)){
        for(let i=0;i<4;i++)rect[i]-=cacheRect[i%2];
        append(mesh.large?'cache-large':'cache-small');
        if(mesh.large)commands.push({kind:'copy',mode:1,canvas:'cache-large-mask',sourceBank:mesh.bank+'-mask',source:source.slice(),rect:rect.slice()});
      }
      // Both texture cursors advance on every visible draw, even when only
      // one is displayed. Their resets consume the scene's shared PRNG.
      const random=()=>{mesh.random.seed=(Math.imul(mesh.random.seed,0x015a4e35)+1)>>>0;return(mesh.random.seed>>>16)&32767;};
      mesh.x+=mesh.speed;mesh.xCount+=mesh.speed;
      if(mesh.xCount>40){mesh.x=10+random()%21;mesh.xCount=0;}
      mesh.diagonal+=mesh.speed;mesh.diagonalCount+=mesh.speed;
      if(mesh.diagonalCount>10){mesh.diagonal=2+random()%34;mesh.diagonalCount=0;}
      return commands;
    }
    tholianWebBanks() {
      if(this.tholianBanks)return this.tholianBanks;
      const banks={};
      for(const [name,rid,flip] of [['h-small',2400,false],['h-large',2402,false],
        ['down-left-small',2401,false],['down-right-small',2401,true],
        ['down-left-large',2403,false],['down-right-large',2403,true]]){
        const record=this.data.webSource.textures[rid],pixels=new Uint8Array(record.w*record.h),mask=new Uint8Array(pixels.length);
        for(let y=0;y<record.h;y++)for(let x=0;x<record.w;x++){
          const at=y*record.w+x,from=y*record.w+(flip?record.w-1-x:x);
          pixels[at]=parseInt(record.pixels.slice(from*2,from*2+2),16);mask[at]=record.mask[from]==='1'?255:0;
        }
        banks[name]={width:record.w,height:record.h,pixels};
        banks[name+'-mask']={width:record.w,height:record.h,pixels:mask};
      }
      return this.tholianBanks=banks;
    }
    tholianWebSurface(width,height,fill=255) {
      return {width,height,pixels:new Uint8Array(width*height).fill(fill)};
    }
    tholianWebApply(command,surfaces,banks=this.tholianWebBanks(),clip=null) {
      const target=surfaces[command.canvas],source=banks[command.sourceBank],mask=banks[command.maskBank];
      const [left,top,right,bottom]=command.rect,[sx,sy]=command.source;
      const limit=clip||[0,0,target.width,target.height];
      for(let y=Math.max(0,top,limit[1]);y<Math.min(target.height,bottom,limit[3]);y++)for(let x=Math.max(0,left,limit[0]);x<Math.min(target.width,right,limit[2]);x++){
        const u=sx+x-left,v=sy+y-top;
        if(u<0||v<0||u>=source.width||v>=source.height)continue;
        const from=v*source.width+u,to=y*target.width+x;
        if(command.kind==='copy')target.pixels[to]&=source.pixels[from];
        else if(!mask.pixels[from])target.pixels[to]=source.pixels[from];
      }
    }
    tholianWebRgba(surface,palette,output=null) {
      const rgba=output||new Uint8ClampedArray(surface.pixels.length*4);
      // One word per pixel avoids millions of tiny TypedArray.set calls and
      // reuses ImageData at screen resolution. Pack for the host byte order.
      const little=new Uint8Array(new Uint32Array([1]).buffer)[0]===1,packed=new Uint32Array(256);
      for(let i=0;i<palette.length;i++){
        const [r,g,b]=palette[i];packed[i]=little?(r|g<<8|b<<16|0xff000000)>>>0:(r<<24|g<<16|b<<8|255)>>>0;
      }
      const pixels=surface.pixels;
      if(rgba.byteOffset%4===0){
        const words=new Uint32Array(rgba.buffer,rgba.byteOffset,pixels.length);
        for(let i=0;i<pixels.length;i++)words[i]=packed[pixels[i]];
      }else{
        for(let i=0;i<pixels.length;i++){
          const offset=i*4,index=pixels[i],rgb=palette[index];
          rgba[offset]=rgb?.[0]||0;rgba[offset+1]=rgb?.[1]||0;rgba[offset+2]=rgb?.[2]||0;rgba[offset+3]=index===255?0:255;
        }
      }
      return rgba;
    }
    tholianPaletteStep(state,now) {
      const colours=[[52428,52428,0],[65535,43690,0],[34952,17476,0]],
        pair=[[0,1],[1,2],[2,0],[0,2],[1,0],[2,1]][state.phase];
      const events=pair.map((colour,i)=>({kind:'palette',index:state.indices[i],rgb:colours[colour].slice()}));
      state.phase+=state.direction;
      if(state.phase>5){state.phase=4;state.direction=-1;}
      if(state.phase<0){state.phase=1;state.direction=1;}
      state.nextAt=(now+200)>>>0;
      return events;
    }
    dissolveCreate(width,height,chunk=400) {
      if(!Number.isInteger(width)||!Number.isInteger(height)||width<0||height<0||width>32767||height>32767)
        throw new RangeError('Original dissolve bounds must fit signed 16-bit dimensions');
      const taps=[0,0,3,6,12,20,48,96,184,272,576,1280,3232,6912,13568,24576,
        46080,73728,132096,466944,589824,1310720,3145728,4194304,14155776,18874368,
        59244544,119537664,150994944,335544320,847249408,1207959552];
      const ybits=height?32-Math.clz32(height):0,bits=(width?32-Math.clz32(width):0)+ybits;
      return {width,height,chunk:Math.trunc(chunk),ybits,ymask:(1<<ybits)-1,tap:taps[bits],word:1,done:!width||!height};
    }
    dissolveStep(state,accept=null,iterationBudget=16384) {
      if(state.done)return {points:[],tail:null,result:2,state:state.word,yielded:false,iterations:0};
      const points=[];let x,y,iterations=0,yielded=false;
      // AD_MOD32:02f9 advances a maximal-length LFSR, counting accepted
      // pixels rather than rejected mask/bounds candidates. Its strict count
      // limit leaves the current pixel to be repeated on the next callback.
      for(;;){
        x=state.word>>>state.ybits;y=state.word&state.ymask;iterations++;
        if(x<state.width&&y<state.height&&(!accept||accept(x,y))){
          points.push([x,y]);if(points.length>state.chunk)break;
        }
        state.word=((state.word>>>1)^((state.word&1)?state.tap:0))>>>0;
        if(state.word===1)break;
        // A fully transparent modern mask must yield without blocking the
        // browser or lock. The source candidate order remains unchanged.
        if(iterations>=Math.max(1,iterationBudget)){yielded=true;break;}
      }
      state.done=!yielded&&state.word===1;
      // The original emits a final raster operation at its last coordinates,
      // including tiny out-of-bounds cases. Callers retain their canvas clip.
      return {points,tail:state.done?[x,y]:null,result:state.done?2:1,state:state.word,yielded,iterations};
    }
    tholian_web(g,dt) {
      return this.tholianSourceFrame(g,dt);
    }
    communications(g,dt) {
      if(this.data.commsSource?.director)return this.commsSourceDirector(g,dt);
      const subspace=this.setting('style','Random');
      if((subspace==='Beam 10'||subspace==='Beam 24')&&this.data.commsSource?.beam)return this.commsBeam(g,dt);
      if((subspace==='Subspace 10'||subspace==='Subspace 24')&&this.data.commsSource?.subspace)return this.commsSubspace(g,dt);
      if(subspace==='Zap Klingon 30'&&this.data.commsSource?.klingon)return this.commsKlingon(g,dt);
      if(this.setting('style','Random')==='Hortavetica 22'&&this.data.commsSource?.horta)return this.commsHorta(g,dt);
      const presets=this.data.strings['1701']||['Out to lunch.'];const selected=this.setting('message','Random');
      if(this.stateTime>30){this.stateTime=0;this.index++;}
      const labels=['Out to Lunch','Gone...','Neutral Zone','Nomad','Spock','Herbert!','Destruct','Lower Shields'];
      const index=selected==='Random'?this.index%presets.length:Math.max(0,labels.indexOf(selected));
      const message=selected==='Custom'?this.setting('custom-message','Live long and prosper.'):presets[index%presets.length];
      const style=this.setting('style','Random'),effective=style==='Random'?['Subspace 24','Beam 24','Hortavetica 22','Zap Klingon 30'][this.index%4]:style;
      const horta=effective.startsWith('Horta'),beam=effective.startsWith('Beam'),zap=effective.startsWith('Zap');
      const font=zap?103:horta?104:/10/.test(effective)?100:102;
      const x=this.w*(.12+(this.index%3)*.06),y=this.h*(.29+(this.index%2)*.12),width=this.w-x-35;
      const show=message.slice(0,Math.floor(this.stateTime*(horta?5:beam?35:11)));
      // Subspace transmissions have a Starfleet masthead and a small official
      // footer. Beam and Horta messages are independent effects on black.
      if(!horta && !beam){
        this.draw(g,2605,72,45);
        this.bitmapText(g,this.index%2?'URGENT':'CODE: RED',this.w*.49,111,this.w*.49,102,'#ac103a');
        this.bitmapText(g,'OFFICIAL STARFLEET COMMUNIQUE',this.w*.29,this.h-29,this.w*.7,100,'#999999');
      }
      this.bitmapText(g,show,x,y,width,font,horta?'#b9bab2':beam?'#bdb5bc':'#eea151');
      const cursor=this.firstCommsCursor(show,x,y,width,font);
      if(horta){
        this.draw(g,1640+Math.floor(this.t*7)%3,cursor.x+12,cursor.y+20);
        this.draw(g,1615+Math.floor(this.t*7)%4,Math.min(this.w-15,cursor.x+62),cursor.y+16);
      } else if(!beam && show.length<message.length){g.fillStyle='#bcbaba';g.fillRect(cursor.x,cursor.y,13,this.data.fonts?.[String(font)]?.height||24);}
      if(beam && this.stateTime<3){g.fillStyle='#bbb6c9';for(let i=0;i<60;i++)g.fillRect(x+rand(0,width),y+rand(0,60),1,rand(1,10));}
      if(this.t>this.next){this.cue(horta?1700:beam?1900:zap?1910:1100);this.next=this.t+30;}
    }
    commsAnsi(text) {
      const extra='€\u0081‚ƒ„…†‡ˆ‰Š‹Œ\u008dŽ\u008f\u0090‘’“”•–—˜™š›œ\u009džŸ';
      return Array.from(String(text),c=>{const n=c.codePointAt(0),i=extra.indexOf(c);return String.fromCharCode(i>=0?128+i:n<=255?n:63);}).join('');
    }
    commsTextMeasure(text,id) {
      const font=this.data.fonts[id],bitmap=this.data.bitmaps[font.bitmap];
      return Array.from(this.commsAnsi(text)).reduce((sum,c)=>{const i=c.charCodeAt(0)-33;return sum+(font.offsets[i]===undefined?font.space:(font.offsets[i+1]??bitmap.w)-font.offsets[i]);},0);
    }
    originalTextWrap(input,available,measure) {
      // AD_MOD36:023e appends a sentinel space.03c8 keeps distinct word-end
      // and next-word pointers, including the original empty/CR/LF behavior.
      const text=String(input)+' ',lines=[],at=i=>text[i]??'\0';
      const space=c=>' \t\n\r\v\f'.includes(c),punct=c=>'-!?;:'.includes(c);let start=0;
      while(start<text.length){
        let cut=start,next=start,scan=start,skip=start,fit=true;
        for(let attempt=0;attempt<2;attempt++){
          const word=attempt===0;cut=next=scan=skip=start;
          while(true){
            fit=measure(text.slice(start,scan))<=available;
            if(!fit||at(skip)==='\0')break;
            cut=scan;next=skip;scan=skip;
            if(at(cut)==='\r'||at(cut)==='\n'){next=cut+1;break;}
            if(!word){scan++;skip++;continue;}
            while(at(scan)!=='\0'&&!space(at(scan))&&!punct(at(scan))){scan++;skip++;}
            while(at(skip)!=='\0'&&(space(at(skip))||punct(at(skip))))skip++;
            if(punct(at(scan)))scan++;
          }
          if(at(skip)==='\0'&&fit){cut=scan;next=skip;}
          if(next!==start||!word)break;
        }
        lines.push(text.slice(start,cut));
        // A viewport narrower than one glyph can make the historical fallback
        // fail to advance. Bound that input instead of hanging the browser.
        if(next<=start)break;start=next;
      }
      return lines;
    }
    commsTextWrap(text,id,available) {
      return this.originalTextWrap(text,available,value=>this.commsTextMeasure(value,id));
    }
    commsSlowCreate(font,colour,interval) {
      return {font,colour,interval,last:0,main:2,char:0,cursor:false,cursorLast:0,flash:false,flashOn:true,flashPeriod:0,flashRatio:0,flashLast:0,flashWait:0};
    }
    commsSlowCursor(s,on,emit) {
      if(on===s.cursor)return;s.cursor=on;const f=this.data.fonts[s.font];
      emit({kind:'fill',colour:on?[65535,65535,65535]:[0,0,0],rect:[s.x,s.y-f.ascent,s.x+f.space,s.y]});
    }
    commsSlowCue(s,text,x,y,emit,center=false) {
      this.commsSlowCursor(s,false,emit);s.text=text;s.char=0;s.main=1;
      s.origin=[x-(center?Math.trunc(this.commsTextMeasure(text,s.font)/2):0),y];[s.x,s.y]=s.origin;this.commsSlowCursor(s,true,emit);
    }
    commsSlowTick(s,now,emit) {
      const before=s.main;
      if(s.main===1&&((now-s.last)>>>0)>=s.interval){
        s.last=now;this.commsSlowCursor(s,false,emit);const c=s.text[s.char]||'\0';
        emit({kind:'text',text:c,xy:[s.x,s.y],font:s.font,colour:s.colour});s.x+=this.commsTextMeasure(c,s.font);
        if(++s.char>=Math.max(1,s.text.length))s.main=0;
        this.commsSlowCursor(s,true,emit);
      }
      if(s.main===0&&before===1){s.cursorLast=now;s.flashLast=now;s.flashWait=Math.trunc(s.flashPeriod*s.flashRatio/100);}
      if(s.main===0||s.main===2){
        if(s.main===0&&((now-s.cursorLast)>>>0)>500){s.cursorLast=now;this.commsSlowCursor(s,!s.cursor,emit);}
        if(s.flash&&((now-s.flashLast)>>>0)>s.flashWait){
          s.flashOn=!s.flashOn;s.flashWait=Math.trunc(s.flashPeriod*(s.flashOn?s.flashRatio:100-s.flashRatio)/100);s.flashLast=now;
          emit({kind:'text',text:s.text,xy:s.origin,font:s.font,colour:s.flashOn?s.colour:[0,0,0]});
        }
      }
      return s.main;
    }
    commsSubspaceCreate(width,height,message,fontId,now=0,random=()=>Math.floor(Math.random()*32768)) {
      let left=Math.trunc(Math.trunc(Math.max(0,width-200)*60/100)/2),top=Math.trunc(Math.trunc(height*90/100)/2);
      let bounds=[left,top,width-left,height-Math.trunc(Math.trunc(height*20/100)/2)];
      const jx=Math.max(4,Math.trunc(left*20/100)),jy=Math.max(4,Math.trunc(top*20/100));
      const dy=random()%(2*jy)-jy,dx=random()%(2*jx)-jx;bounds=bounds.map((v,i)=>v+(i%2?dy:dx));
      const extra=random()%8-4;bounds=bounds.map((v,i)=>v+(i%2?0:extra));
      const headings=this.data.strings['1967'],heading=headings[random()%headings.length].slice(0,28),font=this.data.fonts[fontId];
      const lines=this.commsTextWrap(String(message),fontId,bounds[2]-bounds[0]-font.space)
        .filter((_,i)=>i===0||bounds[1]+font.ascent+i*(font.ascent+font.descent)<=bounds[3]);
      bounds[3]=bounds[1]+lines.length*(font.ascent+font.descent);
      const s={width,height,bounds,bodyBounds:bounds.slice(),fontId,lines,line:0,heading,random,start:now,alertWait:0,typingWait:0,
        headerPhase:0,doneAt:null,body:this.commsSlowCreate(fontId,[65280,48128,4352],50),head:this.commsSlowCreate('101',[65535,65535,65535],0),blank:[],cue:[]};
      const emit=e=>s.blank.push(e);
      if(width>=350&&height>=250){
        const logo=[20,15,77,105],ldy=random()%Math.trunc(height*8/100),ldx=random()%Math.trunc(width*10/100);
        emit({kind:'image',canvas:'screen',rid:'2605',rect:logo.map((v,i)=>v+(i%2?ldy:ldx))});
      }
      if(width>=250&&height>=250){
        let footerY=height-60+Math.trunc(height*8/100)-random()%Math.trunc(height*8/50);footerY=Math.max(footerY,bounds[3]+20);
        if(footerY>=height-10){footerY=height-10;const delta=footerY-20-bounds[3];s.bounds=bounds.map((v,i)=>v+(i%2?delta:0));}
        this.commsSlowCue(s.head,'OFFICIAL STARFLEET COMMUNIQUE',Math.trunc(width/2),footerY,emit,true);
      }
      if((random()>>4)%100<=20){emit({kind:'cue',cue:1910});s.alertWait=1352;}
      if(lines.length)this.commsSubspaceCueLine(s,e=>s.cue.push(e));else{s.body.main=2;s.doneAt=now;}
      return s;
    }
    commsSubspaceCueLine(s,emit) {
      const f=this.data.fonts[s.fontId];this.commsSlowCue(s.body,s.lines[s.line],s.bodyBounds[0],s.bodyBounds[1]+f.ascent+s.line*(f.ascent+f.descent),emit);s.typingWait=0;
    }
    commsSubspaceTick(s,now,emit=()=>{}) {
      let threadState;
      if(s.alertWait)threadState=1;
      else{
        threadState=this.commsSlowTick(s.body,now,emit);
        if(threadState===0&&s.line+1<s.lines.length){s.line++;this.commsSubspaceCueLine(s,emit);threadState=1;}
      }
      if(s.alertWait){if(((now-s.start)>>>0)>s.alertWait){s.start=now;s.alertWait=0;}}
      else{
        const state=this.commsSlowTick(s.head,now,emit);
        if(state===0){
          if(!s.headerPhase){
            s.headerPhase=1;this.commsSlowCursor(s.head,false,emit);s.head.main=2;s.head.font='103';s.head.colour=[65280,0,0];
            s.head.flash=true;s.head.flashPeriod=1500;s.head.flashRatio=70;
            this.commsSlowCue(s.head,s.heading,s.bounds[2]-this.commsTextMeasure(s.heading,'103'),s.bounds[1]-35,emit);
          }else{this.commsSlowCursor(s.head,false,emit);s.head.main=2;}
        }
        if(threadState===1&&((now-s.start)>>>0)>s.typingWait){
          s.start=now;const id=(s.random()>>4)&1?1100:1101;emit({kind:'cue',cue:id});s.typingWait=this.data.commsSource.subspace.cueMilliseconds[id];
        }
      }
      if(threadState===0&&s.doneAt===null)s.doneAt=now;
      return threadState;
    }
    commsBorlandRandom(initial) {
      const random=()=>{random.seed=(Math.imul(random.seed,0x015a4e35)+1)>>>0;return(random.seed>>>16)&32767;};
      random.seed=initial>>>0;return random;
    }
    commsBeamBiased(random,bias) {
      // COMMS11:0c8b uses nested INTEGER divisions of a cubic, rather than
      // a uniform brightness or a floating-point easing curve.
      const r=random();
      if(r<bias)return bias-Math.floor(Math.floor(r*r/Math.max(bias,1))*r/Math.max(bias,1));
      const q=32767-r,p=Math.max(32767-bias,1);
      return bias+Math.floor(Math.floor(q*q/p)*q/p);
    }
    commsBeamStencil(s,x,y,color=0) {
      let value;
      if(s.count>16){
        const phase=(Math.trunc((s.rect[3]-y)*32767/(s.rect[3]-s.rect[1]))>>>0)&3;
        value=s.random()%(s.count>>>2)*4+phase;
      }else value=s.random()%s.count;
      return s.start+s.offset+color*s.count+value;
    }
    commsBeamCoreCreate(width,height,seed,reveal,palette,rect=[0,0,width,height]) {
      const s={rect:rect.slice(),width,height,start:4,count:232,offset:10,pending:232,perGroup:3,groups:1,
        frames:20,threshold:1608,reveal,random:this.commsBorlandRandom(seed),pen:[39321,39321,65535],
        palette:palette.map(rgb=>rgb.slice()),clock:0,pixels:[]};
      for(let i=s.start;i<s.start+s.count;i++)s.palette[i]=reveal?[256,256,256]:s.pen.slice();
      // Original Cue generates eight rows, then repeats them with CopyPixels.
      // Font coverage is a separate monochrome AND operation, not random dots.
      if(reveal)for(let y=rect[1];y<rect[1]+8;y++)for(let x=rect[0];x<rect[2];x++)
        s.pixels.push([x,y,this.commsBeamStencil(s,x,y)]);
      return s;
    }
    commsBeamCoreTick(s,now) {
      const elapsed=(now-s.clock)>>>0,updates=[];
      const rotate=()=>{
        const block=s.palette.slice(s.start,s.start+s.count);
        for(let j=0;j<block.length;j++)s.palette[s.start+j]=block[(j-s.perGroup+block.length)%block.length];
      };
      if(elapsed<=s.threshold){
        let probability=Math.floor(32767*elapsed/s.threshold);
        if(!s.reveal)probability=32767-probability;
        for(let count=0;count<s.frames;count+=s.perGroup){
          rotate();const brightness=this.commsBeamBiased(s.random,probability);
          for(let j=0;j<s.perGroup;j++){
            const ink=s.random()>probability?[65535,52428,0]:s.pen;
            s.palette[s.start+j]=ink.map(c=>Math.floor(c*brightness/32767));
          }
          updates.push(s.palette.flat());
        }
        return {result:1,updates};
      }
      if(s.pending>=0){
        for(let i=0;i<s.frames;i++){
          rotate();for(let j=0;j<s.perGroup;j++)s.palette[s.start+j]=s.reveal?s.pen.slice():[256,256,256];
          updates.push(s.palette.flat());
        }
        s.pending-=s.frames*s.perGroup;
        // The source returns60 here; its caller tests specifically for2.
        return {result:s.frames*s.perGroup,updates};
      }
      return {result:2,updates};
    }
    commsBeamCreate(width,height,message,fontId='103',seed=Math.floor(Math.random()*0x100000000),now=0) {
      const random=this.commsBorlandRandom(seed),font=this.data.fonts[fontId];
      const left=width<200?0:Math.trunc(Math.trunc((width-200)*60/100)/2);
      const top=height<40?0:Math.trunc(Math.trunc((height-40)*70/100)/2);
      let bounds=[left,top,width-left,height<40?height:height-Math.trunc(Math.trunc((height-40)*40/100)/2)];
      // These two multiplications are signed16-bit IMUL in the original.
      const jx=Math.max(4,Math.trunc((left*60<<16>>16)/100)),jy=Math.max(4,Math.trunc((top*60<<16>>16)/100));
      const dy=random()%(2*jy)-jy,dx=random()%(2*jx)-jx;
      bounds=bounds.map((v,i)=>v+(i%2?dy:dx));
      const extra=random()%8-4;bounds=bounds.map((v,i)=>v+(i%2?0:extra));
      const lines=this.commsTextWrap(message,fontId,bounds[2]-bounds[0]-font.space)
        .filter((_,i)=>bounds[1]+font.ascent+i*(font.ascent+font.descent+2)<=bounds[3]);
      bounds[3]=bounds[1]+Math.max(0,lines.length*(font.ascent+font.descent+2)-2);
      const s={bounds,width:bounds[2]-bounds[0],height:bounds[3]-bounds[1],fontId,font,random,lines,line:0,
        phase:0,main:0,start:0,interval:0,started:0,point:[0,font.ascent],beam:null,commands:[],doneAt:null};
      if(lines.length){
        s.commands.push(this.commsBeamLineCommand(s));s.point=s.commands[0].xy.slice();
        if(lines.length===1){this.commsBeamStart(s,now,1);s.start=now;s.phase=1;s.main=1;s.commands.push({kind:'cue',cue:1900});}
      }
      return s;
    }
    commsBeamLineCommand(s) {
      return {kind:'text',text:s.lines[s.line],xy:[Math.trunc(s.width/2)-Math.trunc(this.commsTextMeasure(s.lines[s.line],s.fontId)/2),
        s.font.ascent+s.line*(s.font.ascent+s.font.descent+2)],font:s.fontId,colour:[39321,39321,65535]};
    }
    commsBeamStart(s,now,reveal) {
      const palette=Array.from({length:240},(_,i)=>(this.data.palettes['3'][i]||[0,0,0]).map(v=>v*257));
      const state=this.commsBeamCoreCreate(s.width,s.height,s.random.seed,reveal,palette,s.bounds);
      state.clock=now;
      if(reveal){const next=state.random.seed;state.random=s.random;s.random.seed=next;}
      else state.random=s.random;
      s.beam=state;if(reveal){s.started=now;s.texturePixels=state.pixels;}
      return state;
    }
    commsBeamTick(s,now) {
      const commands=[],updates=[];
      if(s.phase===0){
        if(s.line+1<s.lines.length){s.line++;commands.push(this.commsBeamLineCommand(s));s.point=commands.at(-1).xy.slice();}
        if(s.lines.length&&s.line+1===s.lines.length){
          this.commsBeamStart(s,now,1);updates.push(s.beam.palette.flat());
          s.phase=1;s.main=1;s.start=now;s.interval=0;commands.push({kind:'cue',cue:1900});
        }
      }else{
        if(s.phase===1&&((now-s.start)>>>0)>=s.interval){
          s.start=now;s.interval=Math.trunc(s.interval*.5);
          const result=this.commsBeamCoreTick(s.beam,now);updates.push(...result.updates);
          if(result.result===2){s.interval=6000;s.phase=2;}
        }
        if(s.phase===2&&((now-s.start)>>>0)>=s.interval){
          this.commsBeamStart(s,now,0);updates.push(s.beam.palette.flat());
          s.phase=3;s.main=1;s.start=now;s.interval=3000;commands.push({kind:'cue',cue:1900});
        }
        // The source executes this removal update in the same callback that
        // starts it; reveal's first Time is on the following callback.
        if(s.phase===3){
          const result=this.commsBeamCoreTick(s.beam,now);updates.push(...result.updates);
          if(result.result===2){s.phase=4;s.main=0;}
        }
      }
      if(s.phase===4&&s.doneAt===null)s.doneAt=now;
      return {threadState:s.phase===4?0:1,commands,updates};
    }
    drawCommsBeam(g,s) {
      g.fillStyle='#000';g.fillRect(0,0,this.w,this.h);
      if(!s.beam||!s.width||!s.height)return;
      if(!s.paint){
        const mask=document.createElement('canvas');mask.width=s.width;mask.height=s.height;
        const context=mask.getContext('2d');context.imageSmoothingEnabled=false;
        for(let line=0;line<s.lines.length;line++){
          const event=this.commsBeamLineCommand({...s,line});event.colour=[65535,65535,65535];
          this.commsSubspacePaint(context,event);
        }
        const coverage=context.getImageData(0,0,s.width,s.height).data;
        const pixels=new Uint8Array(s.width*s.height),texture=new Uint8Array(s.width*8);
        // The original reuses its first eight procedural rows. Its separate
        // mono stencil is supplied by the source-qualified bitmap font mask.
        for(const [x,y,index]of s.texturePixels||s.beam.pixels)texture[(y-s.bounds[1])*s.width+x-s.bounds[0]]=index;
        for(let y=0;y<s.height;y++)for(let x=0;x<s.width;x++){
          const at=y*s.width+x;if(coverage[at*4+3])pixels[at]=texture[(y%8)*s.width+x];
        }
        const image=context.createImageData(s.width,s.height);
        s.paint={canvas:mask,context,pixels,image,words:new Uint32Array(image.data.buffer,image.data.byteOffset,pixels.length),
          little:new Uint8Array(new Uint32Array([1]).buffer)[0]===1};
      }
      const palette=s.beam.palette,colours=new Uint32Array(256),little=s.paint.little;
      colours.fill(little?0xff000000:255);
      for(let i=s.beam.start;i<s.beam.start+s.beam.count;i++){
        const rgb=palette[i],r=rgb[0]>>>8,green=rgb[1]>>>8,b=rgb[2]>>>8;
        colours[i+s.beam.offset]=little?(r|green<<8|b<<16|0xff000000)>>>0:(r<<24|green<<16|b<<8|255)>>>0;
      }
      for(let i=0;i<s.paint.pixels.length;i++){
        s.paint.words[i]=colours[s.paint.pixels[i]];
      }
      s.paint.context.putImageData(s.paint.image,0,0);
      g.drawImage(s.paint.canvas,s.bounds[0],s.bounds[1]);
    }
    commsBeam(g,dt) {
      const style=this.setting('style','Beam 24'),fontId=style==='Beam 10'?'101':'103';
      const selected=this.setting('message','Random'),custom=this.setting('custom-message','Live long and prosper.');
      const labels=['Out to Lunch','Gone...','Neutral Zone','Nomad','Spock','Herbert!','Destruct','Lower Shields'];
      const presets=this.data.strings['1701']||['Out to lunch.'],key=style+'\0'+selected+'\0'+custom;
      const width=Math.floor(this.w),height=Math.floor(this.h);let s=this.commsBeamScene;
      const cue=events=>{for(const event of events)if(event.kind==='cue')this.cue(event.cue);};
      const restart=()=>{
        const index=selected==='Random'?this.index%presets.length:Math.max(0,labels.indexOf(selected));
        s=this.commsBeamCreate(width,height,selected==='Custom'?custom:presets[index%presets.length],fontId);
        Object.assign(s,{layer:this.layer,key,clock:0,accum:0});this.commsBeamScene=s;
        window.AfterDarkAudio?.stopChannel?.('star-trek:'+this.mode);cue(s.commands);cue(this.commsBeamTick(s,0).commands);
      };
      if(!s||s.layer!==this.layer||s.key!==key||s.viewportWidth!==width||s.viewportHeight!==height){
        restart();s.viewportWidth=width;s.viewportHeight=height;
      }
      s.accum+=Math.max(0,Math.min(.25,dt||0));
      while(s.accum+1e-9>=.02){
        s.accum-=.02;s.clock+=20;cue(this.commsBeamTick(s,s.clock).commands);
        // COMMS9 constructor sets GetIdleTime to3000ms. Master3 restarts
        // strictly after it, in addition to the text's internal6000ms hold.
        if(s.doneAt!==null&&((s.clock-s.doneAt)>>>0)>3000){
          const pending=s.accum;this.index++;restart();s.accum=pending;s.viewportWidth=width;s.viewportHeight=height;
        }
      }
      this.drawCommsBeam(g,s);
    }
    commsDirectorStyle(random,control=0) {
      if(control)return control;
      const family=random()%100;
      if(family<40)return (random()>>4)%100<75?2:1;
      if(family<70)return (random()>>4)%100<75?6:5;
      return family<90?4:3;
    }
    commsDirectorMessage(random,control,custom,limit=2048) {
      if(!control)control=random()%9===0?9:random()%8+1;
      // Original profile decoding converts literal backslash-n after reading
      // its byte buffer. Keep the existing modern2048-byte storage extension.
      const text=control===9?this.commsAnsi(custom).split('\0')[0].slice(0,limit).replaceAll('\\n','\n'):
        this.commsAnsi(this.data.strings['1701'][control-1]);
      return {control,text};
    }
    commsDirectorCreate(width,height,styleControl,messageControl,custom,now) {
      now>>>=0;
      const random=this.commsBorlandRandom(now&65535),legacyChoice=(random()>>4)%6;
      const message=this.commsDirectorMessage(random,messageControl,custom);
      const style=this.commsDirectorStyle(random,styleControl),seed=random.seed;
      let state;
      if(style<3)state=this.commsSubspaceCreate(width,height,message.text,style===1?'101':'103',now,random);
      else if(style===3)state=this.commsKlingonCreate(width,height,message.text,now,seed);
      else if(style===4)state=this.commsHortaCreate(width,height,message.text,now,random);
      else state=this.commsBeamCreate(width,height,message.text,style===5?'101':'103',seed,now);
      return {width,height,style,message:message.text,messageControl:message.control,legacyChoice,state,createdAt:now,
        latched:0,latchedAt:0,idle:style===4?4000:style>4?3000:9000};
    }
    commsDirectorLatch(s,now,threadState) {
      now>>>=0;
      if(s.latched)return ((now-s.latchedAt)>>>0)>s.idle;
      if(threadState===0){s.latched=1;s.latchedAt=now;}
      return false;
    }
    commsDirectorTick(s,now,emit=()=>{}) {
      let threadState,updates=[];
      if(s.style<3)threadState=this.commsSubspaceTick(s.state,now,emit);
      else if(s.style===3)threadState=this.commsKlingonTick(s.state,now,emit);
      else if(s.style===4){this.commsHortaTick(s.state,now,emit);threadState=s.state.main===0?0:1;}
      else{
        const result=this.commsBeamTick(s.state,now);threadState=result.threadState;updates=result.updates;
        for(const event of result.commands)emit(event);
      }
      return {threadState,updates,restart:this.commsDirectorLatch(s,now,threadState)};
    }
    commsDirectorEpoch() {
      // Keep one fullDWORD clock for a run. Only the constructor seed is
      // truncated toWORD, as in COMMS3; subsequent time advances monotonically.
      return Date.now()>>>0;
    }
    commsSourceDirector(g,dt) {
      const source=this.data.commsSource.director;
      const style=this.setting('style','Random'),message=this.setting('message','Random');
      const custom=this.setting('custom-message','Live long and prosper.');
      const key=style+'\0'+message+'\0'+custom,width=Math.floor(this.w),height=Math.floor(this.h);
      let runtime=this.commsDirectorRuntime,page=runtime?.page;
      const alias=which=>which<3?'commsSubspaceScene':which===3?'commsKlingonScene':which===4?'commsHortaScene':'commsBeamScene';
      const emit=event=>{
        if(event.kind==='cue')this.cue(event.cue);
        else if(event.kind==='stop')window.AfterDarkAudio?.stopChannel?.('star-trek:'+this.mode);
        else if(page.style<3)this.commsSubspacePaint(page.context,event);
        else if(page.style===3)this.commsKlingonPaint(page.context,event);
      };
      const start=()=>{
        page=this.commsDirectorCreate(width,height,Math.max(0,source.styles.indexOf(style)),
          Math.max(0,source.messages.indexOf(message)),custom,runtime.clock);
        runtime.page=page;
        for(const name of ['commsSubspaceScene','commsKlingonScene','commsHortaScene','commsBeamScene'])this[name]=null;
        this[alias(page.style)]=page.state;
        if(page.style<4){
          const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
          const context=canvas.getContext('2d');context.imageSmoothingEnabled=false;
          context.fillStyle='#000';context.fillRect(0,0,width,height);page.context=context;page.state.canvas=canvas;
        }
        page.state.clock=0;page.state.layer=this.layer;
        window.AfterDarkAudio?.stopChannel?.('star-trek:'+this.mode);
        const initial=page.state.commands||[...(page.state.blank||[]),...(page.state.cue||[])];
        for(const event of initial)emit(event);
        this.commsDirectorTick(page,runtime.clock,emit);
      };
      if(!runtime||!page||runtime.layer!==this.layer||runtime.key!==key||runtime.width!==width||runtime.height!==height
          ||this[alias(page.style)]!==page.state){
        runtime={layer:this.layer,key,width,height,clock:this.commsDirectorEpoch(),accum:0,page:null};
        this.commsDirectorRuntime=runtime;start();
      }
      runtime.accum+=Math.max(0,Math.min(.25,dt||0))*1000;
      while(runtime.accum+1e-8>=20){
        runtime.accum-=20;runtime.clock=(runtime.clock+20)>>>0;
        const result=this.commsDirectorTick(page,runtime.clock,emit);
        page.state.clock=(runtime.clock-page.createdAt)>>>0;
        if(result.restart){this.index++;start();}
      }
      page.state.accum=runtime.accum;
      if(page.style<3)this.drawCommsSubspace(g,page.state);
      else if(page.style===3)this.drawCommsKlingon(g,page.state);
      else if(page.style===4)this.drawCommsHorta(g,page.state);
      else this.drawCommsBeam(g,page.state);
    }
    commsKlingonHash(message) {
      const table=this.data.commsSource.klingon.hashByByte;let hash=0,ordinal=0;
      // The pinned Win16 binary sign-extends before its ctype lookup, but
      // lowercase indexes an unsigned byte. The original-loop oracle covers
      // all256 inputs, including this historical non-ASCII behavior.
      for(const c of this.commsAnsi(message)){
        const byte=c.charCodeAt(0);if(!byte)break;const value=table[byte];
        if(value)hash=(hash+(value<<(ordinal++%4)))>>>0;
      }
      return hash;
    }
    commsKlingonCreate(width,height,message,now=0,seed=Math.floor(Math.random()*0x100000000)) {
      const random=this.commsBorlandRandom(seed),fontId='103',font=this.data.fonts[fontId];
      const left=Math.trunc(Math.trunc(Math.max(0,width-200)*60/100)/2),top=Math.trunc(Math.trunc(height*90/100)/2);
      let bounds=[left,top,width-left,height-Math.trunc(Math.trunc(height*20/100)/2)];
      const jx=Math.max(4,Math.trunc(left*20/100)),jy=Math.max(4,Math.trunc(top*20/100));
      const dy=random()%(2*jy)-jy,dx=random()%(2*jx)-jx;bounds=bounds.map((v,i)=>v+(i%2?dy:dx));
      const extra=random()%8-4;bounds=bounds.map((v,i)=>v+(i%2?0:extra));
      const headings=this.data.strings['1967'],heading=headings[random()%headings.length].slice(0,28);
      const lines=this.commsTextWrap(String(message),fontId,bounds[2]-bounds[0]-font.space)
        .filter((_,i)=>i===0||bounds[1]+font.ascent+i*(font.ascent+font.descent)<=bounds[3]);
      bounds[3]=bounds[1]+lines.length*(font.ascent+font.descent);
      const s={width,height,bounds,bodyBounds:bounds.slice(),fontId,lines,line:0,heading,random,start:now,alertWait:0,typingWait:0,
        headerPhase:0,doneAt:null,body:this.commsSlowCreate(fontId,[65280,48128,4352],50),head:this.commsSlowCreate('101',[65535,65535,65535],0),blank:[],cue:[]};
      const emit=e=>s.blank.push(e),source=this.data.commsSource.klingon;
      if(width>=350&&height>=250){
        const logo=[0,0,86,108],ldy=random()%Math.trunc(height*8/100),ldx=random()%Math.trunc(width*10/100);
        emit({kind:'copy',target:'canvas2',source:'canvas2',sourceRect:logo.slice(),destRect:logo.slice()});
        emit({kind:'copy',target:'screen',source:'canvas2',sourceRect:logo.slice(),destRect:logo.map((v,i)=>v+(i%2?ldy:ldx))});
      }
      {
        // COMMS6:1344 saves one rand WORD, temporarily srand(messageHash),
        // and finally srand(savedWord). It does not restore the old DWORD RNG.
        const saved=random();random.seed=this.commsKlingonHash(message)&65535;
        const maxWidth=35,glyphHeight=source.height;
        const maximum=Math.trunc((bounds[2]-bounds[0])/(maxWidth+2))*Math.trunc((bounds[3]-bounds[1])/(glyphHeight+5));
        const count=maximum>4?((random()>>4)%(maximum-4)+4):4;let gx=bounds[0],gy=bounds[1],space=1;
        for(let i=0;i<count;i++){
          let right;
          if(space||((random()>>4)%100)>=25){
            const which=(random()>>4)%10;right=gx+source.offsets[which+1]-source.offsets[which];
            emit({kind:'copy',target:'screen',source:'canvas1',sourceRect:[source.offsets[which],0,source.offsets[which+1],glyphHeight],destRect:[gx,gy,right,gy+glyphHeight]});space=0;
          }else{right=gx+maxWidth;space=1;}
          gx=right+2;if(gx+maxWidth>bounds[2]){gx=bounds[0];gy+=glyphHeight+5;}
        }
        random.seed=saved;
      }
      if(width>=250&&height>=250){
        let footerY=height-60+Math.trunc(height*8/100)-random()%Math.trunc(height*8/50);footerY=Math.max(footerY,bounds[3]+20);
        if(footerY>=height-10){footerY=height-10;const delta=footerY-20-bounds[3];s.bounds=bounds.map((v,i)=>v+(i%2?delta:0));}
        this.commsSlowCue(s.head,'INTERCEPTED KLINGON TRANSMISSON',Math.trunc(width/2),footerY,emit,true);
      }
      // Original Klingon Time returns0 and Done emits an empty string. The
      // real LineBreaker still advances input lines, including its one beep.
      s.body.main=0;s.body.x=s.body.y=0;
      if(lines.length===1)s.cue.push({kind:'text',text:'',xy:[0,0],font:fontId,colour:[65280,48128,4352]});
      return s;
    }
    commsKlingonTick(s,now,emit=()=>{}) {
      let threadState=0;
      if(s.line+1<s.lines.length){s.line++;threadState=1;
        if(s.line===s.lines.length-1)emit({kind:'text',text:'',xy:[0,0],font:'103',colour:[65280,48128,4352]});
      }
      if(s.width<250||s.height<250)s.headerPhase=1;
      else{
      const state=this.commsSlowTick(s.head,now,emit);
      if(state===0){
        if(!s.headerPhase){
          s.headerPhase=1;this.commsSlowCursor(s.head,false,emit);s.head.main=2;s.head.font='103';s.head.colour=[65280,0,0];
          s.head.flash=true;s.head.flashPeriod=1500;s.head.flashRatio=70;
          this.commsSlowCue(s.head,s.heading,s.bounds[2]-this.commsTextMeasure(s.heading,'103'),s.bounds[1]-35,emit);
        }else{this.commsSlowCursor(s.head,false,emit);s.head.main=2;}
      }
      }
      if(threadState===1&&((now-s.start)>>>0)>s.typingWait){
        s.start=now;const id=(s.random()>>4)&1?1100:1101;emit({kind:'cue',cue:id});s.typingWait=this.data.commsSource.subspace.cueMilliseconds[id];
      }
      if(threadState===0&&s.doneAt===null)s.doneAt=now;
      return threadState;
    }
    commsKlingonAtlas() {
      if(this.commsKlingonImages?.layer===this.layer)return this.commsKlingonImages;
      const source=this.data.commsSource.klingon,atlas=document.createElement('canvas');atlas.width=source.offsets.at(-1);atlas.height=source.height;
      const ctx=atlas.getContext('2d');ctx.imageSmoothingEnabled=false;
      source.sampling.forEach((glyph,i)=>glyph.y.forEach((sy,y)=>ctx.drawImage(this.images[glyph.glyph],0,sy,glyph.width,1,source.offsets[i],y,glyph.width,1)));
      const tint=(canvas,foreground,invert=false)=>{const g=canvas.getContext('2d'),pixels=g.getImageData(0,0,canvas.width,canvas.height);
        for(let i=0;i<pixels.data.length;i+=4){const rgb=(pixels.data[i]<128)!==invert?foreground:[0,0,0];pixels.data.set([...rgb,255],i);}g.putImageData(pixels,0,0);return canvas;};
      tint(atlas,[255,191,16]);const original=this.images['2600'],logo=document.createElement('canvas');logo.width=original.width;logo.height=original.height;logo.getContext('2d').drawImage(original,0,0);
      // Preserve the source's explicit mono NOT/copy. Native Win3.11 screen
      // BitBlt differs from this Canvas copy; see the scoped raster-gap proof.
      tint(logo,[136,119,144],true);return this.commsKlingonImages={layer:this.layer,atlas,logo};
    }
    commsKlingonPaint(g,event) {
      if(event.kind!=='copy')return this.commsSubspacePaint(g,event);
      if(event.target!=='screen')return;
      const source=event.source==='canvas1'?this.commsKlingonAtlas().atlas:this.commsKlingonAtlas().logo;
      const a=event.sourceRect,b=event.destRect;g.drawImage(source,a[0],a[1],a[2]-a[0],a[3]-a[1],b[0],b[1],b[2]-b[0],b[3]-b[1]);
    }
    drawCommsKlingon(g,s) {
      if(s.canvas)g.drawImage(s.canvas,0,0);
      else{g.fillStyle='#000';g.fillRect(0,0,s.width,s.height);for(const event of s.commands)this.commsKlingonPaint(g,event);}
    }
    commsKlingon(g,dt) {
      const selected=this.setting('message','Random'),custom=this.setting('custom-message','Live long and prosper.'),labels=['Out to Lunch','Gone...','Neutral Zone','Nomad','Spock','Herbert!','Destruct','Lower Shields'];
      const presets=this.data.strings['1701']||['Out to lunch.'],key=selected+'\0'+custom,width=Math.floor(this.w),height=Math.floor(this.h);let s=this.commsKlingonScene,ctx;
      const emit=event=>{if(event.kind==='cue')this.cue(event.cue);else this.commsKlingonPaint(ctx,event);};
      const start=()=>{
        const index=selected==='Random'?this.index%presets.length:Math.max(0,labels.indexOf(selected));
        s=this.commsKlingonCreate(width,height,selected==='Custom'?custom:presets[index%presets.length]);
        const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;ctx=canvas.getContext('2d');ctx.imageSmoothingEnabled=false;
        ctx.fillStyle='#000';ctx.fillRect(0,0,width,height);Object.assign(s,{canvas,layer:this.layer,key,clock:0,accum:0});this.commsKlingonScene=s;
        window.AfterDarkAudio?.stopChannel?.('star-trek:'+this.mode);for(const event of [...s.blank,...s.cue])emit(event);this.commsKlingonTick(s,0,emit);
      };
      if(!s||s.layer!==this.layer||s.width!==width||s.height!==height||s.key!==key)start();
      else{ctx=s.canvas.getContext('2d');s.accum+=Math.min(.25,Math.max(0,dt))*1000;
        while(s.accum>=20-1e-8){
          s.accum-=20;s.clock+=20;this.commsKlingonTick(s,s.clock,emit);
          if(s.doneAt!==null&&s.clock-s.doneAt>this.data.commsSource.subspace.idle){
            const remaining=s.accum;this.index++;start();s.accum=remaining;
          }
        }
      }
      this.drawCommsKlingon(g,s);
    }
    commsSubspaceArt() {
      if(this.commsSubspaceImages?.layer===this.layer)return this.commsSubspaceImages;
      const original=this.images['2605'],image=document.createElement('canvas');image.width=original.width;image.height=original.height;
      const ctx=image.getContext('2d');ctx.drawImage(original,0,0);const pixels=ctx.getImageData(0,0,image.width,image.height);
      const palette=new Map(this.data.commsSource.subspace.logoPalette.map(([a,b])=>[a.join(','),b]));
      for(let i=0;i<pixels.data.length;i+=4){const rgb=palette.get(Array.from(pixels.data.slice(i,i+3)).join(','));if(rgb){pixels.data[i]=rgb[0];pixels.data[i+1]=rgb[1];pixels.data[i+2]=rgb[2];}}
      ctx.putImageData(pixels,0,0);return this.commsSubspaceImages={layer:this.layer,logo:image};
    }
    commsSubspacePaint(g,event) {
      const source=this.data.commsSource.subspace,colour=source.inks[event.colour?.join(',')];
      if(event.kind==='fill'){g.fillStyle=colour;g.fillRect(event.rect[0],event.rect[1],event.rect[2]-event.rect[0],event.rect[3]-event.rect[1]);}
      else if(event.kind==='text'){
        const f=this.data.fonts[event.font];this.bitmapText(g,this.commsAnsi(event.text),event.xy[0],event.xy[1]-f.ascent,1e7,Number(event.font),colour);
      }else if(event.kind==='image'){
        const rect=event.rect;g.drawImage(this.commsSubspaceArt().logo,rect[0],rect[1],rect[2]-rect[0],rect[3]-rect[1]);
      }
    }
    drawCommsSubspace(g,s) {
      if(s.canvas)g.drawImage(s.canvas,0,0);
      else{g.fillStyle='#000';g.fillRect(0,0,s.width,s.height);for(const event of s.commands)this.commsSubspacePaint(g,event);}
    }
    commsSubspace(g,dt) {
      const selected=this.setting('message','Random'),custom=this.setting('custom-message','Live long and prosper.'),style=this.setting('style','Subspace 24');
      const presets=this.data.strings['1701']||['Out to lunch.'],labels=['Out to Lunch','Gone...','Neutral Zone','Nomad','Spock','Herbert!','Destruct','Lower Shields'];
      const key=style+'\0'+selected+'\0'+custom,width=Math.floor(this.w),height=Math.floor(this.h);let s=this.commsSubspaceScene,ctx;
      const emit=event=>{if(event.kind==='cue')this.cue(event.cue);else this.commsSubspacePaint(ctx,event);};
      const start=()=>{
        const index=selected==='Random'?this.index%presets.length:Math.max(0,labels.indexOf(selected));
        s=this.commsSubspaceCreate(width,height,selected==='Custom'?custom:presets[index%presets.length],style==='Subspace 10'?'101':'103');
        const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;ctx=canvas.getContext('2d');ctx.imageSmoothingEnabled=false;
        ctx.fillStyle='#000';ctx.fillRect(0,0,width,height);Object.assign(s,{canvas,layer:this.layer,key,clock:0,accum:0});this.commsSubspaceScene=s;
        window.AfterDarkAudio?.stopChannel?.('star-trek:'+this.mode);for(const event of [...s.blank,...s.cue])emit(event);this.commsSubspaceTick(s,0,emit);
      };
      if(!s||s.layer!==this.layer||s.key!==key||s.width!==width||s.height!==height)start();
      else if(s.doneAt!==null&&s.clock-s.doneAt>this.data.commsSource.subspace.idle){this.index++;start();}
      else{
        ctx=s.canvas.getContext('2d');s.accum+=clamp(dt,0,.25)*1000;
        while(s.accum>=20-1e-8){s.accum-=20;s.clock+=20;this.commsSubspaceTick(s,s.clock,emit);}
      }
      this.drawCommsSubspace(g,s);
    }
    commsHorta(g,dt) {
      const selected=this.setting('message','Random'),custom=this.setting('custom-message','Live long and prosper.');
      const labels=['Out to Lunch','Gone...','Neutral Zone','Nomad','Spock','Herbert!','Destruct','Lower Shields'];
      const presets=this.data.strings['1701']||['Out to lunch.'],key=selected+'\0'+custom,width=Math.floor(this.w),height=Math.floor(this.h);
      let s=this.commsHortaScene;
      const start=()=>{
        const index=selected==='Random'?this.index%presets.length:Math.max(0,labels.indexOf(selected));
        s=this.commsHortaCreate(width,height,selected==='Custom'?custom:presets[index%presets.length],0);
        Object.assign(s,{layer:this.layer,key,clock:0,accum:0});this.commsHortaScene=s;
        window.AfterDarkAudio?.stopChannel?.('star-trek:'+this.mode);this.commsHortaTick(s,0,emit);
      };
      const emit=event=>{if(event.kind==='cue')this.cue(event.cue);else if(event.kind==='stop')window.AfterDarkAudio?.stopChannel?.('star-trek:'+this.mode);};
      if(!s||s.layer!==this.layer||s.key!==key||s.width!==width||s.height!==height)start();
      else if(s.doneAt!==null&&s.clock-s.doneAt>this.data.commsSource.horta.idle){this.index++;start();}
      else{
        // Source deadlines are milliseconds, but callback-driven movement has
        // no universal historical refresh. A bounded20ms logical caller clock
        // preserves ordering independently of30/60/144Hz display refresh.
        s.accum+=clamp(dt,0,.25)*1000;
        while(s.accum>=20-1e-8){s.accum-=20;s.clock+=20;this.commsHortaTick(s,s.clock,emit);}
      }
      this.drawCommsHorta(g,s);
    }
    commsHortaAtlas() {
      if(this.commsHortaArt?.layer===this.layer)return this.commsHortaArt;
      const source=this.data.commsSource.horta,palette=new Map(source.actorPalette.map(([a,b])=>[a.join(','),b]));
      const create=(width,height)=>{const image=document.createElement('canvas');image.width=width;image.height=height;return image;};
      const bank=definition=>{
        const image=create(definition.offsets.at(-1),definition.height),g=image.getContext('2d');
        definition.frames.forEach((rid,i)=>g.drawImage(this.images[String(rid)],definition.offsets[i],0));
        const pixels=g.getImageData(0,0,image.width,image.height);
        for(let i=0;i<pixels.data.length;i+=4){if(!pixels.data[i+3])continue;const rgb=palette.get(Array.from(pixels.data.slice(i,i+3)).join(','));if(rgb)pixels.data.set(rgb,i);}
        g.putImageData(pixels,0,0);
        const flipped=create(image.width,image.height),fg=flipped.getContext('2d');fg.translate(image.width,0);fg.scale(-1,1);fg.drawImage(image,0,0);
        return [image,flipped];
      };
      const tile=create(20,21),tg=tile.getContext('2d');tg.drawImage(this.images[String(source.tile)],0,0);
      const pixels=tg.getImageData(0,0,20,21),ink=[136,119,144];
      // The original monochrome scratch copy maps black text to the selected
      // gray foreground and white bits to its black background. This rare
      // NO KILL tile's native raster remains a separate qualification limit.
      for(let i=0;i<pixels.data.length;i+=4)pixels.data.set(pixels.data[i]===0?ink:[0,0,0],i);
      tg.putImageData(pixels,0,0);
      return this.commsHortaArt={layer:this.layer,horta:bank(source.horta),redshirt:bank(source.redshirt),tile};
    }
    drawCommsHorta(g,s) {
      const source=this.data.commsSource.horta,art=this.commsHortaAtlas();g.fillStyle='#000';g.fillRect(0,0,s.width,s.height);
      for(const row of s.visible){
        g.save();if(row.clip){g.beginPath();g.rect(row.clip[0],row.clip[1],row.clip[2]-row.clip[0],row.clip[3]-row.clip[1]);g.clip();}
        const [x,y,right,bottom]=row.rect;g.fillStyle='#000';g.fillRect(x,y,right-x,bottom-y);
        if(row.glyph===null)g.drawImage(art.tile,x,y);
        else this.bitmapText(g,row.glyph,x,y,10000,104,source.ink);
        g.restore();
      }
      const paint=(actor,bank)=>{const [x,y,r,b]=actor.rect,[sx,sy,sr,sb]=actor.image;
        if(r<=0||x>=s.width||b<=0||y>=s.height)return;
        // Original mirrored strip rectangles can begin at-1. Preserve the
        // GDI source clipping and its destination offset explicitly; passing
        // that crop through Canvas leaves its handling backend-dependent.
        const image=bank[s.direction?0:1],left=Math.max(0,sx),top=Math.max(0,sy),right=Math.min(image.width,sr),bottom=Math.min(image.height,sb);
        if(sr<=sx||sb<=sy||r<=x||b<=y||right<=left||bottom<=top)return;
        const scaleX=(r-x)/(sr-sx),scaleY=(b-y)/(sb-sy);
        g.drawImage(image,left,top,right-left,bottom-top,x+(left-sx)*scaleX,y+(top-sy)*scaleY,(right-left)*scaleX,(bottom-top)*scaleY);
      };
      // Retain opaque black actor pixels when covering carved lettering.
      // Actual COMMS ctor list order is redshirt,Horta;47 paints in reverse.
      paint(s.horta,art.horta);paint(s.redshirt,art.redshirt);
    }
    commsHortaMeasure(text) {
      const font=this.data.fonts['104'],width=this.data.bitmaps[font.bitmap].w;
      return Array.from(String(text)).reduce((sum,char)=>{const i=char.charCodeAt(0)-font.first;
        return sum+(font.offsets[i]===undefined?font.space:(font.offsets[i+1]??width)-font.offsets[i]);},0);
    }
    commsHortaWrap(text,bounds) {
      const font=this.data.fonts['104'],height=font.ascent+font.descent+this.data.commsSource.horta.lineSpacing;
      return this.commsTextWrap(text,'104',bounds[2]-bounds[0]-font.space)
        .filter((_,i)=>i===0||bounds[1]+font.ascent+i*height<=bounds[3]);
    }
    commsHortaCreate(width,height,message,now=0,random=()=>Math.floor(Math.random()*32768)) {
      const tx=Math.trunc,left=width<200?0:tx(tx((width-200)*60/100)/2),top=height<20?0:tx(tx((height-20)*80/100)/2);
      const bottom=height<20?height:height-tx(tx((height-20)*40/100)/2);
      const jx=Math.max(4,tx(((left*40)<<16>>16)/100)),jy=Math.max(4,tx(((top*40)<<16>>16)/100));
      let bounds=[left,top,width-left,bottom];const dy=random()%(2*jy)-jy,dx=random()%(2*jx)-jx;
      bounds=bounds.map((n,i)=>n+(i%2?dy:dx));const extra=random()%8-4;bounds=bounds.map((n,i)=>n+(i%2?0:extra));
      const source=this.data.commsSource.horta;
      const s={width,height,bounds,random,lines:this.commsHortaWrap(String(message),bounds),line:0,visible:[],pending:null,doneAt:null,
        main:1,char:0,x:0,y:0,direction:1,gag:0,gagStarted:0,soundActive:0,special:0,patch:0,phase:0,hortaFrame:0,redshirtFrame:0,
        step:source.step,originalStep:source.step,hortaInterval:source.interval,redshirtInterval:source.interval,
        hortaLast:now,redshirtLast:now,soundLast:0,soundWait:0,lead:0,lag:0,velocity:0,position:0,
        horta:{image:[0,0,50,24],mask:[0,0,50,24],rect:[-50,0,0,24]},
        redshirt:{image:[0,0,29,33],mask:[0,0,29,33],rect:[-29,24,0,57]}};
      const sprite=(actor,id)=>({id,rect:actor.rect.slice(),next:actor.rect.slice(),size:[actor.rect[2]-actor.rect[0],actor.rect[3]-actor.rect[1]],
        resize:0,image:1,move:0,selected:0,hidden:1,restore:1,saved:true});
      s.background={maximum:[62,36],pending:1,restore:1,sprites:[sprite(s.redshirt,'redshirt'),sprite(s.horta,'horta')]};
      if(s.lines.length)this.commsHortaCue(s,now);else{s.main=2;s.doneAt=now;}
      return s;
    }
    commsHortaCue(s,now) {
      const font=this.data.fonts['104'];s.text=s.lines[s.line];s.main=1;s.char=s.direction?0:s.text.length-1;
      s.x=s.bounds[0]+(s.direction?0:this.commsHortaMeasure(s.text));s.y=s.bounds[1]+font.ascent+s.line*(font.ascent+font.descent+this.data.commsSource.horta.lineSpacing);
      s.gag=Number((s.random()>>4)%100<50);s.phase=0;s.hortaLast=s.redshirtLast=now;s.gagStarted=0;
      const width=s.horta.rect[2]-s.horta.rect[0],height=s.horta.rect[3]-s.horta.rect[1],x=s.direction?-width:s.width;
      s.horta.rect=[x,s.y-height,x+width,s.y];s.soundLast=0;s.soundActive=0;s.special=0;
      this.tholianBackgroundSprite(s.background,1,'moveTo',s.horta.rect);this.commsHortaValidate(s);
      // LineBreaker36 cues the final line, then calls virtual Done. Horta's
      // override5:2403 marks its final-line encounter before base Done.
      if(s.line===s.lines.length-1)s.special=1;
    }
    commsHortaTime(s,now,emit=()=>{},drawChar=()=>this.commsHortaGlyph(s,emit)) {
      const move=(r,x,y)=>r.map((n,i)=>n+(i%2?y:x)),intersect=(a,b)=>a[0]<b[2]&&a[2]>b[0]&&a[1]<b[3]&&a[3]>b[1];
      const source=this.data.commsSource.horta,random=s.random;
      const frame=(actor,index,bank,reverse,redshirt=false)=>{
        const offsets=bank.offsets;let left=offsets[index],right=offsets[index+1];
        if(reverse){[left,right]=[offsets.at(-1)-right-1,offsets.at(-1)-left-1];if(redshirt&&index===2){left++;right++;}}
        actor.image=[left,0,right,bank.height];actor.mask=actor.image.slice();actor.rect[2]=actor.rect[0]+right-left;
      };
      if(s.gag&&!s.gagStarted){
        s.gagStarted=1;const lead=s.special?100:random()%50+50,lag=s.special?33:random()%50+50;
        s.lead=(lead*65536)>>>0;s.lag=(lag*65536)>>>0;s.velocity=Math.trunc(s.width*s.step*65536/(s.width+lead-lag))>>>0;
        s.horta.rect=move(s.horta.rect,s.direction?-lead:lead,0);
        const w=s.redshirt.rect[2]-s.redshirt.rect[0],h=s.redshirt.rect[3]-s.redshirt.rect[1],x=s.direction?-w:s.width;
        s.redshirt.rect=[x,s.y-h,x+w,s.y];s.position=(x*65536)>>>0;
      }
      if(s.phase===4)return;
      if(s.gag&&((now-s.redshirtLast)>>>0)>s.redshirtInterval){
        s.redshirtLast=now;s.redshirtFrame=(s.redshirtFrame+1)%4;frame(s.redshirt,s.redshirtFrame,source.redshirt,!s.direction,true);
        s.position=(s.position+(s.direction?s.velocity:-s.velocity))>>>0;
        s.redshirt.rect=move(s.redshirt.rect,(s.position>>16)-s.redshirt.rect[0],0);
      }
      if(((now-s.hortaLast)>>>0)>s.hortaInterval){
        s.hortaLast=now;s.hortaFrame=(s.hortaFrame+1)%3;frame(s.horta,s.hortaFrame,source.horta,!s.direction);
        s.horta.rect=move(s.horta.rect,s.direction?s.step:-s.step,0);
        const r=s.horta.rect,center=r[0]+Math.trunc((r[2]-r[0])/2);
        if(s.phase<=2){
          if(s.phase===0)s.phase=1;
          if(s.direction?s.x<center+3:s.x>center-7){s.patch=0;drawChar();if(s.phase===1){s.phase=2;s.soundWait=0;}}
          if(s.main!==1){s.soundWait=0;s.phase=3;s.main=1;}
        }else if(s.phase===3){
          if(s.special&&!intersect(r,[70,0,s.width-70,s.height])){s.patch=1;s.x=center+(s.direction?-9:-12);s.y=r[1];if((random()>>4)%100<4)drawChar();}
          if(!intersect(r,[0,0,s.width,s.height])){
            s.phase=4;s.direction=1-s.direction;s.main=0;
            for(let i=1;i<=4;i++)emit({kind:'flip',canvas:'canvas'+i,rect:i<=2?[0,0,144,24]:[0,0,89,33],flags:[1,0]});
          }
        }
      }
    }
    commsHortaGlyph(s,emit=()=>{}) {
      const font=this.data.fonts['104'];emit({kind:'fill',colour:[0,0,0],rect:[-1000,-1000,1000,1000]});let rect,glyph;
      if(s.patch){
        emit({kind:'copy',target:'canvas6',source:'canvas5',sourceRect:[0,0,20,21],destRect:[0,0,20,21]});emit({kind:'cue',cue:1700});
        rect=[s.x,s.y,s.x+20,s.y+21];s.special=0;glyph=null;
      }else{
        glyph=s.text[s.char]||'\0';const width=this.commsHortaMeasure(glyph);
        emit({kind:'text',text:glyph,xy:[0,font.ascent],font:'104',colour:[34816,30464,36864]});
        rect=s.direction?[s.x,s.y-font.ascent,s.x+width,s.y+font.descent]:[s.x-width,s.y-font.ascent,s.x,s.y+font.descent];s.x+=s.direction?width:-width;
      }
      const dy=(s.random()>>4)%2-1,dx=(s.random()>>4)%3-1;
      s.pending={glyph,rect:rect.map((n,i)=>n+(i%2?dy:dx))};
      s.char=(s.char+(s.direction?1:-1))&65535;if(s.direction?s.char>=s.text.length:(s.char&32768)!==0)s.main=0;
    }
    commsHortaTick(s,now,emit=()=>{}) {
      const previous={horta:{image:s.horta.image.slice(),rect:s.horta.rect.slice()},redshirt:{image:s.redshirt.image.slice(),rect:s.redshirt.rect.slice()}};
      if(s.lines.length){
        this.commsHortaTime(s,now,emit);
        for(const [index,name]of ['redshirt','horta'].entries()){
          const actor=s[name],old=previous[name];
          if(actor.image.some((value,i)=>value!==old.image[i])){
            this.tholianBackgroundSprite(s.background,index,'imageRect',actor.image);
            this.tholianBackgroundSprite(s.background,index,'maskRect',actor.mask);
          }
          if(actor.rect.some((value,i)=>value!==old.rect[i]))this.tholianBackgroundSprite(s.background,index,'moveTo',actor.rect);
        }
        this.commsHortaValidate(s);
      }
      if(s.pending?.clip){
        const rect=s.pending.rect;emit({kind:'copy',target:'screen',source:'canvas6',sourceRect:[0,0,rect[2]-rect[0],rect[3]-rect[1]],destRect:rect});
        s.visible.push(s.pending);s.pending=null;
      }
      if(s.main===0&&s.line+1<s.lines.length){s.line++;this.commsHortaCue(s,now);}
      if(s.main===0&&s.doneAt===null)s.doneAt=now;
      if(s.phase===4)return;
      if((s.phase===0||s.phase===1)&&!s.soundActive){s.soundLast=now;s.soundActive=1;s.soundWait=0;}
      if(((now-s.soundLast)>>>0)>s.soundWait){
        emit({kind:'stop'});s.soundLast=now;
        if(s.phase===2){emit({kind:'cue',cue:1700});s.soundWait=Math.trunc(this.data.commsSource.horta.cueMilliseconds['1700']*((s.random()>>4)%121+20)/100);}
      }
    }
    commsHortaValidate(s) {
      let clip=null;
      this.tholianBackgroundValidate(s.background,event=>{
        if(event.kind==='background')clip=event.rect;
        // COMMS8 clears its pending flag at this original slot16 call, before
        // AdvanceFrame.47:0ae2 copies only this invalid rectangle to screen.
        if(event.kind==='sprite'&&event.slot===16&&event.id==='horta'&&s.pending&&!s.pending.clip)s.pending.clip=clip.slice();
      });
    }
    firstCommsCursor(text,x,y,width,id) {
      const font=this.data.fonts?.[String(id)],image=font&&this.images[font.bitmap];
      if(!image)return {x,y};let px=x,py=y;
      for(const char of String(text)){const i=char.charCodeAt(0)-font.first,off=font.offsets[i],w=off===undefined?font.space:(font.offsets[i+1]??image.width)-off;
        if(char==='\n' || px+w>x+width){px=x;py+=image.height+7;if(char==='\n')continue;}px+=w;}
      return {x:px,y:py};
    }
    bitmapText(g,text,x,y,width,id,colour) {
      const font=this.data.fonts?.[String(id)],image=font&&this.images[font.bitmap];
      if(!image){this.wrap(g,text,x,y,width,20,8,colour);return;}
      const key=font.bitmap+colour;
      if(!this.tints[key]){
        const c=document.createElement('canvas');c.width=image.width;c.height=image.height;
        const ctx=c.getContext('2d');ctx.drawImage(image,0,0);ctx.globalCompositeOperation='source-in';ctx.fillStyle=colour;ctx.fillRect(0,0,c.width,c.height);this.tints[key]=c;
      }
      let px=x,py=y;
      for(const char of String(text)){
        const n=char.charCodeAt(0)-font.first,offset=font.offsets[n];
        const w=offset===undefined?font.space:(font.offsets[n+1]??image.width)-offset;
        if(char==='\n' || px+w>x+width){px=x;py+=image.height+7;if(char==='\n')continue;}
        if(py+image.height>this.h)break;
        if(offset!==undefined)g.drawImage(this.tints[key],offset,0,w,image.height,px,py,w,image.height);
        px+=w;
      }
    }
    firstExamResultCue(outcome,draw=Math.random) {
      // FINAL.AD 3:4191-4227 selects slots from the original result state,
      // independently of the two question-idle beeps (slots 11 and 12).
      const random=()=>Math.floor(draw()*32768);
      if(outcome==='CORRECT')return random()&7?1000:[1202,1308][random()%2];
      if(outcome==='WRONG')return random()&7?1001:[1501,1505,1507,1504][random()%4];
      return random()&3?1003:1106;
    }
    firstExamSoundLength(id) {
      return window.AfterDarkAudio?.catalog?.().find(cue=>String(cue.id)===String(id))?.duration||0;
    }
    firstExamLimit() {
      const raw=this.setting('timer','20 Seconds');
      return /^\d{1,3}$/.test(String(raw))?clamp((Number(raw)>>2)+5,5,30):Number.parseFloat(raw)||20;
    }
    firstExamUpdate() {
      const state=this.exam,now=this.t;
      if(state.phase==='intro'){
        if(!state.cue){state.cue=true;this.cue(1002);}
        if(now-state.at>Math.max(3.5759,this.firstExamSoundLength(1002)))this.resetQuestion();
      } else if(state.phase==='typing'){
        const lines=[this.q[0],...this.answers.map((text,i)=>(i+1)+'. '+text)];
        // XSlowTextThread(20,500). Answers use a zero character delay,
        // which still emits one character per callback rather than all text.
        if(now-state.lastChar>=(state.line===0?.020:0)){
          state.lastChar=now;state.chars++;
          if(state.chars>lines[state.line].length){state.line++;state.chars=0;}
          if(state.line===5){state.phase=this.answer>=0?'selected':'answering';state.at=now;this.questionTime=0;}
        }
      } else if(state.phase==='answering'){
        this.questionTime=now-state.at;
        const limit=this.firstExamLimit();
        if(this.questionTime>=limit){
          this.answer=this.interactive?-1:this.flag('show-answer',true)?this.answers.indexOf(this.q[1]):-1;
          state.phase='selected';state.at=now;
        }
      } else if(state.phase==='selected' && now-state.at>3){
        if(!this.interactive){this.resetQuestion();return;}
        this.outcome=this.answer<0?'TIME UP':this.answers[this.answer]===this.q[1]?'CORRECT':'WRONG';
        if(this.outcome==='CORRECT')this.score++;
        state.resultCue=this.firstExamResultCue(this.outcome);this.cue(state.resultCue);
        state.phase='verdict';state.at=now;state.zoom=0;this.examVerdict=null;
      } else if(state.phase==='verdict'){
        state.zoom=Math.min(6,state.zoom+1);
        // 3:33a1 waits for the chosen sound's duration, then another500ms.
        if(now-state.at>Math.max(.666,this.firstExamSoundLength(state.resultCue)+.5))this.resetQuestion();
      }
    }
    firstExamLamps(g) {
      const state=this.exam,atlas=this.images.indicators,data=this.data.console?.indicators;
      if(!atlas || !data)return;
      state.lamps ||= Array(20).fill(false);
      if(this.t-(state.lampAt??-1)>.5){
        state.lampAt=this.t;
        // FINAL 3:7295 traverses the two columns in opposite directions,
        // turns the previous lamp off and the next one on. Never random hues.
        let row=Math.floor(Math.random()*10),col=Math.floor(Math.random()*2);
        for(let i=0;i<5;i++){
          state.lamps[col*10+row]=false;
          if(col===0){if(row===0)col=1;else row--;}
          else if(row===9)col=0;else row++;
          state.lamps[col*10+row]=true;
        }
      }
      data.lamps.forEach((lamp,n)=>{
        const [x,y,w,h]=lamp.rect;
        const on=n<20?state.lamps[n]:state.phase==='selected'&&this.answer===n-20&&Math.floor((this.t-state.at)*2)%2===0;
        g.drawImage(atlas,on?49:0,lamp.atlasY,w,h,x,y,w,h);
      });
    }
    firstExamText(g,text,visible,x,y,width,colour='#ffffff') {
      // Layout the full text first. Revealing a prefix must never reflow a
      // word which the original line-breaking thread has already positioned.
      const rows=[];let line='',offset=0;
      for(const word of text.split(/\s+/)){
        const candidate=line+(line?' ':'')+word;
        if(line&&this.technicalMeasure(candidate,13,true)>width){rows.push({line,offset});offset+=line.length+1;line=word;}
        else line=candidate;
      }
      rows.push({line,offset});
      for(let n=0;n<rows.length;n++){
        const row=rows[n],shown=row.line.slice(0,Math.max(0,visible-row.offset));
        if(shown)this.technicalText(g,shown,x,y+n*13,13,colour,'left',true);
      }
    }
    firstExamVerdict(g) {
      if(!this.examVerdict){
        const canvas=document.createElement('canvas');canvas.width=84;canvas.height=12;
        const ctx=canvas.getContext('2d');ctx.fillStyle='#000';ctx.fillRect(0,0,84,12);
        this.technicalText(ctx,this.outcome,42,0,13,this.outcome==='CORRECT'?'#ffff00':this.outcome==='WRONG'?'#ff0000':'#ffffff','center',true);
        this.examVerdict=canvas;
      }
      // Original offscreen RECT(0,0,84,12), then Inset(-width>>3,
      // -height>>3) each draw until the next width exceeds the display.
      let w=84,h=12;for(let n=0;n<this.exam.zoom;n++){w+=2*(w>>3);h+=2*(h>>3);}
      g.drawImage(this.examVerdict,Math.floor(321-w/2),Math.floor(218-h/2),w,h);
    }
    final_exam(g,dt) {
      if(!this.q)return;
      this.firstExamUpdate();
      const state=this.exam,textOnly=this.flag('text-only');
      const fit=Math.min(this.w/640,this.h/480);
      g.save();g.translate((this.w-640*fit)/2,(this.h-480*fit)/2);g.scale(fit,fit);
      if(!textOnly){
        const hardware=this.interactive&&this.images['console-exam']||this.images.console;
        if(hardware)g.drawImage(hardware,0,0,640,480);
        this.firstExamLamps(g);
        if(this.interactive && this.images['exam-gauge']){
          const tick=['answering','selected'].includes(state.phase)?clamp(Math.floor(this.questionTime/this.firstExamLimit()*16),0,16):0;
          g.drawImage(this.images['exam-gauge'],tick*66,0,66,66,56,70,66,66);
        }
      }
      const key=String(window.AfterDarkInteraction?.keyName||'Num Lock').toUpperCase();
      const hint=this.interactive?'EXAM IN PROGRESS':window.AfterDarkInteraction?.available===false?'CANNOT BEGIN IN PASSWORD MODE':'PRESS '+key+' TO BEGIN EXAM';
      this.technicalText(g,hint,321,346,9,'#ffffff','center');
      if(state.phase==='intro'){
        const intro=this.images['exam-intro'];if(intro)g.drawImage(intro,175,76);
      } else if(state.phase==='instructions'){
        const strings=this.data.strings['1500'];
        this.technicalText(g,strings[0]+' '+strings[1]+' '+strings[2],321,88,13,'#ff0000','center',true);
        this.technicalText(g,strings[9],321,106,13,'#ffffff','center',true);
        let remaining=Math.floor((this.t-state.at)/.020);
        [strings[10],strings[11],strings[12].replace('NUM LOCK',key)].forEach((text,i)=>{
          this.firstExamText(g,text,remaining,188,145+i*69,274);remaining-=text.length;
        });
      } else if(state.phase==='verdict'){
        this.firstExamVerdict(g);
      } else {
        const tx=textOnly?45:182,ty=textOnly?41:82,tw=textOnly?550:300;
        this.firstExamText(g,this.q[0],state.phase==='typing'&&state.line===0?state.chars:Infinity,tx,ty,tw);
        for(let i=0;i<this.answers.length;i++){
          if(state.phase==='typing'&&state.line<i+1)continue;
          if(state.phase==='selected' && (i!==this.answer||Math.floor((this.t-state.at)*2)%2))continue;
          const text=(i+1)+'. '+this.answers[i];
          this.firstExamText(g,text,state.phase==='typing'&&state.line===i+1?state.chars:Infinity,tx,(textOnly?120:165)+i*49,tw);
        }
      }
      g.restore();
    }
    firstConsoleLamp(g,x,y,r,colour) {
      for(const [scale,c] of [[1.18,'#716a61'],[1.07,'#252321'],[.97,'#92877a'],[.87,colour]]){g.fillStyle=c;g.beginPath();g.arc(x,y,r*scale,0,Math.PI*2);g.fill();}
      g.fillStyle='#b4ada2';g.fillRect(x-r*.45,y-r*.55,Math.max(2,r*.3),Math.max(1,r*.1));
    }
    firstTechnicalWrap(g,text,x,y,width,size,maxLines,colour) {
      let line='',row=0;
      for(const word of String(text).split(/\s+/)){const candidate=line+(line?' ':'')+word;
        if(line && this.technicalMeasure(candidate,size,true)>width){this.technicalText(g,line,x,y+row*size,size,colour,'left',true);line=word;if(++row>=maxLines)return;}
        else line=candidate;
      }
      if(row<maxLines)this.technicalText(g,line,x,y+row*size,size,colour,'left',true);
    }
    panelsCreate(seed=(Math.random()*65536)>>>0,bounds=[0,0,Math.trunc(this.w),Math.trunc(this.h)]) {
      const state={seed:seed&65535,order:[0,1,2,3,4,5,6,7],cursor:0,display:0,redraw:0,deadline:0,current:null,actor:null,point:null,bounds};
      for(let i=0;i<8;i++){const j=this.panelsRandom(state)%8;[state.order[i],state.order[j]]=[state.order[j],state.order[i]];}
      return state;
    }
    panelsRandom(state) {state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;return(state.seed>>>16)&32767;}
    panelsPlace(state,index) {
      const [w,h]=this.data.panelsDirectorSource.sizes[index],b=state.bounds;
      let x=Math.trunc((b[0]+b[2]-w)/2),y=Math.trunc((b[1]+b[3]-h)/2);
      //10:0f93 uses CenterXRect first, then a positive random offset in
      //each half-gap. Oversized axes remain centered and consume no RNG.
      if(b[0]<x)x+=this.panelsRandom(state)%(x-b[0]);
      if(b[1]<y)y+=this.panelsRandom(state)%(y-b[1]);
      return [x,y];
    }
    panelsNext(state,now,choice,redraw,callbacks) {
      if(state.current!==null){callbacks.destroy?.(state.current,state.actor);callbacks.blank?.();}
      state.display=choice;if(choice===0)state.cursor=(state.cursor+1)%8;
      const index=choice===0?state.order[state.cursor]:choice-1;state.current=index;callbacks.construct?.(index);
      state.point=this.panelsPlace(state,index);
      //Original constructors consume no rand words. Placement precedes
      //Init, whose real per-instrument draws continue this same stream.
      state.actor=callbacks.initialize(index,state.seed,now,state.point);
      if(!Number.isInteger(state.actor?.seed))throw Error('Original panel initializer must return its RNG state');
      state.seed=state.actor.seed>>>0;state.redraw=redraw;
      state.deadline=now+1000*this.data.panelsDirectorSource.redrawSeconds[Math.floor(redraw/5)];
    }
    panelsTick(state,now,choice,redraw,caps=false,callbacks=null) {
      callbacks=callbacks||this.panelsCallbacks||(this.panelsCallbacks={
        initialize:(index,seed,time)=>this.panelsInitializeInstrument(index,seed,time),
        tick:(index,actor,time)=>this.panelsTickInstrument(index,actor,time)});
      if(state.current===null||state.display!==choice||(choice===0&&caps))this.panelsNext(state,now,choice,redraw,callbacks);
      if(state.redraw!==redraw){state.redraw=redraw;state.deadline=now+1000*this.data.panelsDirectorSource.redrawSeconds[Math.floor(redraw/5)];}
      //Control-change initialization is followed by Time on this callback;
      //timer-expiry initialization is not. This order is literal10:0959.
      if(now<state.deadline){state.actor.seed=state.seed;callbacks.tick(state.current,state.actor,now);state.seed=state.actor.seed>>>0;}
      else this.panelsNext(state,now,choice,redraw,callbacks);
    }
    panelsInitializeInstrument(index,seed,now) {
      let state;
      if(index===0){const date=new Date();state=this.clockCreate(date.getHours(),date.getMinutes(),date.getSeconds(),now,seed);}
      else if(index===1)state=this.coolantCreate(now,seed);
      else if(index===2)state=this.engineeringCreate(now,seed);
      else if(index===3)state=this.foodCreate(now,seed);
      else if(index===4)state=this.intercomCreate(now,seed);
      else if(index===5)state=this.m5Create(now,seed);
      else if(index===6)state={position:10,velocity:10,next:0,soundNext:0,seed};
      else state=this.spocksPanelCreate(now,seed);
      this[['clockState','coolantState','engineeringState','foodState','intercomState','m5State','shuttleState','spocksPanelState'][index]]=state;
      return state;
    }
    panelsTickInstrument(index,state,now) {
      this[['clockTick','coolantTick','engineeringTick','foodTick','intercomTick','m5Tick','shuttleTick','spocksPanelTick'][index]](state,now);
    }
    panelsRedrawValue(value) {
      if(/^\d+$/.test(String(value)))return clamp(Number(value),0,100);
      const time=seconds(value,15),table=this.data.panelsDirectorSource.redrawSeconds;
      const index=table.findIndex(n=>n===time);return index<0?5:index*5;
    }
    ship_panels(g,dt) {
      if(!this.data.panelsDirectorSource)return;
      const names=['Chronometer','Coolant Temp.','Eng. Panel','Food Disp.','Intercom','M-5 Computer','Shuttle Panel',"Spock's Screen"];
      const value=this.setting('display','Random'),choice=/^\d+$/.test(String(value))?clamp(Number(value),0,8):Math.max(0,names.indexOf(value)+1);
      const redraw=this.panelsRedrawValue(this.setting('redraw-every','15 sec.')),now=Math.floor(this.t*1000);
      const bounds=[0,0,Math.trunc(this.w),Math.trunc(this.h)];
      let state=this.panelsDirector;
      if(!state||state.bounds.some((n,i)=>n!==bounds[i]))state=this.panelsDirector=this.panelsCreate(undefined,bounds);
      const pollCaps=state.current!==null&&state.display===0&&choice===0;
      this.panelsTick(state,now,choice,redraw,pollCaps&&Boolean(this.panelsAdvance));
      if(pollCaps)this.panelsAdvance=false;
      g.save();g.translate(state.point[0],state.point[1]);
      const actor=state.actor,index=state.current;
      if(index===0)this.drawClock(g,actor);
      else if(index===1)this.drawCoolant(g,actor);
      else if(index===2)this.drawEngineering(g,actor);
      else if(index===3)this.drawFood(g,actor);
      else if(index===4)this.drawIntercom(g,actor);
      else if(index===5)this.drawM5(g,actor);
      else if(index===7)this.drawSpocksPanel(g,actor);
      else {
        this.draw(g,'shuttle',150,150);
        g.save();g.beginPath();g.rect(95,50,105,200);g.clip();this.shuttleRay(g,actor.position);g.restore();
      }
      g.restore();
    }
    engineeringPut(state,kind,rect,color) {
      const source=this.data.engineeringSource;
      const lookup=this.engineeringCells||(this.engineeringCells=new Map(source.cells.map((cell,index)=>[cell.kind+':'+cell.rect.join(','),index])));
      const index=lookup.get(kind+':'+rect.join(','));
      if(index===undefined)throw Error('Unknown original Engineering primitive');
      if(state.cells[index]!==color){state.cells[index]=color;state.revision++;}
    }
    engineeringCreate(now=0,seed=(Math.random()*4294967296)>>>0,asyncCapable=true,observe=null) {
      const source=this.data.engineeringSource;
      const state={seed,next:now+50,soundNext:0,row:3,phase:0,strip:[144,150,240,156],stripActive:false,
        quotes:[0,1,2,3,4,5,6],quoteIndex:0,asyncCapable,cells:source.cells.map(cell=>cell.initial),revision:0};
      const random=()=>{state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      const emit=(pc,kind,rect,color)=>{this.engineeringPut(state,kind,rect,color);observe?.(pc,kind,rect,color);};
      for(let row=0;row<9;row++)for(let col=0;col<2;col++){
        const choice=random()%18,color=choice>13?14:choice===13?9:choice>8?11:12;
        emit(0x17c7,'fillRect',[277-row*10,134+col*4,285-row*10,137+col*4],color);
      }
      for(let row=0;row<16;row++)for(let col=0;col<3;col++){
        const color=[9,11,14,1,2][random()%30]??12;
        emit(0x1aaa,'fillEllipse',[404+col*15,83+row*8,409+col*15,88+row*8],color);
      }
      let inherited;
      for(let col=0;col<3;col++)for(let row=0;row<3;row++){
        const color=9+5*(random()%2),x=214+col*25+row*10,y=215+row*10-Number(col===2&&row===2);
        emit(0x228b,'fillRect',[x,y,x+2,y+2],color);inherited=color;
      }
      //No SetPenColor follows the ninth dot: three fixed beacons inherit
      //that initial color, independently of subsequent dot updates.
      for(const [pc,x,y]of[[0x22dd,244,244],[0x230f,269,244],[0x2349,289,215]])emit(pc,'fillEllipse',[x,y,x+2,y+2],inherited);
      for(let i=0;i<7;i++){const j=random()%7;[state.quotes[i],state.quotes[j]]=[state.quotes[j],state.quotes[i]];}
      return state;
    }
    engineeringTick(state,now,observe=null) {
      if(now<state.next)return;
      state.next=now+50;
      const random=()=>{state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      const emit=(pc,kind,rect,color)=>{this.engineeringPut(state,kind,rect,color);observe?.(pc,kind,rect,color);};
      let row=random()%6+2,col=random()%2,color=random()%12;
      color=color===6?11:color===7?9:color>7?14:12;
      emit(0x2677,'fillRect',[277-row*10,134+col*4,285-row*10,137+col*4],color);
      for(const [pc,rect,chance,normal]of[[0x26ff,[65,115,73,119],2,9],[0x2789,[242,96,250,100],30,1],
        [0x2813,[242,103,250,107],50,9],[0x289d,[286,103,294,107],20,1],[0x2927,[398,35,406,39],20,1],
        [0x29b3,[325,173,333,177],50,14],[0x2a3f,[270,257,278,261],40,1]])emit(pc,'fillRect',rect,random()%chance?normal:3);
      row=random()%16;col=random()%3;color=[9,11,14,1,2][random()%25]??12;
      emit(0x2b54,'fillEllipse',[404+col*15,83+row*8,409+col*15,88+row*8],color);
      if(state.row>2){state.row=random()%100;state.phase=15;}
      else {
        const p=state.phase,x=404+(state.row%3)*15,y=83+p*8;
        if(p>-1)emit(0x2c3b,'fillEllipse',[x,y,x+5,y+5],9);
        if(p!==15&&p>-2)emit(0x2cfd,'fillEllipse',[x,y+8,x+5,y+13],14);
        if(p<14&&p>-3)emit(0x2dc3,'fillEllipse',[x,y+16,x+5,y+21],14);
        if(p<13)emit(0x2e7b,'fillEllipse',[x,y+24,x+5,y+29],12);
        if(--state.phase===-4)state.row=3;
      }
      for(const [pc,rect,chance,normal]of[[0x2f21,[292,63,296,67],40,9],[0x2fab,[337,25,341,29],10,2],
        [0x3037,[327,253,331,257],10,14]])emit(pc,'fillEllipse',rect,random()%chance?normal:3);
      col=random()%3;row=random()%3;color=9+5*(random()%2);
      const x=214+col*25+row*10,y=215+row*10-Number(col===2&&row===2);
      emit(0x3150,'fillRect',[x,y,x+2,y+2],color);
      col=random()%40+4;
      if(col<13){color=[14,11,9,14][random()%10]??0;emit(0x3224,'fillRect',[167+col*9,115,174+col*9,118],color);}
      if(state.stripActive){
        state.strip[0]--;state.strip[2]--;if(state.strip[0]===132){state.strip[0]+=12;state.strip[2]+=12;state.stripActive=false;}
        state.revision++;observe?.(0x32ff,'sprite',state.strip.slice(),-1);
      }else if(random()%30===0)state.stripActive=true;
      if(now<=state.soundNext)return;
      let cue;
      if(random()%4){if(!state.asyncCapable)return;cue=1913;}
      else if(random()%2){cue=[1400,1401,1402,1403,1404,1204,1305][state.quotes[state.quoteIndex]];state.quoteIndex=(state.quoteIndex+1)%7;}
      else cue=1002;
      state.soundNext=now+this.data.engineeringSource.cueMilliseconds[cue];
      const pause=random()%3000;state.soundNext+=state.asyncCapable?0:pause;
      if(this.flag('sound',true))this.cue(cue);
    }
    paintEngineering(g,state) {
      const source=this.data.engineeringSource;g.drawImage(this.images[source.body],-1,-1);
      source.cells.forEach((cell,index)=>{
        g.fillStyle=source.palette[state.cells[index]];
        const [left,top]=cell.rect;
        if(cell.kind==='fillRect')g.fillRect(left,top,cell.rect[2]-left,cell.rect[3]-top);
        else for(const [x,y,width]of cell.spans)g.fillRect(left+x,top+y,width,1);
      });
      for(const [left,top,right,bottom]of source.clip){
        for(let x=left;x<right;){
          const color=at=>{const sx=at-state.strip[0];return sx>=0&&sx<96?source.strip[sx]:12;};
          const value=color(x),start=x;while(++x<right&&color(x)===value){}
          g.fillStyle=source.palette[value];g.fillRect(start,top,x-start,bottom-top);
        }
      }
    }
    drawEngineering(g,state) {
      const source=this.data.engineeringSource,body=this.images[source.body];if(!body)return;
      if(!state.layer||state.painted!==state.revision||state.bodyImage!==body){
        const layer=state.layer||(state.layer=document.createElement('canvas'));layer.width=471;layer.height=311;
        const context=layer.getContext('2d');context.imageSmoothingEnabled=false;context.translate(1,1);this.paintEngineering(context,state);
        state.painted=state.revision;state.bodyImage=body;
      }
      g.drawImage(state.layer,-1,-1);
    }
    spocksPanelCreate(now=0,seed=(Math.random()*4294967296)>>>0,paletteMode=true,asyncCapable=true) {
      const state={seed,next:now,soundNext:0,voiceNext:0,phase:0,direction:1,quotes:[0,1,2],quoteIndex:0,
        lamps:Array(21).fill(0),drawPhase:paletteMode?0:-1,paletteMode,asyncCapable};
      const random=()=>{state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      //12 initializes red, yellow, green groups in drawing order, not the
      //pointer-table order subsequently sampled by the lamp controller.
      for(const lamp of [0,3,4,5,6,7,8,9,10,1,11,12,13,14,15,16,2,17,18,19,20])state.lamps[lamp]=random()%2;
      for(let i=0;i<3;i++){const j=random()%3;[state.quotes[i],state.quotes[j]]=[state.quotes[j],state.quotes[i]];}
      return state;
    }
    spocksPanelTick(state,now) {
      if(now<state.next)return;
      state.next=now+(state.paletteMode?50:64);state.drawPhase=state.phase;
      const random=()=>{state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      //The original changes four palette entries; polygon vertices stay
      //fixed. Four prequalified raster banks emulate that local palette.
      if(random()%100===0)state.direction=-state.direction;
      state.phase=(state.phase+state.direction+4)%4;
      const lamp=random()%21;state.lamps[lamp]=Number(!state.lamps[lamp]);
      if(now<=state.soundNext)return;
      let cue,voice=false;
      if(random()%5)cue=1107+random()%2;
      else {
        if(now<=state.voiceNext)return;
        cue=[1500,1501,1308][state.quotes[state.quoteIndex]];state.quoteIndex=(state.quoteIndex+1)%3;voice=true;
      }
      const length=this.data.spocksScreenSource.cueMilliseconds[cue];
      if(voice)state.voiceNext=now+length+random()%7000+3000;
      state.soundNext=now+length+random()%1000;
      const pause=random()%3000;state.soundNext+=state.asyncCapable?0:pause;
      if(this.flag('sound',true))this.cue(cue);
    }
    drawSpocksPanel(g,state) {
      const source=this.data.spocksScreenSource;
      g.drawImage(this.images[source.body],-1,-1);
      if(state.drawPhase>=0)g.drawImage(this.images[source.phases[state.drawPhase]],38,28);
      source.lamps.forEach((lamp,index)=>{
        for(const [key,color] of state.lamps[index]?[['rect',lamp.edge],['inner',lamp.bright]]:[['rect',lamp.off]]){
          const [left,top,right,bottom]=lamp[key];g.fillStyle=color;g.fillRect(left,top,right-left,bottom-top);
        }
      });
    }
    foodCreate(now=0,seed=(Math.random()*4294967296)>>>0) {
      const state={next:now,soundNext:0,seed,rect:[0,150,40,182],doors:[[39,26,156,91],[184,26,301,91],[329,26,446,91]],
        phase:0,pulse:0,lit:0,velocity:-4,frame:0,contents:[null,null,null],lamps:Array(12).fill(0),shadowEnd:0};
      state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;
      state.rect[0]=121+145*(((state.seed>>>16)&32767)%3);state.rect[2]=state.rect[0]+40;return state;
    }
    foodParts(first,second) {
      const widths=[0,75,16,31,32],lefts=[0,0,75,91,122];let total=widths[first]+widths[second];
      if(total+15>=117){second=0;total=widths[first];}
      const parts=[{source:[lefts[first],0,widths[first],51],x:Math.trunc((117-total)/(second?3:2)),y:13}];
      if(second){
        // The source evaluates its binary64 0.6 constant in x87 precision,
        // then truncates; multiples of five stay just below the integer.
        const x=Math.ceil(3*(117-total)/5)-1+widths[first];
        parts.push({source:[lefts[second],0,widths[second],51],x,y:13});
      }
      return parts;
    }
    foodTick(state,now) {
      if(now<state.next)return;
      const random=()=>{state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      const offset=(r,x,y)=>{r[0]+=x;r[1]+=y;r[2]+=x;r[3]+=y;};
      const slot=Math.trunc((state.rect[0]-121)/145),door=state.doors[slot];let interval=20;
      switch(state.phase){
        case 0:offset(state.rect,0,-2);if(state.rect[1]<=117)state.phase++;interval=3;break;
        case 1:
          state.shadowEnd=Math.max(state.shadowEnd,120-state.rect[1]);
          offset(state.rect,0,-2);if(state.rect[1]<=99)state.phase++;interval=3;break;
        case 2:
          state.frame++;if(state.frame===1){state.rect[1]=98;state.rect[3]=130;}
          if(state.frame===4)state.phase++;interval=200;break;
        case 3:
          state.lit=Number(!state.lit);state.lamps[slot*4+state.pulse]=state.lit;
          state.pulse+=Number(!state.lit);
          if(state.pulse===4){
            state.phase++;
            // Background.Validate invokes the original DoorSprite callback
            // once here, consuming its two food-selection random words.
            state.contents[slot]=[1+random()%4,random()%5];
            if(now>state.soundNext){this.cue(1905);state.soundNext=now+this.data.foodSource.cueMilliseconds[1905];}
          }
          interval=100;break;
        case 4:
          interval=3;
          if(door[1]===-34){
            state.velocity=0;
            // Original7:20d2 busy-waits for the current sample. Yield while
            // holding the same image so the browser and lock remain responsive.
            if(now<state.soundNext){state.next=state.soundNext;return;}
          }
          if(state.velocity===0)interval=50;
          if(state.velocity===0&&random()%150===0){
            state.velocity=4;
            if(now>state.soundNext){this.cue(1905);state.soundNext=now+this.data.foodSource.cueMilliseconds[1905];}
          }
          offset(door,0,state.velocity);state.lit=Number(!state.lit);state.lamps[slot*4+3]=state.lit;
          if(door[1]===26)state.phase++;break;
        case 5:state.pulse=0;state.lit=0;state.lamps[slot*4+3]=0;state.velocity=-4;state.phase++;break;
        case 6:
          state.frame--;if(state.frame===0){state.rect[1]=98;state.rect[3]=130;state.phase++;}
          interval=200;break;
        case 7:
          state.shadowEnd=Math.min(state.shadowEnd,117-state.rect[1]);
          offset(state.rect,0,2);if(state.rect[1]>=117)state.phase++;interval=3;break;
        case 8:offset(state.rect,0,2);if(state.rect[1]>=200)state.phase++;interval=3;break;
        case 9:
          state.phase=0;state.rect=[121+145*(random()%3),200,0,232];state.rect[2]=state.rect[0]+40;break;
      }
      state.next=now+interval;
    }
    drawFood(g,state) {
      const source=this.data.foodSource;
      g.drawImage(this.images[source.body],-1,-1);
      for(let slot=0;slot<3;slot++){
        const x=39+145*slot,top=state.doors[slot][1];
        g.save();g.beginPath();g.rect(x,26,117,64);g.clip();
        g.fillStyle='#cf6700';g.fillRect(x,26,117,64);
        if(state.contents[slot])for(const part of this.foodParts(...state.contents[slot])){
          const [sx,sy,w,h]=part.source;g.drawImage(this.images[source.props],sx,sy,w,h,x+part.x,26+part.y,w,h);
        }
        g.fillStyle='#989867';g.fillRect(x,top,117,64);g.fillStyle='#474747';g.fillRect(x,top+64,117,1);g.restore();
      }
      for(let i=0;i<12;i++)g.drawImage(this.images[source.lamps[state.lamps[i]]],44+145*Math.floor(i/4)+12*(i%4),98);
      g.save();g.beginPath();g.rect(35,92,415,108);g.clip();
      g.drawImage(this.images[source.buttons[state.frame]],state.rect[0],state.rect[1]);
      if(state.frame===0&&state.shadowEnd>2){g.fillStyle='#575757';g.fillRect(state.rect[0]+30,state.rect[1]+2,2,state.shadowEnd-2);}
      g.restore();
    }
    coolantCreate(now=0,seed=(Math.random()*4294967296)>>>0,asyncCapable=true) {
      const state={asyncCapable,next:now,soundNext:0,seed,positions:[],velocities:[],lamps:[]};
      const random=()=>{state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      for(let i=0;i<4;i++){state.velocities.push(random()%2);state.positions.push(51+random()%20);}
      for(let i=0;i<4;i++)state.lamps.push(random()%2);
      return state;
    }
    coolantTick(state,now) {
      if(now<state.next)return;
      state.next=now+50;let alarm=false;
      const random=()=>{state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      for(let i=0;i<4;i++){
        const p=state.positions[i];let v=state.velocities[i];
        if(random()%5===0){v=random()%6-1;if(v>1)v=Number(p<61)-Number(p>61);state.velocities[i]=v;}
        if(p+v>0&&p+v<144)state.positions[i]=(p+v)&255;
        if(state.positions[i]<39||state.positions[i]>83)alarm=true;
        if(random()%15===0){const lamp=random()%4;state.lamps[lamp]=Number(!state.lamps[lamp]);}
      }
      if(now<=state.soundNext)return;
      const cue=alarm?1906:1108+2*(random()%2);
      let next=now+this.data.coolantSource.cueMilliseconds[cue];
      if(!alarm)next+=random()%2000;
      // The original always consumes this random word, including when an
      // asynchronous sound device suppresses its additional pause.
      const pause=random()%3000;
      state.soundNext=next+(state.asyncCapable?0:pause);this.cue(cue);
    }
    drawCoolant(g,state) {
      const source=this.data.coolantSource;
      g.drawImage(this.images[source.body],0,0);
      for(let row=0;row<4;row++){
        const y=source.barRows[row],end=89+state.positions[row];
        for(let i=0;i<7;i++){
          const left=85+22*i;g.fillStyle='#ffffff';g.fillRect(left,y,21,20);
          if(end>left){g.fillStyle=source.orange;g.fillRect(left,y,Math.min(left+21,end)-left,20);}
        }
      }
      for(let i=0;i<4;i++){
        const x=33+63*i;g.fillStyle=source.lampDark[i];g.fillRect(x,255,45,18);
        if(state.lamps[i]){g.fillStyle=source.lampBright[i];g.fillRect(x+2,257,41,14);}
      }
    }
    m5Create(now=0,seed=(Math.random()*4294967296)>>>0,asyncCapable=true) {
      const state={next:now,soundNext:0,seed,lights:[],flip:[0,0],blue:0,asyncCapable};
      // Each original PANELS9 indicator constructor consumes one rand()%2.
      for(let i=0;i<33;i++)state.lights.push(this.m5Random(state)%2);
      return state;
    }
    m5Random(state) {
      state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;return(state.seed>>>16)&32767;
    }
    m5Tick(state,now) {
      // PANELS13:28f8..2cc8: at most one update, including a late callback.
      if(now<state.next)return;
      state.next=now+50;const random=()=>this.m5Random(state);
      for(let i=0;i<2;i++){const index=random()%33;state.lights[index]^=1;}
      if(random()%8===0){
        // Call arguments are pushed vertical then horizontal. AD_MOD21:090c
        // forwards the first formal flag to BitFlipHoriz, second to BitFlipVert.
        const vertical=random()%2,horizontal=random()%2;
        state.flip[0]^=horizontal;state.flip[1]^=vertical;
      }
      state.blue=Number(random()%2===0);
      if(now>state.soundNext){
        const cue=random()%10===0?1110:1100+random()%2;
        const pause=random()%3000; // consumed even for an asynchronous device
        state.soundNext=now+this.data.m5Source.cueMilliseconds[cue]+pause*Number(!state.asyncCapable);
        this.cue(cue);
      }
    }
    drawM5(g,state) {
      const source=this.data.m5Source;
      g.drawImage(this.images[source.body],0,0);
      g.drawImage(this.images[source.sphereBanks[state.flip.join('')+state.blue]],...source.sphereRect.slice(0,2));
      source.lights.forEach((light,index)=>{
        if(!state.lights[index])return;
        const [left,top,right,bottom]=light.rect;g.fillStyle=light.colour;g.fillRect(left,top,right-left,bottom-top);
      });
    }
    intercomCreate(now=0,seed=(Math.random()*4294967296)>>>0) {
      const state={next:now,soundNext:0,seed,switch:1,quoteIndex:0,quotes:[1,2,3,4,5,6]};
      const random=()=>{state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      // Original8:0c65 shuffles all six voices by swapping each with rand()%6.
      for(let i=0;i<6;i++){const j=random()%6;[state.quotes[i],state.quotes[j]]=[state.quotes[j],state.quotes[i]];}
      state.soundNext=now+this.data.intercomSource.cueMilliseconds[1910]+random()%3000;
      this.cue(1910);return state;
    }
    intercomTick(state,now) {
      if(now<state.next)return;
      state.next=now+100;
      const random=()=>{state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      if(random()%3===0)state.switch=Number(!state.switch);
      if(now<=state.soundNext)return;
      let cue;
      if(random()%3){cue=1300+state.quotes[state.quoteIndex++];state.quoteIndex%=6;}
      else cue=random()%2?1106:1910;
      state.soundNext=now+this.data.intercomSource.cueMilliseconds[cue]+random()%5000+3000;
      this.cue(cue);
    }
    drawIntercom(g,state) {
      const source=this.data.intercomSource;
      g.drawImage(this.images[source.body],0,0);
      g.drawImage(this.images[source.switches[state.switch]],170,165);
    }
    shuttleTick(state,now) {
      if(now<state.next)return;
      state.next=now+10;
      const random=()=>{state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      if(random()%15===0){
        if(Math.abs(state.velocity)===10)state.velocity=Math.trunc(state.velocity/-5);
        else {
          state.velocity*=-5;
          if(now>state.soundNext){
            const cue=random()%2?1104:1108;
            state.soundNext=now+this.data.shuttleSource.cueMilliseconds[cue]+random()%5000;
            this.cue(cue);
          }
        }
      }
      const next=state.position+state.velocity;
      if(next>=84||next<=1)state.velocity=-state.velocity;
      state.position=(state.position+state.velocity)&255;
    }
    shuttleRay(g,position) {
      // Native GDI's steep, three-wide pen stamps a3x4 footprint. A browser
      // stroke antialiases it; integer stamps reproduce the observed pixels.
      g.fillStyle='#659800';
      let x=95+position,y=50;const dx=195-x,dy=-200;let error=dx+dy;
      while(x!==195||y!==250){
        g.fillRect(x-1,y-1,3,4);const twice=2*error;
        if(twice>=dy){error+=dy;x++;}
        if(twice<=dx){error+=dx;y++;}
      }
    }
    clockCreate(hour,minute,second,now=0,seed=(Math.random()*4294967296)>>>0) {
      const h=hour%12;
      const tops=[80-14*(second%10),80-14*Math.floor(second/10),80-14*(minute%10),80-14*Math.floor(minute/10),
        80-14*h,80-14*Number(h===0||h>=10),0];
      return {last:now>>>0,soundNext:0,seed,moving:[1,0,0,0,0,0,0],targets:[tops[0]-14,0,0,0,0,0,0],
        tops,wraps:this.data.clockSource.wraps.slice(),lamps:this.data.clockSource.initialLamps.slice()};
    }
    clockTick(state,now) {
      now>>>=0;
      const random=()=>{state.seed=(Math.imul(state.seed,0x15a4e35)+1)>>>0;return(state.seed>>>16)&32767;};
      for(const [side,chance] of [[0,10],[1,3]])if(random()%chance===0)state.lamps[side]=random()%3===0?2:1;
      // Original signed-byte step and integer carry clock, including its
      // fractional remainder. Each wheel moves only when its predecessor carries.
      let step=Math.floor((Math.imul(14,(now-state.last)>>>0)>>>0)/1000)&255;
      if(step>=128)step-=256;
      step=Math.min(step,10);state.last=(state.last+Math.trunc(step*1000/14))>>>0;
      for(let i=0;i<6;i++){
        if(!state.moving[i])continue;
        state.tops[i]-=step;
        if(state.tops[i]<=state.targets[i]){
          state.tops[i]=state.targets[i];if(i===0)state.targets[0]=state.tops[0]-14;
          if(now>state.soundNext){state.soundNext=(now+this.data.clockSource.cueMilliseconds)>>>0;this.cue(1103);}
        }
        if(state.tops[i]===state.targets[i])state.moving[i]=0;
        if(state.tops[i]===state.wraps[i]){state.tops[i]+=80-state.wraps[i];if(i===0)state.targets[0]=state.tops[0]-14;}
        if(i!==4&&state.tops[i]<=state.wraps[i]+13&&!state.moving[i+1]){
          state.moving[i+1]=1;state.targets[i+1]=state.tops[i+1]-14;
        }
        if(i===4&&!state.moving[5]&&((state.tops[4]>69&&state.tops[4]<=79)||
            (state.tops[4]>state.wraps[4]+31&&state.tops[4]<=state.wraps[4]+41))){
          state.moving[5]=1;state.targets[5]=state.tops[5]-14;
        }
      }
    }
    drawClock(g,state) {
      const source=this.data.clockSource;
      g.drawImage(this.images[source.body],0,0);
      g.save();g.beginPath();g.rect(90,80,280,18);g.clip();
      for(let i=0;i<6;i++)g.drawImage(this.images[source.wheels[i]],source.x[i],state.tops[i]);
      g.restore();
      for(let i=0;i<2;i++)g.drawImage(this.images[source.lamps[state.lamps[i]]],...source.lampPositions[i]);
    }
    panel(g,label,x,y,w,h) {
      g.fillStyle='#173047';g.fillRect(x,y,w,h);g.fillStyle='#d79555';g.fillRect(x,y,w,25);g.fillStyle='#050b11';g.fillRect(x+10,y+35,w-20,h-45);
      this.text(g,label.toUpperCase(),x+13,y+5,15,'#080c13');
    }
    sickbay(g,dt) {
      if(!this.data.monitorLayout)return;
      const key=this.w+':'+this.h,now=Math.floor(this.t*1000);
      if(this.sickbayScene?.key!==key||this.sickbayScene?.layer!==this.layer){
        const bottom=Number(this.sickbayRandom(2)>0),compact=this.h<390;
        this.sickbayScene={key,layer:this.layer,bottom,jitter:this.sickbayRandom(bottom&&!compact?10:6),history:Array(10).fill(0),quoteHistory:Array(4).fill(0),
          control:{main:3,phase:7,treatment:0,pulsePreset:0,respirationEnabled:0,pulseInterval:0,respirationInterval:0,pulseNext:now,respirationNext:now,phaseNext:now+6000,caseNext:now-1,treatmentNext:0},
          pulseUntil:0,respirationUntil:0,voiceUntil:0,secondVoiceUntil:0,layoutUntil:now+18000000,textClock:{last:Array(4).fill(now)}};
      }
      const scene=this.sickbayScene,layout=this.sickbayLayout(scene.bottom,scene.jitter);
      if(now>scene.layoutUntil){delete this.sickbayScene;return this.sickbay(g,0);}
      const control=scene.control;
      if(control.phase>=7&&now>control.caseNext){
        scene.profile=this.sickbayChooseProfile(scene.history);scene.textAt=now;
        const record=this.data.medicalProfiles[String(scene.profile)];
        scene.quotes=[this.firstSickbayQuote(record,scene.quoteHistory),this.firstSickbayQuote(record,scene.quoteHistory)];
        Object.assign(control,{phase:1,main:3,phaseNext:now-1,starting:true,returned:false});
      }
      const profile=this.data.medicalProfiles[String(scene.profile)]||this.data.medicalProfiles['100'];
      for(const [id,x,y] of layout.images){const meta=this.data.bitmaps[id];this.draw(g,id,x+meta.w/2,y+meta.h/2);}
      scene.gauges??=layout.images.filter(([id])=>id>=1011&&id<=1016).sort((a,b)=>a[0]-b[0]).map(([id,x,y],i)=>({
        x:x+this.data.bitmaps[id].w+(layout.compact?2:10),min:y+10,max:y+this.data.bitmaps[id].h-15,
        pos:Math.trunc((y+10+y+this.data.bitmaps[id].h-15)/2),velocity:0,temperature:i===0,next:this.t,top:y,target:y+236,spring:3,damping:2}));
      const previousMain=control.main,oldPulseNext=control.pulseNext,oldRespirationNext=control.respirationNext;
      control.quoteEvent=null;
      for(const [i,target,spring,damping] of this.firstSickbayControl(control,now,profile))Object.assign(scene.gauges[i],{target:scene.gauges[i].top+target,spring,damping});
      if(control.quoteEvent!==null){
        const cue=scene.quotes?.[control.quoteEvent];
        if(cue&&this.flag('mccoy-s-quotes',true)&&this.flag('sound',true)){
          const duration=window.AfterDarkAudio?.catalog().find(item=>item.id===String(cue))?.duration;
          if(duration){this.cue(cue);scene.voiceUntil=now+Math.ceil(duration*1000);if(control.quoteEvent===1)scene.secondVoiceUntil=scene.voiceUntil;}
        }
      }
      if(previousMain===1){
        if(control.pulseInterval&&now>control.pulseNext){control.pulseNext=now+control.pulseInterval;scene.pulseUntil=now+this.firstSickbayBeep(scene,now);}
        if(control.respirationEnabled&&now>control.respirationNext){control.respirationNext=now+control.respirationInterval;scene.respirationUntil=now+2000;}
      }else if(previousMain===2){
        if(control.pulseNext!==oldPulseNext)scene.pulseUntil=now+this.firstSickbayBeep(scene,now);
        if(control.respirationNext!==oldRespirationNext)scene.respirationUntil=now+2000;
      }
      for(const gauge of scene.gauges){
        for(let n=0;this.t>gauge.next&&n<1000;n++){this.sickbayGaugeStep(gauge);gauge.next+=.1;}
        this.draw(g,1005,gauge.x+9,gauge.pos+9.5);
      }
      for(let i=0;i<2;i++){
        const [x,y]=layout.lamps[i],on=i?control.respirationEnabled&&now<scene.respirationUntil:control.pulseInterval&&now<scene.pulseUntil;
        this.draw(g,on?1007:1006,x+21,y+21);
      }
      if(this.flag('diagnostic-text',true))this.sickbayDiagnostics(g,profile,layout,now,scene);
    }
    firstSickbayQuote(profile,history,draw=count=>this.sickbayRandom(count)) {
      // Original3:6d93 samples the flattened two final pattern rows, looks
      // through segment7's exact table, and rejects the previous four IDs.
      const table=[1,-1,0,2,-1,3,-1,-1,4,5,-1,6],weights=profile.pattern.slice(4).flat();
      for(let n=0;n<10;n++){
        const index=table[weights[Math.min(9,draw(9))]];
        if(index>0&&!history.includes(index)){history.shift();history.push(index);return 1200+index;}
      }
      return null;
    }
    firstSickbayBeep(scene,now) {
      const cue=window.AfterDarkAudio?.catalog().find(item=>item.id==='1904'),duration=Math.ceil((cue?.duration||.1)*1000);
      if(cue&&now>scene.voiceUntil&&now>scene.secondVoiceUntil&&this.flag('sound',true))this.cue(1904);
      return duration;
    }
    sickbayLayout(bottom=0,jitter=0) {
      // Constructor3:0454..0679 clamps/centers the monitor;3:146e..23ef
      // lays out original-sized art. Compact mode changes spacing and font.
      const width=clamp(Math.round(this.w),512,640),height=clamp(Math.round(this.h),342,480);
      const compact=height<390||width<600,style=this.data.monitorLayout[height<390?'compact':'regular'];
      const free=Math.max(0,height-263-(compact?70:96)-15),pad=Math.trunc(free*2/5);
      const ox=Math.trunc((this.w-width)/2),oy=Math.trunc((this.h-height)/2),left=ox+Math.trunc((width-style.panelWidth)/2);
      const top=oy+(bottom?height-263-(height<390?6:7)-pad+jitter:pad+jitter);
      const images=style.images.map(([id,x,y])=>[id,left+x,top+y]),lamps=style.lamps.map(([x,y])=>[left+x,top+y]);
      const textTop=bottom?oy+pad+(compact?0:10):top+265+Math.trunc(free/5);
      return {compact,font:compact?'100':'101',images,lamps,left,textTop,textRight:left+(height<390?462:512),
        textBottom:bottom?top+(compact?-2:-15):oy+height};
    }
    sickbayChooseProfile(history) {
      // Source3:6d12 rejects the ten previous zero-based profile choices,
      // tries at most ten times, and falls back to choice zero.
      for(let attempt=0;attempt<10;attempt++){
        // Original inclusive32767 scaling can produce22 for the maximum
        // raw word. Guard the absent128 profile rather than load missing art.
        const choice=Math.min(21,this.sickbayRandom(22));
        if(!history.includes(choice)){history.shift();history.push(choice);return choice+106;}
      }
      return 106;
    }
    sickbayRandom(count,draw=Math.random) {
      // SICKBAY3:0013..006e: scaled Borland rand, not modulo selection.
      return Math.trunc(Math.floor(draw()*32768)*count/32767);
    }
    sickbayGaugeStep(gauge) {
      let change=Math.trunc((gauge.target-gauge.pos)/gauge.spring)-Math.trunc(gauge.velocity/gauge.damping);
      if(gauge.temperature&&change>=-1&&change<=1)change=0;
      else if(!gauge.temperature&&change===0)change=1;
      gauge.velocity+=change;gauge.pos=clamp(gauge.pos+gauge.velocity,gauge.min,gauge.max);
    }
    firstSickbayInterval(selector,respiration=false) {
      return respiration?([0,6000,4000,3000,2000,1500][selector]??3000):([0,1500,1200,1090,1000,923,857,800,775][selector]??1000);
    }
    firstSickbayGaugeValue(profile,index,column) {
      // Treatment increments the same column for pulse and respiration. At
      // column5 the original contiguous rows spill into the next row; the
      // final row reaches the following mode word (3:38b2..39ea).
      return [...profile.gauges.flat(),profile.mode][index*5+column];
    }
    firstSickbayControl(state,now,profile,draw=count=>this.sickbayRandom(count)) {
      const commands=[],configure=(record,column,divisors,indices=[0,1,2,3,4,5])=>{
        for(const i of indices)commands.push([i,this.firstSickbayGaugeValue(record,i,column),...divisors[i]]);
      };
      if(state.main===1){state.main=3;return commands;}
      if(state.main===2){
        if(now<=state.treatmentNext)return commands;
        state.treatmentNext=now+1000;
        const step=state.treatment;let column=step;
        if(step<4){
          if(now>state.pulseNext){state.pulseNext=now+Math.trunc(profile.selectors[column]/60)*1000;column++;}
          // Source3:3747/3abb/3e7d/4247 tests nonzero, including a negative
          // difference. Preserve this independently executed original quirk.
          if(now!==state.respirationNext&&state.respirationEnabled){
            state.respirationInterval=this.firstSickbayInterval(profile.selectors[5+column],true);
            state.respirationEnabled=Number(state.respirationInterval!==0);
            state.respirationNext=now+state.respirationInterval;column++;
          }
        }
        configure(profile,column,[[20,15],[4,3],[10,6],[20,15],[20,15],[20,15]]);
        state.quoteEvent=profile.mode===step+1?0:null;
        if(step===4){state.main=3;state.caseNext=now+10000;state.returned=true;}
        else state.treatment=step+1;
        return commands;
      }
      state.main=1;
      if(state.phase===4){
        state.treatment=0;state.main=2;
        configure(profile,0,[[0,0],[7,5],[6,4],[15,3],[8,5],[6,5]],[1,2,3,4,5]);
        state.caseNext=now+10000;state.treatmentNext=now+1000;state.phase++;
        return commands;
      }
      if(now<=state.phaseNext&&state.phase!==5)return commands;
      if(state.phase>=7){
        const idle=this.data.medicalProfiles['100'],column=Math.min(4,draw(5));
        configure(idle,column,[[3,2],[6,4],[10,8],[3,2],[7,6],[6,6]]);
        state.pulsePreset=idle.selectors[column];
        state.pulseInterval=this.firstSickbayInterval(state.pulsePreset);
        state.respirationInterval=this.firstSickbayInterval(idle.selectors[5+column],true);
        state.respirationEnabled=Number(state.respirationInterval!==0);
        state.pulseNext=now+state.pulseInterval;state.respirationNext=now+state.respirationInterval;
      }else{
        const phase=state.phase,column=phase===2?2:phase===5?3:phase===6?4:1;
        const row=phase===1?0:phase===2?1:phase===5?2:phase===6?3:null;
        if(row!==null)state.pulsePreset=profile.pattern[row][Math.min(4,draw(4))];
        configure(profile,column,[[3,2],[8,3],state.starting?[15,10]:[12,7],[3,2],[6,4],[7,6]]);
        state.starting=false;state.pulseInterval=this.firstSickbayInterval(state.pulsePreset);
        state.respirationInterval=this.firstSickbayInterval(profile.selectors[5+column],true);
        state.respirationEnabled=Number(state.respirationInterval!==0);
        state.quoteEvent=phase===2?1:null;state.phase++;
      }
      state.phaseNext=now+6000;
      return commands;
    }
    sickbayMeasure(text,id) {
      const font=this.data.fonts[id],image=this.images[font.bitmap];let width=0;
      for(const char of String(text)){const i=char.charCodeAt(0)-font.first,off=font.offsets[i];width+=off===undefined?font.space:(font.offsets[i+1]??image.width)-off;}
      return width;
    }
    sickbayText(g,text,x,baseline,id) {
      this.bitmapText(g,text,x,baseline-this.data.fonts[id].ascent,10000,Number(id),'#ffff00');
    }
    firstSickbayTextWrap(text,id,width) {
      return this.originalTextWrap(text,width-120-this.data.fonts[id].space,value=>this.sickbayMeasure(value,id));
    }
    firstSickbayTextRow(state,index,now,emit) {
      const [label,text]=state.rows[index],font=this.data.fonts[state.font],height=font.ascent+font.descent;
      Object.assign(state,{index,line:0,char:0,pending:false});
      state.lines=this.firstSickbayTextWrap(text,state.font,state.layout.textRight-state.layout.left);
      if(!state.lines.length)state.lines=[''];
      // The original cues the first line, then stops before a following line
      // whose baseline would exceed the line breaker's bottom bound.
      state.lines=state.lines.filter((_,i)=>i===0||state.baseline+i*height<=state.layout.textBottom);
      const x=state.layout.left+20;state.visible.push({text:label,x,y:state.baseline});
      let offset=x;for(const char of label||'\0'){emit?.(char,offset,state.baseline,now);offset+=this.sickbayMeasure(char,state.font);}
      state.current={text:'',x:state.layout.left+120,y:state.baseline};state.visible.push(state.current);
    }
    firstSickbayTextStart(state,item,layout,now,emit) {
      const note=String(item.notes),colon=note.indexOf(':'),heading=colon<0?'NOTE:':note.slice(0,colon+1).toUpperCase(),body=colon<0?note:note.slice(colon+1).trimStart();
      state.last??=Array(4).fill(now);
      Object.assign(state,{font:layout.font,layout,visible:[],startedAt:now,baseline:layout.textTop+(layout.compact?10:20),
        rows:[['DIAGNOSIS: ',item.name],['SYMPTOMS: ',item.symptoms],['CURE: ',item.treatment],[body?heading:'',body]]});
      if(layout.compact)state.rows=state.rows.map(([label,text])=>[label,text.toUpperCase()]);
      this.firstSickbayTextRow(state,0,now,emit);
    }
    firstSickbayTextTick(state,now,emit) {
      if(state.index>=4||now===state.startedAt)return;
      if(state.pending)this.firstSickbayTextRow(state,state.index,now,emit);
      // AD_MOD39/41 Time emits at most one character. Each of the four threads
      // retains its own last-clock across cues, including across patients.
      if(now-state.last[state.index]<50)return;
      state.last[state.index]=now;
      const line=state.lines[state.line],char=line[state.char]||'\0',current=state.current;
      emit?.(char,current.x+this.sickbayMeasure(current.text,state.font),current.y,now);
      if(char!=='\0')current.text+=char;
      if(++state.char<Math.max(1,line.length))return;
      if(state.line+1<state.lines.length){
        state.line++;state.char=0;
        const font=this.data.fonts[state.font];state.current={text:'',x:current.x,y:current.y+font.ascent+font.descent};state.visible.push(state.current);
      }else{
        state.index++;state.pending=true;state.baseline=current.y+(state.layout.compact?10:15);
      }
    }
    sickbayDiagnostics(g,profile,layout,now,scene=this.sickbayScene) {
      const item=this.data.diagnosticCases[profile.diagnosticId];if(!item||!scene)return;
      const state=scene.textClock??={last:Array(4).fill(now)};
      if(!state.visible||state.caseAt!==scene.textAt){this.firstSickbayTextStart(state,item,layout,now);state.caseAt=scene.textAt;}
      else this.firstSickbayTextTick(state,now);
      for(const {text,x,y} of state.visible)this.sickbayText(g,text,x,y,state.font);
      if(state.index<4&&!state.pending){
        const font=this.data.fonts[state.font],current=state.current;
        // The optional cursor flash is disabled by Sickbay: solid white while
        // pending, with the original half-max-width and ascent dimensions.
        g.fillStyle='#ffffff';g.fillRect(current.x+this.sickbayMeasure(current.text,state.font),current.y-font.ascent,font.space,font.ascent);
      }
    }
    scottys_files(g,dt) {
      const cards=this.data.scottySource?.cards;if(!cards?.length)return;
      if(this.scottyState?.layer!==this.layer){
        this.scottyState={layer:this.layer,deck:[],views:Array(11).fill(0)};this.scottyNextSource();
      }
      const state=this.scottyState,now=Math.round(this.t*1000);let card=cards[state.card],director=state.director;
      if(director.stage===100){this.scottyNextSource();card=cards[state.card];director=state.director;}
      const slot=this.data.scottySource.audio.stageSlots[director.stage],node=card.nodes.find(n=>n.slot===slot),widgets={};
      if(node){
        if(state.nodeAt===null){state.nodeAt=now;state.line=0;}
        const age=(now-state.nodeAt)/1000;state.progress[slot]=age;
        let at=0,lines=0;
        for(const line of node.lines||[]){at+=line.text.length*.05;if(age>=at)lines++;else break;}
        // The original director checks Done before calling widget.Time. A line
        // that finishes now can request a cue before the next frame advances.
        widgets[slot]={done:state.nodeDone,changed:lines>state.line};state.line=lines;
        state.nodeDone=age>=this.scottyNodeDuration(node);
      }
      const before=director.stage;this.scottyDirectorTick(director,now,widgets);
      if(director.stage!==before){if(node)state.progress[slot]=Infinity;state.nodeAt=null;state.line=0;state.nodeDone=false;}
      this.drawScottySource(g,card,director.stage>=8?Infinity:0,state.progress);
    }
    scottyNextSource() {
      const state=this.scottyState;
      // SCOTTYS9:080e contains14 weighted cards: three bridge views and two
      // Klingon views, with one of each other subject. Each constructor owns
      // its view counter; a film's observed first cycle is not a fixed order.
      if(!state.deck.length)state.deck=shuffled([0,1,2,3,4,5,6,7,7,7,8,8,9,10]);
      const family=state.deck.pop(),programs=[[0],[1],[2],[3],[4],[5],[6],[7,8,9],[10,11],[12],[13]][family];
      state.card=programs[state.views[family]++%programs.length];state.at=this.t;
      window.AfterDarkAudio?.stopChannel?.('star-trek:'+this.mode);
      state.director={stage:0,finishAt:0,pause:Math.round(this.duration('pause',15)*1000),
        audio:this.scottyAudioCreate(Math.round(this.t*1000),true,state.director?.audio.previous??-1)};
      state.progress={};state.nodeAt=null;state.line=-1;state.nodeDone=false;
    }
    scottyAudioCreate(now,asyncCapable=true,previous=-1) {
      // SCOTTYS2 constructor requests state1 only with an asynchronous device;
      // SCOTTYS8 initially loads1110 without playing it.
      return {state:asyncCapable?1:100,pending:asyncCapable?1:0,sound:1110,
        deadline:now>>>0,asyncCapable,previous};
    }
    scottyAudioEvent(emit,kind,value) {
      if(emit)emit(kind,value);
      else if(kind==='cue')this.cue(value);
      else if(kind==='stop')window.AfterDarkAudio?.stopChannel?.('star-trek:'+this.mode);
    }
    scottyAudioRandom(random,emit) {
      const value=random?random():Math.floor(Math.random()*32768);
      this.scottyAudioEvent(emit,'random',value);return value;
    }
    scottyAudioRequest(state,random,emit) {
      // Original8:0551 rejects the preceding annotation choice. Choice8 has
      // its own second random draw; state3 is the longer1109 computer cue.
      let choice;do{choice=this.scottyAudioRandom(random,emit)%9;}while(choice===state.previous);
      state.pending=choice<8?choice+4:(this.scottyAudioRandom(random,emit)%2?3:4);
      state.previous=choice;
    }
    scottyAudioReady(state,now) {
      if(((state.deadline-now)|0)>=0)return false;
      state.sound=null;return true;
    }
    scottyAudioTick(state,now,random,emit) {
      // Original8:023a processes at most one state transition per callback.
      // Completion is strictly after the WAV length plus30ms, not >=.
      let cue;
      if(state.state===1){
        if(!this.scottyAudioReady(state,now))return;
        this.scottyAudioEvent(emit,'stop');
        if(state.pending||!state.asyncCapable){state.state=100;return;}
        cue=this.scottyAudioRandom(random,emit)&1?1100:1101;
      }else if(state.state!==100){
        if(this.scottyAudioReady(state,now)){this.scottyAudioEvent(emit,'stop');state.state=100;}
        return;
      }else{
        if(!state.pending)return;
        cue=this.data.scottySource.audio.pendingCues[state.pending-1]??1110;
        state.state=state.pending;state.pending=0;
      }
      state.sound=cue;state.deadline=(now+this.data.scottySource.audio.milliseconds[cue]+30)>>>0;
      this.scottyAudioEvent(emit,'cue',cue);
    }
    scottyDirectorTick(state,now,widgets,random,emit) {
      this.scottyAudioTick(state.audio,now,random,emit);
      if(state.stage===8){
        if(this.scottyAudioReady(state.audio,now)&&((state.finishAt-now)|0)<0)state.stage=100;
        return;
      }
      if(state.stage>=8)return;
      const stage=state.stage,slot=this.data.scottySource.audio.stageSlots[stage],widget=widgets[slot];
      const finish=()=>{state.stage++;if(stage===7)state.finishAt=(now+state.pause+2000)>>>0;};
      if(!widget){finish();return;}
      if(widget.enabled===false||widget.done){
        finish();if(stage!==6)this.scottyAudioRequest(state.audio,random,emit);return;
      }
      this.scottyAudioEvent(emit,'widget',slot);
      if(stage===0&&state.audio.asyncCapable)state.audio.pending=1;
      if(stage>=6&&widget.changed){
        const odd=this.scottyAudioRandom(random,emit)%2;
        if(odd||state.audio.asyncCapable)this.scottyAudioRequest(state.audio,random,emit);
      }
    }
    scottySourceDuration(card) {
      return card.nodes.reduce((total,node)=>total+this.scottyNodeDuration(node),0);
    }
    scottyNodeDuration(node) {
      return node.kind==='text'?node.lines.reduce((n,line)=>n+line.text.length*.05,0):node.parts.length*.3+.06;
    }
    drawScottySource(g,card,age=Infinity,progress=null) {
      const fit=Math.min(this.w/640,this.h/480);
      g.save();g.translate((this.w-640*fit)/2,(this.h-480*fit)/2);g.scale(fit,fit);
      if(age>=this.scottySourceDuration(card)){
        if(this.scottyCardCache?.card!==card){
          const canvas=document.createElement('canvas');canvas.width=640;canvas.height=480;
          const ctx=canvas.getContext('2d');ctx.imageSmoothingEnabled=false;this.paintScottySource(ctx,card,Infinity);
          this.scottyCardCache={card,canvas};
        }
        g.drawImage(this.scottyCardCache.canvas,0,0);
      } else this.paintScottySource(g,card,age,progress);
      g.restore();
    }
    paintScottySource(g,card,age=Infinity,progress=null) {
      const colour=rgb=>'rgb('+rgb.join(',')+')';let at=0;
      // Normalize character callbacks to20Hz on modern displays. The original
      //10ms text-thread target was capped by its CPU-driven host callback.

      const order=this.data.scottySource.audio.stageSlots;
      const nodes=[...card.nodes].sort((a,b)=>order.indexOf(a.slot)-order.indexOf(b.slot));
      for(const node of nodes){
        if(progress){age=progress[node.slot]??-Infinity;at=0;}
        const [ox,oy]=node.xy;
        if(node.kind==='text'){
          for(const line of node.lines){
            const font=this.data.fonts[line.font],height=this.images[font.bitmap].height;
            const shown=line.text.slice(0,Math.max(0,Math.floor((age-at)/.05)));
            if(shown)this.technicalText(g,shown,ox+line.xy[0],oy+line.xy[1]-font.ascent,height,colour(line.colour),'left',false,line.font);
            at+=line.text.length*.05;
          }
        } else {
          // Retain the three original additive bitmap layers, including the
          // module-local2200 phaser bank. The shared empty2910 group is unused.
          for(const part of node.parts){
            const image=this.image(part.bitmap,'#ffffff'),progress=clamp(Math.floor((age-at)/.03)/10,0,1);
            if(image&&progress){g.save();g.globalAlpha=progress;g.drawImage(image,ox+part.rect[0],oy+part.rect[1]);g.restore();}
            at+=.3;
          }
          if(age>=at)for(const command of node.annotations){
            if(command.kind==='text'){
              const font=this.data.fonts[command.font],height=this.images[font.bitmap].height;
              this.technicalText(g,command.text,ox+command.xy[0],oy+command.xy[1]-font.ascent,height,colour(command.colour),'left',false,command.font);
            } else if(command.kind==='line'){
              g.fillStyle=colour(command.colour);this.scottySourceLine(g,ox+command.a[0],oy+command.a[1],ox+command.b[0],oy+command.b[1]);
            }
          }
          at+=.06;
        }
      }
    }
    scottySourceLine(g,x,y,x1,y1) {
      // Integer canvas pixels avoid antialiasing technical leader lines. GDI's
      // exact tie/endpoint rasterization remains a separate qualification.
      x=Math.round(x);y=Math.round(y);x1=Math.round(x1);y1=Math.round(y1);
      const dx=Math.abs(x1-x),dy=-Math.abs(y1-y),sx=x<x1?1:-1,sy=y<y1?1:-1;let error=dx+dy;
      while(x!==x1||y!==y1){g.fillRect(x,y,1,1);const twice=2*error;if(twice>=dy){error+=dy;x+=sx;}if(twice<=dx){error+=dx;y+=sy;}}
    }
    planetary_atlas(g,dt) {
      if(this.flag('stars',true))this.starfield(g);
      const planets=this.data.planets;if(!planets.length)return;
      const period=5+this.duration('pause',30);if(this.stateTime>period){this.stateTime=0;this.index++;}
      if(this.lastAtlasSound!==this.index){this.lastAtlasSound=this.index;this.cue(1100);}
      const planet=planets[this.index%planets.length],only=this.flag('planet-only'),right=this.index%2===0;
      const radius=Math.min((planet.renderSize||144)/2,this.h*.3,this.w*.22),cx=only?this.w/2:this.w*(right?.75:.25),cy=this.h*.56;
      if(this.frame%3===0 || !this.planetImage || this.planetID!==planet.id){this.planetID=planet.id;this.planetImage=this.makePlanet(planet);}
      // At the start the sphere is swept in over a latitude/longitude grid.
      if(this.stateTime<2){
        g.fillStyle='#455f5b';g.beginPath();g.arc(cx,cy,radius,0,Math.PI*2);g.fill();
        g.save();g.beginPath();g.arc(cx,cy,radius,0,Math.PI*2);g.clip();g.strokeStyle='#819a8e';g.lineWidth=1;
        for(let i=-2;i<=2;i++){g.beginPath();g.ellipse(cx,cy,radius*Math.cos(i*Math.PI/7),Math.max(1,radius*Math.abs(i)/3),0,0,Math.PI*2);g.stroke();g.beginPath();g.ellipse(cx,cy,Math.max(1,radius*Math.abs(i)/3),radius,0,0,Math.PI*2);g.stroke();}
        g.restore();
      }
      g.save();g.beginPath();g.rect(cx-radius,cy-radius,radius*2,radius*2*clamp(this.stateTime/2,0,1));g.clip();g.drawImage(this.planetImage,cx-radius,cy-radius,radius*2,radius*2);g.restore();
      if(!only){
        const colours=['#dc6543','#0b989b','#8e6cbb','#70a539'],colour=colours[this.index%colours.length],titleX=this.w*(right?.105:.895),align=right?'left':'right';
        g.fillStyle=colour;g.fillRect(7,this.h*.015,this.w-14,this.h*.095);
        this.technicalText(g,planet.name||'PLANETARY ATLAS',titleX,this.h*.035,25,'#000000',align,true);
        const attributes=planet.attributes||[];
        const text=['Class '+(attributes[1]||'?'),'Star: '+(attributes[2]||'?'),'Species: '+(attributes[3]||'?'),'UFP Status: '+(attributes[4]||'?'),'',''+(planet.description||'')].join('\n');
        const shown=text.slice(0,Math.max(0,Math.floor((this.stateTime-1)*75)));
        this.lastTechnicalWrap(g,shown,titleX,this.h*.225,this.w*.30,11,['#ca8f6b','#8aa6a7','#ac9db7','#afb15c'][this.index%4],text,align);
      }
    }
    lastTechnicalWrap(g,text,x,y,width,size,colour,fullText=text,align='left') {
      // Wrap the complete paragraph before revealing it so typing never moves
      // words that have already appeared. Use the recovered technical fonts.
      const lines=[];
      for(const paragraph of String(fullText).split('\n')){
        let line='';for(const word of paragraph.split(/\s+/)){const next=line+(line?' ':'')+word;if(line && this.technicalMeasure(next,size)>width){lines.push(line);line=word;}else line=next;}lines.push(line);
      }
      let remaining=String(text).length;
      lines.forEach((line,row)=>{const shown=line.slice(0,Math.max(0,remaining));if(shown)this.technicalText(g,shown,x,y+row*(size+2),size,colour,align);remaining-=line.length+1;});
      return lines.length*(size+2);
    }
    makePlanet(planet) {
      const size=clamp(planet.renderSize||144,64,256),half=size/2;
      const c=document.createElement('canvas');c.width=c.height=size;const g=c.getContext('2d'),pixels=g.createImageData(size,size);
      const tex=planet.texture||[],map=planet.textureMap,combined=map?.combined;
      const projection=this.data.projectionTables?.[String(size)],mapWidth=projection?.mapWidth||size*2;
      const spin=Math.floor((.5+this.t*.035/(Math.PI*2))*mapWidth)%mapWidth;
      const colours=this.data.palettes[String(tex[6])]||[[120,120,120]];
      let staticImage;
      if(planet.staticBitmap && this.images[planet.staticBitmap]) {
        this.planetSourceImages ||= {};
        if(!this.planetSourceImages[planet.staticBitmap]) {
          const original=this.images[planet.staticBitmap],source=document.createElement('canvas');
          source.width=original.width;source.height=original.height;
          const ctx=source.getContext('2d');ctx.drawImage(original,0,0);
          this.planetSourceImages[planet.staticBitmap]=ctx.getImageData(0,0,source.width,source.height);
        }
        staticImage=this.planetSourceImages[planet.staticBitmap];
      }
      const sample=(field,width,height,column,row)=>{
        // Keep native integer coordinates intact: floor(row/height*height)
        // can round down a whole pixel for sizes such as 108, 168 and 180.
        const x=width===mapWidth?column:Math.floor(column*width/mapWidth);
        const y=height===size?row:Math.floor(row*height/size);
        return field[y*width+x];
      };
      for(let y=0;y<size;y++){
        const row=Math.min(y,size-1-y);
        const width=projection?.rowHalfWidths[row]??Math.floor(Math.sqrt(Math.max(0,half*half-(half-y)**2)));
        for(let dx=0;dx<width;dx++)for(let side=-1;side<=1;side+=2) {
        // XGlobe::BuildRowTable/BuildEquTable provide the original discrete
        // quarter-circle lookup. ProjectMap8 duplicates the center pixel and
        // advances source rows linearly; applying asin to V changes the art.
        const lookup=Math.min(255,Math.floor((dx*256+width/2)/width));
        const offset=projection?projection.equatorOffsets[lookup]:Math.round(Math.asin(dx/width)*mapWidth/(Math.PI*2));
        const x=side===1?half+dx:half-dx-1;
        const column=(spin+side*offset+mapWidth)%mapWidth;
        // Fully composed palette indices come from the original integer FFT,
        // perturbations, downsampling and two-stage scanline colour combiner.
        // Its end slots duplicate the first and last of fourteen colours.
        const value=combined?sample(combined.indices,combined.w,combined.h,column,y):map?sample(map.surface,map.w,map.h,column,y):0;
        const index=clamp(value,1,colours.length)-1;
        let colour=colours[index];
        if(staticImage) {
          const tx=staticImage.width===mapWidth?column:Math.floor(column*staticImage.width/mapWidth);
          const ty=staticImage.height===size?y:Math.floor(y*staticImage.height/size),at=(ty*staticImage.width+tx)*4;
          colour=staticImage.data.subarray(at,at+3);
        }
        // Original XGlobe::ProjectMap8 copies palette indices without a
        // Lambert-lighting pass. The second field is colour, not bump normals.
        const i=(y*size+x)*4;
        pixels.data[i]=colour[0];pixels.data[i+1]=colour[1];pixels.data[i+2]=colour[2];pixels.data[i+3]=255;
        }
      }
      g.putImageData(pixels,0,0);return c;
    }
    mission(g,dt) {
      const director=this.firstMissionDirectorTick(Math.floor(this.t*1000)),scene=director.scene;
      g.fillStyle='#000';g.fillRect(0,0,this.w,this.h);
      if(director.camera===2&&scene?.actor)this.firstMissionKirk(g,0,scene.actor);
      else if(director.camera===3&&scene?.actor)this.firstMissionTube(g,scene.actor);
      else {
        const view=this.firstMissionViewGeometry(),[left,top,right,bottom]=view.contentRect;
        g.save();g.beginPath();g.rect(left,top,right-left,bottom-top);g.clip();this.starfield(g);
        if(scene?.encounter&&scene.encounter.id>1)this.firstMissionPaintEncounter(g,scene.encounter);
        g.restore();
        const nomad=scene?.encounter?.id<=1?scene.encounter:null;
        this.firstMissionViewFrame(g,view,!nomad?.behindConsoles);
        if(nomad){
          g.save();g.beginPath();g.rect(view.x,view.y,view.fittedRect[2]-view.x,view.fittedRect[3]-view.y);g.clip();
          this.firstMissionPaintEncounter(g,nomad);g.restore();
          if(nomad.behindConsoles)this.firstMissionConsoles(g,view);
        }
      }
      if(!director.voiceBusy)this.firstMissionAmbient();
    }
    firstMissionDirectorTick(now) {
      let director=this.missionDirector;
      if(!director||director.layer!==this.layer||director.w!==this.w||director.h!==this.h||now<director.last){
        this.firstMissionSeed=Math.floor(Math.random()*65536);
        const pools={},source=this.data.missionSource;
        //22 initializes these four independent weighted pools once. Reusing
        //their state across cameras matters; recreating pools alters repeats.
        for(const name of ['kirk','tube','general','ships']){
          const description=source.closeupAudio.pools[name]||source.encounterAudio.pools[name];
          pools[name]=this.firstMissionPool(description.slots,description.weights);
        }
        director=this.missionDirector={layer:this.layer,w:this.w,h:this.h,last:now,phase:2,camera:2,previous:2,
          pools,scene:null,serial:0,forcedReturn:false,voiceBusy:false,supportedEncounters:source.browserSupport.encounters};
      }
      director.last=now;
      if(director.phase===5){
        let camera;
        do camera=this.firstMissionChooseCamera(director.previous,director.forcedReturn);
        while(camera===3&&!this.firstMissionTubeCreate);
        director.forcedReturn=false;director.phase=camera;return director;
      }
      if(director.phase===0){
        director.camera=0;director.previous=0;director.scene=null;director.phase=1;return director;
      }
      if(director.phase===2||director.phase===3){
        const camera=director.phase,key='mission-camera-'+(++director.serial);
        director.forcedReturn=camera===2&&Math.trunc(this.firstMissionRandom()*3/32768)===0;
        const actor=camera===2?this.firstMissionKirkCreate(key,now):this.firstMissionTubeCreate(key,now);
        if(camera===2)this.firstMissionKirkConstructor(actor);
        const initial=this.firstMissionVoiceTimeline(director.pools[camera===2?'kirk':'tube'],
          this.data.missionSource.soundLengths.milliseconds,director.forcedReturn,true);
        const plan={cues:initial.cues,times:initial.initialCueTimesMilliseconds,
          duration:initial.initialDurationMilliseconds,start:now,index:0,phase:0,events:[],
          kinds:initial.cues.map(cue=>cue===this.data.missionSource.closeupAudio.forcedKirkReturnCue?1:0),quiet:[]};
        actor.start=now;actor.duration=plan.duration;
        director.scene={actor,plan,sent:0};director.camera=camera;director.previous=camera;director.phase=4;
        director.voiceBusy=false;return director;
      }
      const scene=director.scene;
      if(director.phase===4){
        const done=director.camera===2?this.firstMissionKirkDone(scene.actor,now):((now-scene.actor.start)>>>0)>(scene.actor.duration>>>0);
        if(done){director.phase=5;director.voiceBusy=false;return director;}
        //22:1232-125e ticks shared26 before the active15/45 actor.
        this.firstMissionVoiceTick(scene.plan,scene.actor,now);
        if(director.camera===2)this.firstMissionKirkTick(scene.actor,now);
        else this.firstMissionTubeTick(scene.actor,now);
        director.voiceBusy=scene.plan.phase===2||!!scene.actor.nomadSoundGate;
      }else if(director.phase===1){
        if(!scene){
          let id;do id=Math.trunc(this.firstMissionRandom()*15/32768);while(!director.supportedEncounters.includes(id));
          const view=this.firstMissionViewGeometry(),bounds=(id<=1?view.fittedRect:view.contentRect).map(Math.trunc);
          bounds[3]-=this.data.missionSource.episodeFactory.entries[id].bottomInset;
          const behind=id<=1&&Math.trunc(this.firstMissionRandom()*2/32768)===0;
          const encounter=this.firstMissionEncounter(id,bounds,director.pools[id===3||id===13?'ships':'general'],now);
          encounter.behindConsoles=behind;director.scene={encounter,sent:0};return director;
        }
        this.firstMissionEncounterTick(scene.encounter,now);director.voiceBusy=scene.encounter.voice?.active||false;
        if(scene.encounter.done){director.phase=5;director.voiceBusy=false;}
      }
      const events=director.scene.plan?.events||director.scene.encounter?.events||[];
      while(director.scene.sent<events.length){const event=events[director.scene.sent++];if(event.kind==='play'&&this.flag('sound',true))this.cue(event.cue);}
      return director;
    }
    firstMissionPaintEncounter(g,state) {
      if(state.id===8){
        //10 permanently stamps the canvas. Retain that raster and append each
        //new stamp once instead of redrawing the entire history every frame.
        if(typeof document.createElement==='function'){
          const width=Math.ceil(this.w),height=Math.ceil(this.h);
          if(!state.paintCanvas||state.paintCanvas.width!==width||state.paintCanvas.height!==height||state.painted>state.stamps.length){
            state.paintCanvas=document.createElement('canvas');state.paintCanvas.width=width;state.paintCanvas.height=height;state.painted=0;
          }
          const canvas=state.paintCanvas.getContext('2d');canvas.imageSmoothingEnabled=false;
          while(state.painted<state.stamps.length){
            const stamp=state.stamps[state.painted++],image=this.images[stamp.bitmap];if(image)canvas.drawImage(image,stamp.rect[0],stamp.rect[1]);
          }
          g.drawImage(state.paintCanvas,0,0);
        }else for(const stamp of state.stamps){const image=this.images[stamp.bitmap];if(image)g.drawImage(image,stamp.rect[0],stamp.rect[1]);}
        return;
      }
      const image=this.images[state.bitmap],visible=image&&!state.removed&&state.visible!==false;
      if(visible){
        let painted=image;
        if(state.id===4&&state.meltMask&&typeof document.createElement==='function'){
          if(!state.meltCanvas){state.meltCanvas=document.createElement('canvas');state.meltCanvas.width=state.width;state.meltCanvas.height=state.height;}
          if(state.paintedMelt!==state.meltVersion){
            const canvas=state.meltCanvas.getContext('2d');canvas.clearRect(0,0,state.width,state.height);canvas.drawImage(image,0,0);
            const pixels=canvas.getImageData(0,0,state.width,state.height);
            for(let i=0;i<state.meltMask.length;i++)if(!state.meltMask[i])pixels.data[i*4+3]=0;
            canvas.putImageData(pixels,0,0);state.paintedMelt=state.meltVersion;
          }
          painted=state.meltCanvas;
        }
        g.save();g.translate(state.flip?state.x+state.width:state.x,state.y);if(state.flip)g.scale(-1,1);g.drawImage(painted,0,0);g.restore();
      }
      if(state.id===1&&state.sporeVisible){
        const {size}=this.data.missionSource.plantController.spores,[width,height]=size;
        const x=state.x+state.flower[0]-state.sporeOrigin[0],y=state.y+state.flower[1]-state.sporeOrigin[1];
        g.fillStyle='#ffffff';
        for(let row=0;row<height;row++)for(let col=0;col<width;col++)if(state.sporeMask[row*width+col])g.fillRect(x+col,y+row,1,1);
      }
      if(state.id===0&&visible){
        const source=this.data.missionSource.nomadMotion;
        if(!state.lamps){state.lamps=source.lights.positions.map(()=>source.lights.offColor);state.nextLamp=state.start;}
        if(state.last>state.nextLamp){
          state.nextLamp=state.last+source.lights.milliseconds;
          state.lamps=state.lamps.map(()=>Math.floor(Math.random()*2)?source.lights.colors[Math.floor(Math.random()*source.lights.colors.length)]:source.lights.offColor);
        }
        source.lights.positions.forEach(([x,y],i)=>{g.fillStyle='rgb('+state.lamps[i].join(',')+')';g.fillRect(state.x+x,state.y+y,...source.lights.sizes[i]);});
      }
      if(state.id===14){
        const projectile=this.images[this.data.missionSource.battlecruiserController.projectile.bitmap];
        if(projectile)for(const shot of state.activeProjectiles)if(shot&&shot.phase===1&&!shot.done)g.drawImage(projectile,shot.x,shot.y);
      }
      if((state.id===11||state.id===14)&&state.beamActive){
        const source=this.data.missionSource.beams,[left,top,right,bottom]=state.bounds;
        const middle=Math.trunc((left+right)/2),inset=Math.trunc((right-left)/source.originDivisor);
        const target=[state.x+state.target[0],state.y+state.target[1]];
        for(const x of [middle-inset,middle+inset])for(const line of this.firstMissionBeamLines([x,bottom],target)){
          g.fillStyle='rgb('+line.rgb.join(',')+')';
          //Preserve integer1px lines and GDI's excluded final endpoint. Tie
          //pixels of this Bresenham sampler remain a native-raster qualifier.
          let [px,py]=line.origin;const [tx,ty]=line.target;
          const dx=Math.abs(tx-px),dy=Math.abs(ty-py),sx=px<tx?1:-1,sy=py<ty?1:-1;let error=dx-dy;
          while(px!==tx||py!==ty){g.fillRect(px,py,1,1);const twice=error*2;if(twice>-dy){error-=dy;px+=sx;}if(twice<dx){error+=dx;py+=sy;}}
        }
        const frame=Math.floor((state.last-state.beamStart)/source.impactMilliseconds)%source.impactBitmaps.length;
        const impact=this.images[source.impactBitmaps[frame]];
        if(impact)g.drawImage(impact,target[0]-Math.trunc(impact.width/2),target[1]-Math.trunc(impact.height/2));
      }
    }
    firstMissionViewGeometry() {
      const source=this.data.missionSource,scale=Math.min(this.w/source.referenceSize[0],this.h/source.referenceSize[1]);
      const x=(this.w-source.referenceSize[0]*scale)/2,y=(this.h-source.referenceSize[1]*scale)/2;
      return {x,y,scale,fittedRect:[x,y,x+source.referenceSize[0]*scale,y+source.referenceSize[1]*scale],
        contentRect:source.contentRect.map((n,i)=>(i%2?y:x)+n*scale)};
    }
    firstMissionViewFrame(g,view=this.firstMissionViewGeometry(),consoles=true) {
      // MISSION22:32da paints four source polygons. There is no invented
      // blue outline or brown bevel;22:3193 fits a centered4:3 frame.
      g.save();g.translate(view.x,view.y);g.scale(view.scale,view.scale);
      for(const polygon of this.data.missionSource.frame.polygons){
        g.fillStyle='rgb('+polygon.colors[2].join(',')+')';g.beginPath();
        polygon.points.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();g.fill();
      }
      g.restore();if(consoles)this.firstMissionConsoles(g,view);
    }
    firstMissionConsoles(g,view=this.firstMissionViewGeometry()) {
      g.save();g.translate(view.x,view.y);g.scale(view.scale,view.scale);
      // The source builds left rail/stand sprites, flips their image and
      // mask, and places the copies against the opposite frame edge.
      for(const mirror of [false,true]){
        g.save();if(mirror){g.translate(this.data.missionSource.console.mirrorX,0);g.scale(-1,1);}
        for(const polygon of this.data.missionSource.console.polygons){
          g.fillStyle='rgb('+polygon.rgb.join(',')+')';g.beginPath();
          polygon.points.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();g.fill();
        }
        g.restore();
      }
      g.restore();
    }
    firstMissionNomadState(elapsed,draw=Math.random) {
      const source=this.data.missionSource.nomadMotion,[left,top,right,bottom]=this.firstMissionViewGeometry().fittedRect;
      const image=this.images[source.bitmap],width=image?.width||54,height=image?.height||208;
      const now=Math.max(0,Math.floor(elapsed*1000)),scene=Math.floor(this.stateTime/180);
      let state=this.nomadSourceState;
      if(!state || state.layer!==this.layer || state.scene!==scene || now<state.last){
        const behindConsoles=Math.floor(draw()*2)===0,direction=Math.floor(draw()*2)===0?1:-1;
        state=this.nomadSourceState={layer:this.layer,scene,last:now,phase:1,behindConsoles,
          x:direction>0?left-width:right+width,y:bottom-Math.trunc(height/8)-height,
          step:direction*source.horizontalStep,nextMove:now,nextLamp:now,
          lamps:source.lights.positions.map(()=>source.lights.offColor)};
      } else if(state.phase<3){
        // Original28:0478 tests now>deadline, then takes one step and sets
        // deadline=now+25. It does not integrate speed or catch up missed ticks.
        if(now>state.nextMove){
          state.x+=state.step;
          const middle=state.x+Math.trunc(width/2);
          const wave=source.wave[Math.abs(Math.trunc(middle/source.wavePitch))%source.wave.length];
          state.y=bottom-Math.trunc(height/8)-height+wave;
          state.nextMove=now+source.stepMilliseconds;
        }
        // Original24:0469 requires the whole rectangle strictly inside;
        //24:04e2 rejects contact at the boundary when testing final exit.
        if(state.phase===1 && state.x>left && state.x<right-width && state.y>top && state.y<bottom-height)state.phase=2;
        else if(state.phase===2 && !(state.x>left-width && state.x<right && state.y>top-height && state.y<bottom))state.phase=3;
      }
      if(now>state.nextLamp){
        state.nextLamp=now+source.lights.milliseconds;
        state.lamps=state.lamps.map(()=>Math.floor(draw()*2)?source.lights.colors[Math.floor(draw()*source.lights.colors.length)]:source.lights.offColor);
      }
      state.last=now;return state;
    }
    firstMissionNomad(g,elapsed,view) {
      const source=this.data.missionSource.nomadMotion,state=this.firstMissionNomadState(elapsed);
      const image=this.images[source.bitmap];if(!image)return;
      // Source factory0/1 passes the full fitted frame, and the bitmap
      // remains native size. Nomad walks in front of the viewscreen wall.
      g.save();g.drawImage(image,state.x,state.y);
      for(let i=0;i<source.lights.positions.length;i++){
        const [x,y]=source.lights.positions[i],[width,height]=source.lights.sizes[i];
        g.fillStyle='rgb('+state.lamps[i].join(',')+')';g.fillRect(state.x+x,state.y+y,width,height);
      }
      g.restore();
    }
    firstMissionRandom() {
      this.firstMissionSeed=(Math.imul(this.firstMissionSeed??Math.floor(Math.random()*65536),0x15a4e35)+1)>>>0;
      return this.firstMissionSeed>>>16&32767;
    }
    firstMissionRange(bound) {
      //27:0014 forms the high word from rand(), then takes unsigned modulo.
      //Nonpositive ranges return zero without advancing the source generator.
      return bound>0?(this.firstMissionRandom()*65536)%bound:0;
    }
    firstMissionChooseCamera(previous,forcedReturn=false) {
      //22:1361-13d5: source identifiers are0 viewscreen,2 Kirk,3 Scotty.
      //A forced return consumes no random draw; retrying the last camera does.
      if(forcedReturn)return 0;
      for(;;){
        const choice=Math.trunc(this.firstMissionRandom()*10/32768);
        const camera=choice<5?0:choice<8?2:3;
        if(camera!==previous)return camera;
      }
    }
    firstMissionRectangles(start,end,count) {
      //37:0541 builds the scaled image banks. This specifies rectangles;
      //Windows stretch-raster pixels require separate qualification.
      const wrap=value=>value<<16>>16,out=[start.slice()];
      for(let i=1;i<count-1;i++)out.push(start.map((value,axis)=>wrap(value+Math.trunc(wrap(end[axis]-value)*i/(count-1)))));
      out.push(end.slice());return out;
    }
    firstMissionPool(slots,weights=slots.map(()=>1),initialHistory=0) {
      const pool={values:slots.flatMap((slot,i)=>Array(weights[i]).fill(slot)),history:initialHistory,index:0};
      this.firstMissionShuffle(pool);pool.index=0;pool.history=-1;return pool;
    }
    firstMissionShuffle(pool) {
      //47's original swap index omits the usual +i. History tracks the
      //previous FIRST entry; GetNext does not replace it with the last cue.
      for(let attempt=0;attempt<100;attempt++){
        for(let i=0;i<pool.values.length-1;i++){
          const j=Math.trunc(this.firstMissionRandom()*(pool.values.length-i)/32768);
          [pool.values[i],pool.values[j]]=[pool.values[j],pool.values[i]];
        }
        if((pool.history===-1||pool.values[0]!==pool.history)&&pool.values.every((v,i)=>!i||v!==pool.values[i-1]))break;
      }
      pool.history=pool.values[0];
    }
    firstMissionNext(pool) {
      const value=pool.values[pool.index++];
      if(pool.index>=pool.values.length){this.firstMissionShuffle(pool);pool.index=0;}
      return value;
    }
    firstMissionVoiceTimeline(pool,lengths,forcedReturn=false,soundDevice=true) {
      //26:081b initializes this plan.26:055f readiness waits can subsequently
      //shift its times/duration; these are not unconditional camera cutoffs.
      if(!soundDevice)return {cues:[],initialCueTimesMilliseconds:[],initialDurationMilliseconds:5000+this.firstMissionRange(10000)};
      const count=1+Math.trunc(this.firstMissionRandom()*2/32768);
      const slots=Array.from({length:count},()=>this.firstMissionNext(pool));
      const times=Array.from({length:count},()=>this.firstMissionRange(15000));
      if(count===2&&times[0]>times[1]){times.reverse();slots.reverse();}
      if(forcedReturn){slots.push(32);times.push(times.at(-1)+this.firstMissionRange(15000-times.at(-1))+750);}
      const cues=slots.map(slot=>this.data.missionSource.cueSlots[slot&0x3fff].cue);
      let next=0;
      cues.forEach((cue,i)=>{times[i]=Math.max(times[i],next);next=times[i]+lengths[cue]+750;});
      const duration=Math.max(5000,times.at(-1)+lengths[cues.at(-1)]+Math.trunc(this.firstMissionRandom()*5000/32768)+1000);
      return {cues,initialCueTimesMilliseconds:times,initialDurationMilliseconds:duration};
    }
    firstMissionVoiceTick(plan,actor,now) {
      const elapsed=(now-plan.start)>>>0,index=plan.index;
      const shift=delta=>{
        for(let i=plan.index;i<plan.times.length;i++)plan.times[i]=(plan.times[i]+delta)>>>0;
        plan.savedDuration=(plan.savedDuration+delta)>>>0;
      };
      if(plan.phase===0&&index<plan.cues.length&&elapsed>plan.times[index]){
        if(![3,4,8].includes(actor.baseMode))actor.baseMode=plan.quiet?.[index]?7:plan.kinds?.[index]?1:2;
        plan.savedDuration=plan.duration;plan.duration=0xffffffff;plan.phase=1;
      }else if(plan.phase===1&&[3,4,8].includes(actor.baseMode)){
        shift((elapsed-plan.times[index])>>>0);
        plan.voiceEnd=(elapsed+this.data.missionSource.soundLengths.milliseconds[plan.cues[index]])>>>0;
        plan.savedDuration=Math.max(plan.savedDuration,plan.voiceEnd);
        plan.events.push({kind:'play',time:now-plan.start,cue:plan.cues[index]});plan.phase=2;
      }else if(plan.phase===2&&elapsed>plan.voiceEnd){
        if(plan.quiet?.[index]){if(actor.baseMode===8)actor.baseMode=9;}
        else if(actor.baseMode===3)actor.baseMode=6;
        else if(actor.baseMode===4)actor.baseMode=5;
        plan.index++;plan.phase=3;
      }else if(plan.phase===3&&actor.baseMode===0){
        shift((elapsed-plan.voiceEnd)>>>0);plan.duration=plan.savedDuration;plan.phase=0;
      }
      actor.duration=plan.duration;actor.start=plan.start;return plan;
    }
    firstMissionEncounterTimeline(slots,times,now) {
      const lengths=this.data.missionSource.soundLengths.milliseconds;
      const rows=slots.map((slot,i)=>({slot:slot&0x3fff,time:times[i]})).sort((a,b)=>a.time-b.time);
      const expansion=rows.findIndex(row=>row.slot===4);
      if(expansion>=0){
        const base=rows[expansion].time;
        rows.splice(expansion+1,0,...Array.from({length:4},(_,i)=>({slot:31,time:base+i+1})));
      }
      let next=0;
      rows.forEach((row,i)=>{
        row.cue=this.data.missionSource.cueSlots[row.slot].cue;
        if(i)row.time=Math.max(row.time,next+1500);
        row.length=lengths[row.cue];next=row.time+row.length;
      });
      return {rows,start:now,duration:next,index:0,phase:0,active:false,until:0};
    }
    firstMissionEncounterSound(state,now) {
      //15 initializes its embedded28 actor with a null sound-device pointer.
      //The original still constructs its cue plan and consumes pool/RNG.
      if(state.soundDevice===false)return;
      const plan=state.voice;if(!plan)return;
      const elapsed=now-plan.start,row=plan.rows[plan.index];
      if(plan.phase===0&&row&&elapsed>=row.time){
        plan.until=elapsed+row.length+750;plan.phase=1;plan.active=true;
        state.events.push({kind:'play',time:now-state.start,cue:row.cue});
      }else if(plan.phase===1&&elapsed>plan.until){plan.index++;plan.phase=0;plan.active=false;}
    }
    firstMissionEncounter(id,bounds,pool,now=0) {
      const source=this.data.missionSource,scaled=n=>Math.trunc(this.firstMissionRandom()*n/32768);
      const sizes={0:[3006,54,208],1:[4249,96,131],2:[4231,80,109],3:[3000,112,95],4:[3001,162,43],5:[4239,128,132],6:[4232,112,92],7:[3008,60,54],8:[4240,35,49],9:[3007,194,59],10:[3004,175,118],11:[3005,213,53],12:[4243,177,209],13:[3003,238,50],14:[3002,202,106]};
      const [bitmap,width,height]=sizes[id],halfW=Math.trunc(width/2),halfH=Math.trunc(height/2);
      const [left,top,right,bottom]=bounds;
      const state={id,bitmap,width,height,bounds:bounds.slice(),start:now,last:now,phase:1,done:false,removed:false,events:[],flip:false,nextMove:now};
      if(id===4){
        Object.assign(state,{pool,shrinking:scaled(2)!==0,phase:0,visible:false,x:0,y:0,phaseClock:now,
          phaseDuration:0,meltDuration:0,starfieldDivisor:5,bankFrame:0,preparation:0,meltRequests:[],meltVersion:0});return state;
      }
      if(id===1){
        const spores=source.plantController.spores;
        Object.assign(state,{pool,phase:0,visible:false,x:0,y:0,sporeOrigin:spores.origin.slice(),sporeVelocity:spores.velocityRect.slice(),
          particles:[],activeSpores:spores.count,previousActiveSpores:0,sporeMask:new Uint8Array(spores.size[0]*spores.size[1]),sporeVisible:false});
        state.particles=Array.from({length:spores.count},()=>this.firstMissionPlantParticle(state));return state;
      }
      if(id===14){
        Object.assign(state,{pool,preparation:0,visible:false,x:0,y:0,shots:0,shotDeadline:0,projectiles:[],activeProjectiles:[null,null],
          beamRequests:[],beamActive:false,beamFired:false,target:source.battlecruiserController.target.slice()});return state;
      }
      if(id===2){
        state.sourceFlip=scaled(2)!==0;state.pool=pool;state.preparation=0;state.visible=false;state.x=0;state.y=0;
        state.starfieldDivisor=source.redHumanoidController.starfieldDivisor.minimum;return state;
      }
      if(id===5){
        state.pool=pool;state.preparation=0;state.visible=false;state.x=0;state.y=0;
        state.starfieldDivisor=source.energyHandController.starfieldDivisor;return state;
      }
      if(id===6){
        state.sourceFlip=scaled(2)!==0;state.pool=pool;state.preparation=0;state.visible=false;state.x=0;state.y=0;return state;
      }
      if(id===7){
        //7:05d7 consumes the choice even though its branch flips each image
        //and mask twice in the same direction before preparing the banks.
        state.doubleFlip=scaled(2)!==0;state.pool=pool;state.preparation=0;state.visible=false;state.x=0;state.y=0;return state;
      }
      if(id===10){state.pool=pool;state.preparation=0;state.visible=false;state.x=0;state.y=0;return state;}
      let slots=[],range=45000,tail=0;
      const next=()=>this.firstMissionNext(pool)&0x3fff;
      const point=rect=>[rect[0]+scaled(rect[2]-rect[0]),rect[1]+scaled(rect[3]-rect[1])];
      if(id===0){
        state.step=scaled(2)===0?4:-4;state.x=state.step>0?left-width:right+width;
        state.y=bottom-Math.trunc(height/8)-height;state.baseY=state.y;
        range=Math.trunc((right-left)*25/4);if(range>1000)range-=1000;
        const extra=scaled(4)===0,count=1+scaled(2);
        slots=Array.from({length:count},next);if(extra)slots.push(15);
      }else if(id===8){
        const controller=source.greenFaceController,count=1+scaled(2),extra=scaled(2);
        slots=Array.from({length:count},next);if(extra)slots.push(controller.optionalSlots[0]);
        state.stamps=[];state.phase=1;state.starfieldDivisor=controller.starfieldDivisor;
      }else if(id===9){
        state.baseY=top+scaled(bottom-top-height-20);scaled(2); //5:0269 forces the consumed heading draw to zero.
        state.x=left-width;state.y=state.baseY;state.step=4;
        range=Math.trunc((right-left)*25/4);tail=1000;
        slots=Array.from({length:1+scaled(2)},next);
      }else if(id===3||id===13){
        //23 expands Y outward;40 shrinks Y inward. Their otherwise similar
        //controllers must not share a guessed endpoint-height rectangle.
        const expanded=[left-halfW,top+(id===13?-halfH:halfH),right+halfW,bottom+(id===13?halfH:-halfH)];
        const p0=point(expanded),p3=point(expanded);
        p0[0]=expanded[0];p3[0]=expanded[2];
        if(id===13||scaled(2)!==0){[p0[0],p3[0]]=[p3[0],p0[0]];state.flip=id===3;}
        const middle=Math.trunc((p0[0]+p3[0])/2);
        state.controls=[p0,[middle,p0[1]],[middle,p3[1]],p3];state.path=this.firstMissionCurve(state.controls);
        state.x=state.path[0][0]-halfW;state.y=state.path[0][1]-halfH;
        const count=1+scaled(2),extra=scaled(4)===0,more=scaled(2)!==0;
        slots=Array.from({length:count},next);
        if(extra)slots.push(source.shipControllers[id===3?'romulan':'klingon'].optionalSlots[scaled(2)]);
        if(more)slots.push(6);tail=2000;
      }else if(id===11){
        //9:0161 initializer consumes BOTH target draws, including zero-heightY.
        state.target=point([Math.trunc(width/3),halfH,width-Math.trunc(width/8),halfH]);
        const y=top+scaled(bottom-top-height-20)+halfH;
        state.from=[left-halfW,y];state.to=[right+halfW,y];
        if(scaled(2)!==0){[state.from,state.to]=[state.to,state.from];state.flip=true;state.target[0]=width-state.target[0]-1;}
        state.x=state.from[0]-halfW;state.y=state.from[1]-halfH;
        slots=source.planetKillerController.slots.slice();
        const shorter=scaled(5)+1;if(shorter<4)slots.length=shorter;
        let insert=scaled(slots.length)+1;if(insert===slots.length-1)insert=slots.length;
        slots.splice(insert,0,next());
        state.beamRequests=[];state.beamActive=false;
      }else if(id===12){
        state.x=Math.trunc((left+right)/2)-halfW;
        state.y=(bottom-top<height?top+halfH:bottom-halfH)-halfH;
        const count=1+scaled(2),extra=scaled(4)===0,more=scaled(2)!==0;
        slots=Array.from({length:count},next);
        if(extra)slots.push(source.encounterAudio.balokOptionalSlots[scaled(2)]);
        if(more)slots.push(source.encounterAudio.balokOptionalSlots[2]);tail=2000;
      }
      state.voice=this.firstMissionEncounterTimeline(slots,slots.map((_,i)=>id===11?1500+i*4000:this.firstMissionRange(range)),now);
      state.duration=state.voice.duration+tail;
      if(id===8){
        if(state.duration<45000)state.duration+=this.firstMissionRange(45000-state.duration);
        this.firstMissionEncounterSound(state,now); //10:038f's second24.Time after cue initialization.
      }
      if(id===11){
        state.duration=Math.trunc(state.voice.duration*(right-left+width)/Math.trunc((right-left)*3/4));
        state.beamIndex=state.voice.rows.findIndex(row=>row.slot===16);
      }
      return state;
    }
    firstMissionMotionDistance(a,b) {
      return (Math.abs((b[0]-a[0])<<16>>16)+Math.abs((b[1]-a[1])<<16>>16))&65535;
    }
    firstMissionMotionInterpolate(a,b,fraction) {
      return a.map((n,i)=>(n+Math.trunc(((b[i]-n)<<16>>16)*fraction/65535))<<16>>16);
    }
    firstMissionMotionCreate(bounds,now) {
      const point=()=>[0,1].map(i=>bounds[i]+Math.trunc(this.firstMissionRandom()*(bounds[i+2]-bounds[i])/32768));
      const [start,target,filter,follow]=Array.from({length:4},point);
      return {bounds:bounds.slice(),start,target,raw:start.slice(),filter,follow,
        duration:this.firstMissionMotionDistance(start,target)*1000>>>7,startTime:now,stopped:false,fast:false};
    }
    firstMissionMotionFast(state) {
      state.fast=true;state.duration=this.firstMissionMotionDistance(state.start,state.target)*1000>>>6;
    }
    firstMissionMotionTick(state,now) {
      const elapsed=(now-state.startTime)>>>0;
      if(elapsed<state.duration)state.raw=this.firstMissionMotionInterpolate(state.start,state.target,Math.trunc(elapsed*65535/state.duration));
      else if(state.stopped)state.raw=state.target.slice();
      else {
        state.start=state.target.slice();state.raw=state.target.slice();
        state.target=[0,1].map(i=>state.bounds[i]+Math.trunc(this.firstMissionRandom()*(state.bounds[i+2]-state.bounds[i])/32768));
        state.duration=this.firstMissionMotionDistance(state.start,state.target)*1000>>>(state.fast?6:7);state.startTime=now;
      }
      state.filter=this.firstMissionMotionInterpolate(state.filter,state.raw,0x3000);
      const distance=this.firstMissionMotionDistance(state.filter,state.follow);
      if(distance)state.follow=this.firstMissionMotionInterpolate(state.follow,state.filter,Math.min(Math.trunc(0x7fff8/distance)&65535,0x1800));
      return state.fast?state.raw:state.follow;
    }
    firstMissionLinear(start,end,count) {
      const steps=start.map((n,i)=>Math.trunc(((end[i]-n)<<16>>16)*65536/count));
      return Array.from({length:count},(_,i)=>start.map((n,axis)=>((n*65536+i*steps[axis])|0)>>16));
    }
    firstMissionStationFrame(state,index) {
      const source=this.data.missionSource.stationController,rect=source.frameRects[index];
      state.bitmap=source.imageBank[index];state.width=rect[2]-rect[0];state.height=rect[3]-rect[1];state.bankFrame=index;
    }
    firstMissionStationInitialize(state,now) {
      const source=this.data.missionSource.stationController,[left,top,right,bottom]=state.bounds;
      const scaled=count=>Math.trunc(this.firstMissionRandom()*count/32768);
      const center=[left+Math.trunc((right-left)/2),top+Math.trunc((bottom-top)/2)];
      const end=[left+scaled(right-left),top+scaled(bottom-top)];
      const side=scaled(4);if(side===0)end[0]=left;else if(side===1)end[0]=right;else if(side===2)end[1]=top;else end[1]=bottom;
      const middle=center.map((n,i)=>n+Math.trunc((end[i]-n)/8));
      state.path=[...this.firstMissionLinear(center,middle,source.growthPoints),middle,
        ...this.firstMissionLinear(middle,end,source.flightPoints),end].map(point=>point.slice());
      state.path.forEach((point,i)=>{
        const rect=source.frameRects[Math.min(i,source.frameRects.length-1)];
        point[0]-=Math.trunc((rect[2]-rect[0])/2);point[1]-=Math.trunc((rect[3]-rect[1])/2);
        if(i<source.frameRects.length)point[0]&=-source.alignGrowthX;
      });
      const slots=Array.from({length:1+scaled(2)},()=>this.firstMissionNext(state.pool)&0x3fff);
      state.voice=this.firstMissionEncounterTimeline(slots,slots.map(()=>this.firstMissionRange(source.cueOffsetRange)),now);
      state.duration=Math.max(source.minimumMilliseconds,state.voice.duration+source.tailMilliseconds[0]+scaled(source.tailMilliseconds[1]-source.tailMilliseconds[0]));
      state.motionDuration=state.duration;state.motionStart=now;state.phase=2;state.visible=true;
      [state.x,state.y]=state.path[0];this.firstMissionStationFrame(state,0);
    }
    firstMissionAmoebaFrame(state,index) {
      const source=this.data.missionSource.amoebaController,rect=source.frameRects[index];
      const middle=[state.x+Math.trunc(state.width/2),state.y+Math.trunc(state.height/2)];
      state.bitmap=source.imageBanks[state.sourceFlip?1:0][index];state.bankFrame=index;
      state.width=rect[2]-rect[0];state.height=rect[3]-rect[1];
      state.x=middle[0]-Math.trunc(state.width/2);state.y=middle[1]-Math.trunc(state.height/2);
    }
    firstMissionAmoebaInitialize(state,now) {
      const source=this.data.missionSource.amoebaController,[left,top,right,bottom]=state.bounds;
      const scaled=n=>Math.trunc(this.firstMissionRandom()*n/32768),last=source.frameRects.at(-1);
      const half=[Math.trunc(last[2]/2),Math.trunc(last[3]/2)];
      state.motion=this.firstMissionMotionCreate([left+half[0],top+half[1],right-half[0],bottom-half[1]],now);
      if(scaled(8)!==0)this.firstMissionMotionFast(state.motion);
      const end=this.firstMissionMotionTick(state.motion,now).slice(),center=[left+Math.trunc((right-left)/2),top+Math.trunc((bottom-top)/2)];
      state.growth=[...this.firstMissionLinear(center,end,source.growthFrames-1),end];
      this.firstMissionAmoebaFrame(state,0);state.x=center[0]-Math.trunc(state.width/2);state.y=center[1]-Math.trunc(state.height/2);
      const slots=[],times=[];
      if(scaled(2)!==0)slots.push(source.optionalSlots[scaled(2)]);
      slots.push(...source.fixedSlots.slice(0,scaled(source.fixedSlots.length+1)));
      slots.forEach((_,i)=>times.push(2000+i*3000));
      const count=1+scaled(2);
      for(let i=0;i<count;i++){slots.push(this.firstMissionNext(state.pool)&0x3fff);times.push(this.firstMissionRange(source.cueOffsetRange));}
      state.voice=this.firstMissionEncounterTimeline(slots,times,now);state.duration=state.voice.duration+source.tailMilliseconds;
      this.firstMissionEncounterSound(state,now);state.motionStart=now;state.phase=2;state.visible=true;
    }
    firstMissionHandFrame(state,index) {
      const source=this.data.missionSource.energyHandController,normal=index>=source.frameRects.length;
      const size=normal?source.normalImage.size:source.frameRects[index].slice(2);
      const center=[state.x+Math.trunc(state.width/2),state.y+Math.trunc(state.height/2)];
      state.bitmap=normal?source.normalImage.bitmap:source.imageBank[index];state.bankFrame=index;
      [state.width,state.height]=size;state.x=center[0]-Math.trunc(state.width/2);state.y=center[1]-Math.trunc(state.height/2);
    }
    firstMissionHandInitialize(state,now) {
      const source=this.data.missionSource.energyHandController,[left,top,right,bottom]=state.bounds;
      const scaled=n=>Math.trunc(this.firstMissionRandom()*n/32768),first=source.frameRects[0];
      const half=[Math.trunc(first[2]/2),Math.trunc(first[3]/2)],motionBounds=[left+half[0],top+half[1],right-half[0],bottom-half[1]];
      state.from=[motionBounds[0]+scaled(motionBounds[2]-motionBounds[0]),motionBounds[1]+scaled(motionBounds[3]-motionBounds[1])];
      state.motion=this.firstMissionMotionCreate(motionBounds,now);if(scaled(8)!==0)this.firstMissionMotionFast(state.motion);
      state.to=this.firstMissionMotionTick(state.motion,now).slice();
      state.x=state.from[0]-Math.trunc(state.width/2);state.y=state.from[1]-Math.trunc(state.height/2);this.firstMissionHandFrame(state,0);
      const slots=[];if(scaled(4)===0)slots.push(source.optionalSlots[scaled(2)]);if(scaled(3)===0)slots.push(source.optionalSlots[2]);
      const count=1+scaled(2);for(let i=0;i<count;i++)slots.push(this.firstMissionNext(state.pool)&0x3fff);
      state.voice=this.firstMissionEncounterTimeline(slots,slots.map(()=>this.firstMissionRange(source.cueOffsetRange)),now);state.duration=state.voice.duration;
      if(state.duration<source.extendDurationBelow)state.duration+=this.firstMissionRange(source.extendDurationBelow-state.duration);
      state.motionStart=now;state.phase=3;state.visible=true;
    }
    firstMissionRedFrame(state,index,normal=false) {
      const source=this.data.missionSource.redHumanoidController;
      const size=normal?source.normalImage.size:source.frameRects[index].slice(2);
      const center=[state.x+Math.trunc(state.width/2),state.y+Math.trunc(state.height/2)];
      state.bitmap=normal?source.normalImage.bitmap:source.imageBanks[state.sourceFlip?1:0][index];state.bankFrame=index;
      [state.width,state.height]=size;state.x=center[0]-Math.trunc(state.width/2);state.y=center[1]-Math.trunc(state.height/2);
    }
    firstMissionRedVoice(state,now) {
      const source=this.data.missionSource.redHumanoidController,scaled=n=>Math.trunc(this.firstMissionRandom()*n/32768);
      const count=1+scaled(2),extra=scaled(4)===0,more=scaled(2)!==0;
      const slots=Array.from({length:count},()=>this.firstMissionNext(state.pool)&0x3fff);
      if(extra)slots.push(source.optionalSlots[scaled(2)]);if(more)slots.push(source.optionalSlots[2]);
      state.voice=this.firstMissionEncounterTimeline(slots,slots.map(()=>this.firstMissionRange(source.cueOffsetRange)),now);
      state.duration=Math.max(source.minimumMilliseconds,state.voice.duration+source.tailMilliseconds);state.phase=2;
    }
    firstMissionRedInitialize(state,now) {
      const source=this.data.missionSource.redHumanoidController,[left,top,right,bottom]=state.bounds,last=source.frameRects.at(-1);
      const half=[Math.trunc(last[2]/2),Math.trunc(last[3]/2)];
      state.motion=this.firstMissionMotionCreate([left+half[0],top+half[1],right-half[0],bottom-half[1]],now);
      const end=this.firstMissionMotionTick(state.motion,now).slice(),center=[left+Math.trunc((right-left)/2),top+Math.trunc((bottom-top)/2)];
      state.growth=[...this.firstMissionLinear(center,end,source.frameRects.length-1),end];
      this.firstMissionRedFrame(state,0);state.x=center[0]-Math.trunc(state.width/2);state.y=center[1]-Math.trunc(state.height/2);
      state.motionStart=now;state.phase=3;state.visible=true;
    }
    firstMissionTholianFrame(state,index,animated=false) {
      const source=this.data.missionSource.tholianController;
      const size=animated?source.images[index].size:source.frameRects[index].slice(2);
      const center=[state.x+Math.trunc(state.width/2),state.y+Math.trunc(state.height/2)];
      state.bitmap=animated?source.images[index].bitmap:source.imageBank[index];state.bankFrame=index;
      [state.width,state.height]=size;state.x=center[0]-Math.trunc(state.width/2);state.y=center[1]-Math.trunc(state.height/2);
    }
    firstMissionTholianInitialize(state,now) {
      const source=this.data.missionSource.tholianController,[left,top,right,bottom]=state.bounds;
      const scaled=n=>Math.trunc(this.firstMissionRandom()*n/32768),last=source.frameRects.at(-1);
      const half=[Math.trunc(last[2]/2),Math.trunc(last[3]/2)];
      state.motion=this.firstMissionMotionCreate([left+half[0],top+half[1],right-half[0],bottom-half[1]],now);
      const end=this.firstMissionMotionTick(state.motion,now).slice(),center=[left+Math.trunc((right-left)/2),top+Math.trunc((bottom-top)/2)];
      state.growth=[...this.firstMissionLinear(center,end,source.frameRects.length-1),end];
      this.firstMissionTholianFrame(state,0);state.x=center[0]-Math.trunc(state.width/2);state.y=center[1]-Math.trunc(state.height/2);
      const count=1+scaled(2),extra=scaled(4)===0,more=scaled(2)!==0;
      const slots=Array.from({length:count},()=>this.firstMissionNext(state.pool)&0x3fff);
      if(extra)slots.push(source.optionalSlots[0]);if(more)slots.push(source.optionalSlots[1]);
      state.voice=this.firstMissionEncounterTimeline(slots,slots.map(()=>this.firstMissionRange(source.cueOffsetRange)),now);
      state.duration=state.voice.duration+source.tailMilliseconds;this.firstMissionEncounterSound(state,now);
      state.motionStart=now;state.phase=2;state.visible=true;
    }
    firstMissionPlantParticle(state) {
      const source=this.data.missionSource.plantController.spores,scaled=n=>Math.trunc(this.firstMissionRandom()*n/32768);
      const [x,y]=state.sporeOrigin,[left,top,right,bottom]=state.sporeVelocity;
      //36:0000: current,previous,colour,age,velocity,drift limit,lifetime.
      return [x,y,x,y,5,0,left+scaled(right-left),top+scaled(bottom-top),
        source.driftSteps[0]+scaled(source.driftSteps[1]-source.driftSteps[0]),source.lifetime[0]+scaled(source.lifetime[1]-source.lifetime[0])];
    }
    firstMissionPlantParticleActive(particle) {
      const [width,height]=this.data.missionSource.plantController.spores.size;
      return particle[5]<particle[9]&&particle[2]>=0&&particle[2]<width&&particle[3]>=0&&particle[3]<height;
    }
    firstMissionPlantSpores(state) {
      const source=this.data.missionSource.plantController.spores,[width,height]=source.size;
      const inside=(x,y)=>x>=0&&x<width&&y>=0&&y<height,wrap=n=>n<<16>>16;
      const scaled=n=>Math.trunc(this.firstMissionRandom()*n/32768);
      //35.Time draws49's persistent mask BEFORE advancing36. Erasure and
      //drawing are interleaved per particle, including newly inactive slots.
      for(let i=0;i<Math.max(state.activeSpores,state.previousActiveSpores);i++){
        const p=state.particles[i];if(inside(p[2],p[3]))state.sporeMask[p[3]*width+p[2]]=0;
        if(i<state.activeSpores&&this.firstMissionPlantParticleActive(p)&&inside(p[0],p[1]))state.sporeMask[p[1]*width+p[0]]=1;
      }
      for(let i=0;i<state.activeSpores;i++){
        let p=state.particles[i];if(!this.firstMissionPlantParticleActive(p))p=state.particles[i]=this.firstMissionPlantParticle(state);
        p[2]=p[0];p[3]=p[1];if(p[5]<p[8]){p[0]=wrap(p[0]+p[6]);p[1]=wrap(p[1]+p[7]);}
        p[0]=wrap(p[0]+scaled(source.jitter[0]*2+1)-source.jitter[0]);p[1]=wrap(p[1]+scaled(source.jitter[1]*2+1)-source.jitter[1]);p[5]=(p[5]+1)&65535;
      }
      state.previousActiveSpores=state.activeSpores;
    }
    firstMissionPlantInitialize(state,now) {
      const source=this.data.missionSource.plantController,spores=source.spores,scaled=n=>Math.trunc(this.firstMissionRandom()*n/32768);
      const [left,top,right,bottom]=state.bounds,halfW=Math.trunc(state.width/2),halfH=Math.trunc(state.height/2);
      //27:GetRandomPoint consumes the zero-height Y draw as well.
      state.from=[left+halfW+scaled(right-left-state.width),bottom+halfH+scaled(0)];
      state.to=[state.from[0],state.from[1]-halfH-scaled(halfH)];state.flower=source.flower.slice();
      if(Math.trunc((left+right)/2)<state.from[0]){
        state.flip=true;state.flower[0]=state.width-state.flower[0]-1;state.sporeOrigin[0]=spores.size[0]-state.sporeOrigin[0]-1;
        const [x0,y0,x1,y1]=state.sporeVelocity;state.sporeVelocity=[-x1,y0,-x0,y1];
        state.particles=Array.from({length:spores.count},()=>this.firstMissionPlantParticle(state));
      }
      state.x=state.from[0]-halfW;state.y=state.from[1]-halfH;state.visible=true;
      const count=1+scaled(2),extra=scaled(4)!==0,total=count+(extra?source.optionalSlots.length:0);
      const times=Array.from({length:total},()=>this.firstMissionRange(source.cueOffsetRange));
      const slots=Array.from({length:count},()=>this.firstMissionNext(state.pool)&0x3fff);
      if(extra){slots.push(...source.optionalSlots);times[count]=Math.max(times[count],5000);times[count+1]=times[count]+1;}
      state.voice=this.firstMissionEncounterTimeline(slots,times,now);state.duration=state.voice.duration+source.tailMilliseconds;
      state.sporeCueIndex=state.voice.rows.findIndex(row=>row.slot===source.triggerSlot)&65535;
      if(extra){state.arrival=state.voice.rows[state.sporeCueIndex].time;state.duration=Math.max(state.duration,state.arrival+source.minimumBurstMarginMilliseconds);}
      else state.arrival=Math.trunc(state.duration/2)+this.firstMissionRange(Math.trunc(state.duration/4));
      state.motionStart=now;state.phase=1;
    }
    firstMissionPlantTick(state,now) {
      const spores=this.data.missionSource.plantController.spores,elapsed=now-state.motionStart;
      if(state.phase===0)this.firstMissionPlantInitialize(state,now);
      else if(state.phase===1||state.phase===2){
        if(elapsed>=state.duration){state.phase=4;state.removed=true;state.sporeVisible=false;}
        else if(state.phase===1){
          if(state.voice.active&&state.voice.index===state.sporeCueIndex){state.sporeDeadline=elapsed+spores.burstMilliseconds;state.nextSpore=elapsed;state.sporeVisible=true;state.phase=2;}
          else if(elapsed<state.arrival){
            const point=this.firstMissionMotionInterpolate(state.from,state.to,Math.trunc(elapsed*65535/state.arrival));state.x=point[0]-Math.trunc(state.width/2);state.y=point[1]-Math.trunc(state.height/2);
          }
        }else if(elapsed<state.sporeDeadline){if(elapsed>state.nextSpore){this.firstMissionPlantSpores(state);state.nextSpore=elapsed+spores.stepMilliseconds;}}
        else {state.phase=3;state.sporeDeadline=elapsed+spores.decayMilliseconds;}
      }else if(state.phase===3){
        if(elapsed<state.sporeDeadline){
          state.activeSpores=Math.min(spores.count,Math.trunc(spores.decayCountPerSecond*(state.sporeDeadline-elapsed)/1000));
          if(elapsed>state.nextSpore){this.firstMissionPlantSpores(state);state.nextSpore=elapsed+spores.stepMilliseconds;}
        }else {state.sporeVisible=false;state.phase=4;}
      }else if(state.phase===4&&elapsed>state.duration)state.done=true;
    }
    firstMissionCruiserInitialize(state,now) {
      const source=this.data.missionSource.battlecruiserController,scaled=n=>Math.trunc(this.firstMissionRandom()*n/32768),slots=[];
      if(scaled(2)!==0)slots.push(source.slots[scaled(2)]);
      let count=scaled(2)===0?4:scaled(5);const linked=count>=2;if(linked)count=4;
      slots.push(...source.slots.slice(2,2+count));
      const times=slots.map((_,i)=>source.initialCueMilliseconds+i*source.cueStepMilliseconds);
      if(linked)times[times.length-1]=times[times.length-2]+1;
      const extra=1+scaled(2);
      for(let i=0;i<extra;i++){slots.push(this.firstMissionNext(state.pool)&0x3fff);times.push(this.firstMissionRange((times[times.length-1]||0)+6000));}
      const rows=slots.map((slot,i)=>({slot,time:times[i]})).sort((a,b)=>a.time-b.time);
      let next=0;for(const row of rows){row.time=Math.max(row.time,next);next=row.time+source.minimumCueGapMilliseconds;}
      state.slotCount=slots.length;state.voice=this.firstMissionEncounterTimeline(rows.map(row=>row.slot),rows.map(row=>row.time),now);
      state.duration=state.voice.duration+source.tailMilliseconds;state.voiceStart=now;state.cursor=1;
      //Original indices are unsigned16. Missing65535 participates in the
      //controller's comparisons; converting it to JavaScript -1 changes exits.
      state.beamIndex=state.voice.rows.findIndex(row=>row.slot===source.beamSlot)&65535;
      state.photonIndex=state.voice.rows.findIndex(row=>row.slot===4)&65535;
      this.firstMissionEncounterSound(state,now);state.phase=2;
    }
    firstMissionCruiserFrame(state,index) {
      const source=this.data.missionSource.battlecruiserController,rect=source.frameRects[index];
      state.width=rect[2]-rect[0];state.height=rect[3]-rect[1];state.bankFrame=index;
      state.bitmap=source.imageBanks[state.side?0:1][index];
      state.x=state.path[index][0]-Math.trunc(state.width/2);state.y=state.path[index][1]-Math.trunc(state.height/2);
    }
    firstMissionCruiserFire(state,now) {
      const source=this.data.missionSource.battlecruiserController.projectile;
      if(state.shots>=source.maximum||now<=state.shotDeadline)return;
      const [left,top,right,bottom]=state.bounds,middle=[Math.trunc((left+right)/2),Math.trunc((top+bottom)/2)];
      const edge=this.firstMissionRandom()*2/32768>=1?right:left,start=[edge,middle[1]],target=[edge,bottom+2*(bottom-top)];
      const motion=this.firstMissionMotionCreate(state.bounds,now);
      //52 resets6 after its eight constructor draws.27:GetPosition supplies
      //the full viewport center, and52 keeps top-left sprite anchoring.
      Object.assign(motion,{start,target,follow:middle.slice(),filter:start.map((n,i)=>Math.trunc(((n+middle[i])<<16>>16)/2)),duration:source.durationMilliseconds,stopped:true});
      const shot={index:state.projectiles.length,motion,x:0,y:0,phase:0,done:false,soundPhase:0,frame:0};
      state.projectiles.push(shot);state.activeProjectiles[state.activeProjectiles[0]?1:0]=shot;state.shots++;state.shotDeadline=now+source.spacingMilliseconds;
    }
    firstMissionCruiserProjectiles(state,now) {
      const source=this.data.missionSource.battlecruiserController.projectile,[left,top,right,bottom]=state.bounds,[width,height]=source.imageSize;
      for(let slot=0;slot<state.activeProjectiles.length;slot++){
        const shot=state.activeProjectiles[slot];if(!shot)continue;
        if(shot.soundPhase===0){state.projectileSoundStart=now;state.events.push({kind:'play',time:now-state.start,cue:source.cue});shot.soundPhase=1;}
        else if(shot.soundPhase===1&&now-state.projectileSoundStart>this.data.missionSource.soundLengths.milliseconds[source.cue])shot.soundPhase=2;
        if(shot.phase===0){shot.motion.startTime=now;[shot.x,shot.y]=this.firstMissionMotionTick(shot.motion,now);shot.phase=1;}
        else if(shot.phase===1){
          shot.frame=(now>>>6)%source.frames.length;[shot.x,shot.y]=this.firstMissionMotionTick(shot.motion,now);
          if(!(shot.x<right&&shot.x+width>left&&shot.y<bottom&&shot.y+height>top))shot.phase=2;
        }else if(shot.phase===2){shot.done=true;state.activeProjectiles[slot]=null;}
      }
    }
    firstMissionCruiserTick(state,now) {
      const source=this.data.missionSource.battlecruiserController,[left,top,right,bottom]=state.bounds;
      this.firstMissionCruiserProjectiles(state,now);
      const oldBeam=state.beamActive;
      if(!state.beamFired&&state.voice?.active&&state.voice.index===state.beamIndex){state.beamActive=true;state.beamFired=true;state.beamStart=now;}
      if(state.beamActive&&now>state.beamStart+source.beamMilliseconds)state.beamActive=false;
      if(state.phase===1){if(++state.preparation>source.preparationSteps)this.firstMissionCruiserInitialize(state,now);}
      else if(state.phase===2){
        state.side=Math.trunc(this.firstMissionRandom()*2/32768);
        const center=[Math.trunc((left+right)/2),Math.trunc((top+bottom)/2)];
        const from=[center[0],center[1]+Math.trunc((bottom-top)/4)],to=[center[0]+(state.side?-source.target[0]:source.target[0]),top];
        state.path=[...this.firstMissionLinear(from,to,source.frameRects.length-1),to];this.firstMissionCruiserFrame(state,0);
        state.visible=true;state.motionStart=now;state.phase=3;
      }else if(state.phase===3){
        const age=now-state.motionStart;
        if(age<source.growthMilliseconds){
          if(state.photonIndex!==65535&&state.voice.index>=state.photonIndex)this.firstMissionCruiserFire(state,now);
          this.firstMissionCruiserFrame(state,Math.trunc(age*source.frameRects.length/source.growthMilliseconds));
        }else {state.visible=false;state.phase=4;}
      }else if(state.phase===4){
        if(state.cursor>=state.slotCount&&now-state.voiceStart>=state.duration){if(!state.activeProjectiles.some(Boolean))state.phase=5;}
        else if(state.voice.index>state.cursor){
          const index=state.voice.index;state.cursor++;
          if(state.photonIndex>=index||(state.photonIndex+4<index&&state.beamIndex>=index&&state.photonIndex!==65535)
            ||(state.beamIndex+1<index&&state.beamIndex!==65535)||(state.photonIndex<=index&&state.photonIndex!==65535&&state.shots<1))state.phase=2;
        }
      }else if(state.phase===5)state.done=true;
      if(oldBeam!==state.beamActive)state.beamRequests.push({time:now-state.start,active:state.beamActive,target:[state.x+state.target[0],state.y+state.target[1]]});
    }
    firstMissionMeltCommands(bounds,level,resolution,seed=1) {
      const f=Math.fround,operations=[{rect:bounds.slice(),color:[0,0,0],origin:[0,0]}];
      for(let i=resolution-1;i>=0;i--){
        const value=f(f(level/65535*2)-Math.sqrt(f(i/(resolution-1))));
        const shade=value>1?65535:value<0?0:Math.trunc(value*65535),origin=[];
        for(let axis=0;axis<2;axis++){seed=(Math.imul(seed,0x15a4e35)+1)>>>0;origin.push((seed>>>16&32767)%64);}
        const x=Math.trunc(Math.trunc((bounds[2]-bounds[0])*(resolution-i-1)/resolution)/2),
          y=Math.trunc(Math.trunc((bounds[3]-bounds[1])*(resolution-i-1)/resolution)/2);
        const rect=[bounds[0]+x,bounds[1]+y,bounds[2]-x,bounds[3]-y].map((v,a)=>v-origin[a%2]);
        operations.push({rect,color:[shade,shade,shade],origin});
      }
      return {operations,finalRandom:seed};
    }
    firstMissionMeltMask(width,height,commands,lookup=this.data.missionSource.enterpriseController.melt.brushes) {
      if(!this.missionBrushes||this.missionBrushLookup!==lookup){
        const patterns=lookup.patterns.map(s=>Array.from({length:8},(_,i)=>parseInt(s.slice(i*2,i*2+2),16)));
        this.missionBrushes=Array.from({length:16384},(_,i)=>patterns[parseInt(lookup.indices.slice(i*4,i*4+4),16)]);
        this.missionBrushLookup=lookup;
      }
      const pixels=new Uint8Array(width*height);let previous=[0,0];
      for(const op of commands){
        const rect=op.rect.map((v,i)=>v+op.origin[i%2]),mod=n=>(n%8+8)%8;
        const phaseX=mod(previous[0]-rect[0]),phaseY=mod(previous[1]);previous=op.origin;
        const tile=this.missionBrushes[(phaseY*8+phaseX)*256+(op.color[0]>>>8)];
        for(let y=Math.max(0,rect[1]);y<Math.min(height,rect[3]);y++)
          for(let x=Math.max(0,rect[0]);x<Math.min(width,rect[2]);x++)pixels[y*width+x]=+(!!(tile[y%8]&(128>>(x%8))));
      }
      return pixels;
    }
    firstMissionEnterpriseMelt(state,now,level) {
      const source=this.data.missionSource.enterpriseController.melt,rect=[0,0,162,43];
      state.meltRequests.push({time:now-state.start,level,resolution:source.resolution,minimumChange:source.minimumChange,rect});
      const commands=this.firstMissionMeltCommands(rect,level,source.resolution,this.firstMissionMeltSeed??source.librarySeed);
      this.firstMissionMeltSeed=commands.finalRandom;state.meltMask=this.firstMissionMeltMask(162,43,commands.operations);
      state.lastMelt=level;state.meltVersion++;
    }
    firstMissionEnterpriseFrame(state,index) {
      const bank=this.data.missionSource.enterpriseController.banks[+state.shrinking],rect=bank.rects[index];
      const center=[state.x+Math.trunc(state.width/2),state.y+Math.trunc(state.height/2)];
      state.bitmap=bank.images[index];state.bankFrame=index;state.width=rect[2];state.height=rect[3];
      state.x=center[0]-Math.trunc(state.width/2);state.y=center[1]-Math.trunc(state.height/2);
    }
    firstMissionEnterpriseTick(state,now) {
      const source=this.data.missionSource.enterpriseController,age=now-state.phaseClock,
        scaled=n=>Math.trunc(this.firstMissionRandom()*n/32768);
      if(state.phase===0){state.phase=1;state.phaseClock=now;state.phaseDuration=source.preparationMilliseconds;}
      else if(state.phase===1||state.phase===2){
        if(age<source.preparationMilliseconds)state.starfieldDivisor=15+Math.trunc(age*85/(8000-age));
        if(state.phase===1){if(++state.preparation>source.preparationSteps)state.phase=2;}
        else if(age>=source.preparationMilliseconds){
          state.starfieldDivisor=100;const slots=[];
          if(scaled(4)===0)slots.push(source.optionalSlots[scaled(2)]);
          const fixed=scaled(2);slots.push(...source.fixedSlots.slice(0,fixed));
          const times=slots.map((_,i)=>2000+i*2000),more=1+scaled(2);
          for(let i=0;i<more;i++){slots.push(this.firstMissionNext(state.pool)&0x3fff);times.push(this.firstMissionRange(source.cueOffsetRange));}
          state.voice=this.firstMissionEncounterTimeline(slots,times,now);
          state.phaseDuration=state.voice.duration;state.meltDuration=Math.min(source.melt.maximumMilliseconds,Math.trunc(state.phaseDuration*3/4));state.phase=3;
        }
      }else if(state.phase===3){
        const [l,t,r,b]=state.bounds;let box=[l+81,t+21,r-81,b-21],end;
        if(state.shrinking){
          end=[box[0]+Math.trunc((box[2]-box[0])/2),box[1]+Math.trunc((box[3]-box[1])/2)];
          const w=Math.trunc((box[2]-box[0])/2),h=Math.trunc((box[3]-box[1])/2),left=end[0]-Math.trunc(w/2),top=end[1]-Math.trunc(h/2);
          box=[left,top,left+w,top+h];
        }else {end=[Math.trunc((box[0]+box[2])/2),box[3]];box[1]=box[3]=Math.trunc((box[1]+box[3])/2);}
        const start=[box[0]+scaled(box[2]-box[0]),box[1]+scaled(box[3]-box[1])];
        state.path=[...this.firstMissionLinear(start,end,source.pathPoints-1),end];state.x=start[0]-81;state.y=start[1]-21;
        state.phaseClock=now;this.firstMissionEnterpriseMelt(state,now,0);state.phase=4;state.visible=true;
      }else if(state.phase===4){
        if(age<state.meltDuration){
          const level=Math.trunc(65535*age/state.meltDuration),delta=(state.lastMelt-level)<<16>>16;
          if(level!==state.lastMelt&&(level===0||level===65535||Math.abs(delta)>source.melt.minimumChange))this.firstMissionEnterpriseMelt(state,now,level);
        }else {state.phaseClock=now;state.phaseDuration-=state.meltDuration;state.meltMask=null;this.firstMissionEnterpriseFrame(state,0);state.phase=5;}
      }else if(state.phase===5){
        if(age<state.phaseDuration){
          if(state.shrinking)state.starfieldDivisor=-90+Math.trunc(age*75/(age+Math.trunc(state.phaseDuration/8)));
          const point=state.path[Math.trunc(age*source.pathPoints/state.phaseDuration)];state.x=point[0]-Math.trunc(state.width/2);state.y=point[1]-Math.trunc(state.height/2);
          this.firstMissionEnterpriseFrame(state,Math.trunc(age*source.banks[0].rects.length/state.phaseDuration));
        }else state.phase=6;
      }else if(state.phase===6)state.done=true;
    }
    firstMissionEncounterTick(state,now) {
      //24:+148 controls49's signed starfield velocity divisor, not this
      //encounter's callback cadence.10 stamps on every actual invocation.
      this.firstMissionEncounterSound(state,now);
      const {id,width,height,bounds}=state,[left,top,right,bottom]=bounds,elapsed=now-state.start;
      if(id===1)this.firstMissionPlantTick(state,now);
      else if(id===4)this.firstMissionEnterpriseTick(state,now);
      else if(id===14)this.firstMissionCruiserTick(state,now);
      else if(id===0||id===9){
        if(state.phase<3){
          if(now>state.nextMove){
            state.x+=state.step;
            const wave=id===0?this.data.missionSource.nomadMotion.wave:this.data.missionSource.botanyMotion.wave;
            const middle=state.x+Math.trunc(width/2);
            state.y=state.baseY+wave[Math.abs(Math.trunc(middle/8))%wave.length];state.nextMove=now+25;
          }
          if(id===0){
            if(state.phase===1&&state.x>left&&state.x<right-width&&state.y>top&&state.y<bottom-height)state.phase=2;
            else if(state.phase===2&&!(state.x>left-width&&state.x<right&&state.y>top-height&&state.y<bottom))state.phase=3;
          }else if(state.x+Math.trunc(width/2)<left-width||state.x+Math.trunc(width/2)>right+width)state.phase=3;
        }else if(elapsed>state.duration)state.done=true;
      }else if(id===2){
        const source=this.data.missionSource.redHumanoidController,age=now-state.motionStart;
        if(state.phase===1||state.phase===2){
          const interval=source.starfieldDivisor;
          if(elapsed<source.preparationMilliseconds)state.starfieldDivisor=
            interval.minimum+Math.trunc(elapsed*interval.dividend/(interval.denominator-elapsed));
          else if(state.phase===2)state.starfieldDivisor=interval.maximum;
          if(state.phase===1){if(++state.preparation>source.preparationSteps)this.firstMissionRedVoice(state,now);}
          else if(elapsed>=source.preparationMilliseconds)this.firstMissionRedInitialize(state,now);
        }else if(state.phase===3){
          if(age<source.growthMilliseconds){
            const frame=Math.trunc(age*source.frameRects.length/source.growthMilliseconds);this.firstMissionRedFrame(state,frame);
            state.x=state.growth[frame][0]-Math.trunc(state.width/2);state.y=state.growth[frame][1]-Math.trunc(state.height/2);
          }else {this.firstMissionRedFrame(state,0,true);state.phase=4;state.motion.startTime=now;}
        }else if(state.phase===4){
          if(age<state.duration){
            const point=this.firstMissionMotionTick(state.motion,now);state.x=point[0]-Math.trunc(state.width/2);state.y=point[1]-Math.trunc(state.height/2);
          }else {state.removed=true;state.phase=5;}
        }else if(state.phase===5)state.done=true;
      }else if(id===5){
        const source=this.data.missionSource.energyHandController,age=now-state.motionStart;
        if(state.phase===1){if(++state.preparation>source.preparationSteps)state.phase=2;}
        else if(state.phase===2)this.firstMissionHandInitialize(state,now);
        else if(state.phase===3){
          if(age<source.growthMilliseconds){
            this.firstMissionHandFrame(state,Math.trunc(age*source.growthDivisions/source.growthMilliseconds));
            const point=this.firstMissionMotionInterpolate(state.from,state.to,Math.trunc(age*65535/source.growthMilliseconds));
            state.x=point[0]-Math.trunc(state.width/2);state.y=point[1]-Math.trunc(state.height/2);
          }else {this.firstMissionHandFrame(state,source.frameRects.length);state.phase=4;state.motion.startTime=now;}
        }else if(state.phase===4){
          if(age<state.duration){
            const point=this.firstMissionMotionTick(state.motion,now);state.x=point[0]-Math.trunc(state.width/2);state.y=point[1]-Math.trunc(state.height/2);
          }else state.phase=5;
        }else if(state.phase===5)state.done=true;
      }else if(id===6){
        const source=this.data.missionSource.amoebaController,age=now-state.motionStart;
        if(state.phase===1){
          if(++state.preparation>source.preparationSteps)this.firstMissionAmoebaInitialize(state,now);
        }else if(state.phase===2){
          if(age<source.growthMilliseconds){
            const frame=Math.trunc(age*source.growthFrames/source.growthMilliseconds);this.firstMissionAmoebaFrame(state,frame);
            state.x=state.growth[frame][0]-Math.trunc(state.width/2);state.y=state.growth[frame][1]-Math.trunc(state.height/2);
          }else {state.phase=3;state.motion.startTime=now;}
        }else if(state.phase===3){
          if(age<state.duration){
            this.firstMissionAmoebaFrame(state,11-(Math.trunc(age/source.pulseMilliseconds)&1));
            const point=this.firstMissionMotionTick(state.motion,now);state.x=point[0]-Math.trunc(state.width/2);state.y=point[1]-Math.trunc(state.height/2);
          }else {state.removed=true;state.phase=4;}
        }else if(state.phase===4)state.done=true;
      }else if(id===7){
        const source=this.data.missionSource.tholianController,age=now-state.motionStart;
        if(state.phase===1){
          if(++state.preparation>source.preparationSteps)this.firstMissionTholianInitialize(state,now);
        }else if(state.phase===2){
          if(age<source.growthMilliseconds){
            const frame=Math.trunc(age*source.frameRects.length/source.growthMilliseconds);this.firstMissionTholianFrame(state,frame);
            state.x=state.growth[frame][0]-Math.trunc(state.width/2);state.y=state.growth[frame][1]-Math.trunc(state.height/2);
          }else {state.phase=3;state.motion.startTime=now;}
        }else if(state.phase===3){
          if(age<state.duration){
            this.firstMissionTholianFrame(state,Math.trunc(age/source.frameMilliseconds)%source.images.length,true);
            const point=this.firstMissionMotionTick(state.motion,now);state.x=point[0]-Math.trunc(state.width/2);state.y=point[1]-Math.trunc(state.height/2);
          }else {state.removed=true;state.phase=4;}
        }else if(state.phase===4)state.done=true;
      }else if(id===8){
        if(state.phase===1){
          if(elapsed>=state.duration)state.phase=2;
          else {
            const source=this.data.missionSource.greenFaceController,scaled=n=>Math.trunc(this.firstMissionRandom()*n/32768);
            const frame=scaled(source.frameCount),scale=scaled(source.scaleCount)+1,image=source.images[frame];
            const x=left+scaled(right-left)-Math.trunc(image.size[0]/2),y=top+scaled(bottom-top)-Math.trunc(image.size[1]/2);
            const [w,h]=image.bankSizes[scale-1];
            state.stamps.push({time:elapsed,frame,bitmap:image.imageBank[scale-1],rect:[x,y,x+w,y+h]});
          }
        }else if(state.phase===2)state.done=true;
      }else if(id===3||id===13){
        if(state.phase===1){
          if(elapsed<state.duration){
            const point=state.path[Math.trunc(elapsed*256/state.duration)];state.x=point[0]-Math.trunc(width/2);state.y=point[1]-Math.trunc(height/2);
          }else {state.phase=2;state.removed=true;}
        }else if(state.phase===2)state.done=true;
      }else if(id===10){
        const source=this.data.missionSource.stationController;
        if(state.phase===1){
          //37 computes one atomic image-bank preparation step per update,
          //then reports completion on the next call. No time-based catchup.
          if(++state.preparation>source.preparationSteps)this.firstMissionStationInitialize(state,now);
        }else if(state.phase===2){
          const age=now-state.motionStart;
          if(age<source.zoomMilliseconds){
            const index=Math.trunc(age*source.frameRects.length/source.zoomMilliseconds);
            this.firstMissionStationFrame(state,index);[state.x,state.y]=state.path[index];
          }else {
            this.firstMissionStationFrame(state,source.frameRects.length-1);
            state.motionDuration-=age;state.motionStart=now;state.phase=3;
          }
        }else if(state.phase===3){
          const age=now-state.motionStart;
          if(age<state.motionDuration)[state.x,state.y]=state.path[12+Math.trunc(age*244/state.motionDuration)];
          else {state.phase=4;state.removed=true;}
        }else if(state.phase===4)state.done=true;
      }else if(id===11){
        const active=state.voice.active&&state.voice.index===state.beamIndex;
        if(state.phase===1||state.phase===2){
          if(elapsed>=state.duration){state.removed=true;state.phase=3;}
          else {
            if(active)state.phase=2;
            const position=state.from.map((n,i)=>n+Math.trunc((state.to[i]-n)*Math.trunc(elapsed*65535/state.duration)/65535));
            const wave=this.data.missionSource.planetKillerController.wave;
            position[1]+=wave[Math.abs(Math.trunc(position[0]/8))%wave.length];
            state.x=position[0]-Math.trunc(width/2);state.y=position[1]-Math.trunc(height/2);
          }
        }else if(state.phase===3)state.done=true;
        if(active!==state.beamActive){
          state.beamRequests.push({time:now-state.start,active,target:[state.x+state.target[0],state.y+state.target[1]]});
          if(active)state.beamStart=now;state.beamActive=active;
        }
      }else if(id===12){
        if(state.phase===1&&elapsed>=state.duration)state.phase=2;
        else if(state.phase===2)state.done=true;
      }
      state.last=now;return state;
    }
    firstMissionBeamLines(origin,target,alignTarget=this.data.missionSource.beams.alignTarget) {
      const source=this.data.missionSource.beams;
      return source.colors.map((rgb,i)=>({origin:[origin[0]+(alignTarget?0:i-Math.trunc(source.width/2)),origin[1]],
        target:[target[0]+(alignTarget?i-Math.trunc(source.width/2):0),target[1]],rgb}));
    }
    firstMissionCurve(controls) {
      const {a,b,count}=this.data.missionSource.curveGenerator.weights;
      // Original4 converts negative source integers with a one-unit decrement,
      // builds truncated Q16 weights, reverses those tables, then adds0x8000.
      const points=controls.map(point=>point.map(value=>(value-(value<0?1:0))<<16>>16));
      const out=[points[0]];
      for(let i=1;i<count;i++)out.push([0,1].map(axis=>{
        const value=points[0][axis]*a[i]+points[1][axis]*b[i]+points[2][axis]*b[count-i]+points[3][axis]*a[count-i];
        return ((value+32768)|0)>>16;
      }));
      out.push(controls[3].slice());return out;
    }
    firstMissionAmbient(draw=Math.random) {
      const data=this.data.actorData.bridgeSounds;
      if(!this.firstMissionSound || this.firstMissionSound.layer!==this.layer){
        this.firstMissionSound={layer:this.layer,next:this.t+(data.initialMilliseconds[0]+draw()*(data.initialMilliseconds[1]-data.initialMilliseconds[0]))/1000,phase:0,playing:null};
      }
      const state=this.firstMissionSound;
      if(!this.flag('sound',true) || this.t<=state.next || state.playing&&window.AfterDarkAudio?.isPlaying(state.playing))return;
      // 22:304d uses a long pause at phase0, then short bursts gated by the
      // sound device's busy state. These are eight console effects, not a
      // fixed cue at every camera cut or randomly associated dialogue.
      if(state.phase===0)state.next=this.t+(data.pauseMilliseconds[0]+draw()*(data.pauseMilliseconds[1]-data.pauseMilliseconds[0]))/1000;
      const id=data.cues[Math.floor(draw()*data.cues.length)];state.playing=String(id);this.cue(id);
      state.phase+=1+Math.floor(draw()*4);if(state.phase>3)state.phase=0;
    }
    firstMissionKirkHeadReady(state) {
      // Both original19:0309 and19:032a accept only logical poses0..9.
      return state.head<=this.data.actorData.kirk.headReadyMaximum;
    }
    firstMissionKirkSpeechReady(state) {
      // Shared26:04a1, distinct from head19 readiness and camera Done.
      return state.baseMode===3||state.baseMode===4||state.baseMode===8;
    }
    firstMissionKirkBlocked(state) {
      // Original15:185b is an idle-effect/pose guard, not the camera Done
      // function or shared26's separate speech readiness predicate.
      return state.pose>13 || state.pose===13&&state.baseMode===2 ||
        state.pose===8&&state.subphase===0 || state.pose===7&&!state.chance || !!state.blink;
    }
    firstMissionKirkDone(state,now) {
      if(state.nomadPresent && state.nomadPointer && (!state.embeddedNomadDone || now<state.nomadDeadline))return false;
      // Original26:0507 uses unsigned elapsed and a strict greater test.
      return ((now-state.start)>>>0)>(state.duration>>>0);
    }
    firstMissionKirkConstructor(state,random=()=>this.firstMissionRandom()) {
      //15:0490 has TWO independent1/25 draws.17 initializes four console
      //grids before26 schedules dialogue; even unused random draws matter.
      const source=this.data.actorData.kirk.embeddedNomad;
      Object.assign(state,this.firstMissionKirkRareChoices(random));
      state.nomadPointer=state.nomadPresent;
      state.nomadBounds=this.firstMissionKirkNomadBounds();
      state.backgroundConsoles=this.firstMissionKirkConsoles(random);
      if(state.backgroundEffect)state.backgroundSlots=this.firstMissionKirkRareDisplay(random);
      state.background=this.firstMissionKirkBackgroundCreate(state.backgroundConsoles,state.backgroundSlots);
      return state;
    }
    firstMissionKirkRareChoices(random=()=>this.firstMissionRandom()) {
      const source=this.data.actorData.kirk.embeddedNomad,scaled=count=>Math.floor(random()*count/32768);
      const nomadPresent=scaled(source.chanceDivisor)===0,backgroundEffect=scaled(source.chanceDivisor)===0;
      return {nomadPresent,backgroundEffect,scratchHeight:(nomadPresent?source.rareScratchImageSize:source.scratchImageSize)[1]};
    }
    firstMissionKirkNomadBounds(bounds=[0,0,this.w,this.h]) {
      return bounds.map((value,index)=>value-(index===3?this.data.actorData.kirk.embeddedNomad.bottomInset:0));
    }
    firstMissionKirkConsoles(random=()=>this.firstMissionRandom()) {
      const scaled=count=>Math.floor(random()*count/32768),panels=[];
      for(let panel=0;panel<4;panel++){
        const colored=scaled(2)!==0,color=colored?scaled(3):-2,rows=colored?1:7;
        const grid=this.firstMissionKirkGrid(rows,color,random);
        panels.push({rows,color,grid});
      }
      return panels;
    }
    firstMissionKirkGrid(rows,color,random=()=>this.firstMissionRandom()) {
      const scaled=count=>Math.floor(random()*count/32768),grid=Array(42).fill(-1);
      //17:1a8e discards one additional draw per cell; duplicate coordinates
      //replace old cells. Colored panels initially occupy just one row.
      for(let cell=0;cell<3;cell++){
        const value=color===-2?scaled(3):color,column=scaled(6),row=scaled(rows);
        grid[row*6+column]=value;scaled(3);
      }
      return grid;
    }
    firstMissionKirkRareDisplay(random=()=>this.firstMissionRandom()) {
      const scaled=count=>Math.floor(random()*count/32768);
      const slots=Array.from({length:12},()=>scaled(3)!==0?-1:scaled(5));
      slots[scaled(12)]=-1;return slots;
    }
    firstMissionKirkBackgroundCreate(consoles,slots) {
      return {consoles,slots:slots||Array(12).fill(-1),previous:-1,lamps:[false,false],
        meterFlip:[0,0],star:true,enterprise:true,moving:null,deadlines:[0,0,0,0,0],toggle:false};
    }
    firstMissionKirkBackgroundInitialize(state,now,random=()=>this.firstMissionRandom()) {
      const background=state.background;if(!background)return;
      background.deadlines.fill(now);background.initialized=true;
      if(state.backgroundEffect)this.firstMissionKirkTribbleSpawn(background,random);
    }
    firstMissionKirkTribbleSpawn(background,random=()=>this.firstMissionRandom()) {
      const scaled=count=>Math.floor(random()*count/32768),source=this.data.actorData.kirk.background.tribbles;
      let slot;do slot=scaled(source.positions.length);while(background.slots[slot]!==-1);
      const rid=source.bitmaps[scaled(source.bitmaps.length)],meta=this.data.bitmaps[rid];
      const width=Math.trunc(meta.w/2),height=Math.trunc(meta.h/2),[dx,dy]=source.positions[slot];
      const x=Math.trunc(this.w/2)+dx,y=Math.trunc(this.h/2)+dy;
      background.moving={rid,phase:false,target:[x,y],rect:[x,y-height,x+width,y]};
    }
    firstMissionKirkBackgroundUpdate(state,method,random=()=>this.firstMissionRandom()) {
      const background=state.background,scaled=count=>Math.floor(random()*count/32768);
      if(method==='console'){
        let index;do index=scaled(4);while(index===background.previous);
        const panel=background.consoles[index];
        if(panel.color===-2)panel.grid=this.firstMissionKirkGrid(7,-2,random);
        else {
          const rows=1+scaled(2),columns=scaled(3)-1,old=panel.grid;
          panel.grid=Array.from({length:42},(_,i)=>old[((Math.trunc(i/6)-rows+7)%7)*6+(i%6-columns+6)%6]);
        }
        background.previous=index;
      }else if(method==='enterprise')background.enterprise=!background.enterprise;
      else if(method==='meter'){
        const variant=scaled(3);
        background.meterFlip[0]^=variant!==1?1:0;background.meterFlip[1]^=variant!==0?1:0;
      }else if(method==='star')background.star=!background.star;
      else if(method==='tribble'){
        const moving=background.moving;if(!moving)return;
        const [x,y]=moving.target,meta=this.data.bitmaps[moving.rid];
        if(moving.phase){
          moving.rect=[x,y-Math.trunc(meta.h/2),x+Math.trunc(meta.w/2),y];
        }else {
          const [left,top,right,bottom]=moving.rect,dx=Math.trunc((right-left)/16),dy=Math.trunc((bottom-top)/8);
          moving.rect=[left+dx,top+dy,right-dx,bottom];
        }
        //15:0124 loads DS130:012c+[0,1] into59:[0,4].17:2b51
        //plays squish then restore;93:4 null soundDevice skips playback.
        if(this.flag('sound',true))this.cue(this.data.actorData.kirk.background.tribbles.sounds[+moving.phase]);
        moving.phase=!moving.phase;
      }else if(method==='lamp1')background.lamps[0]=!background.lamps[0];
      else if(method==='lamp2')background.lamps[1]=!background.lamps[1];
    }
    firstMissionKirkBackgroundTick(state,now,random=()=>this.firstMissionRandom()) {
      const background=state.background;if(!background)return;
      const scaled=count=>Math.floor(random()*count/32768),blocked=()=>this.firstMissionKirkBlocked(state);
      //Source15 executes these timers in this order AFTER pose updates.
      //A blocked pose leaves deadlines untouched; no elapsed-time catchup.
      for(const [index,method,range] of [[0,'console',300],[1,'enterprise',3000],[2,'meter',3000],[3,'star',0]]){
        if(now>background.deadlines[index]&&!blocked()){
          this.firstMissionKirkBackgroundUpdate(state,method,random);
          background.deadlines[index]=now+(range?scaled(range):300);
        }
      }
      if(state.backgroundEffect&&now>background.deadlines[4]&&![3,4].includes(state.baseMode)&&!blocked()){
        this.firstMissionKirkBackgroundUpdate(state,'tribble',random);
        background.deadlines[4]=now+scaled(background.toggle?7000:700);background.toggle=!background.toggle;
      }
    }
    firstMissionKirkNomadInitialize(state,now,random=()=>this.firstMissionRandom()) {
      const source=this.data.actorData.kirk.embeddedNomad,scaled=count=>Math.floor(random()*count/32768);
      state.nomadDeadline=now+source.arrivalMilliseconds[0]+scaled(source.arrivalMilliseconds[1]);
      state.nomadStart=state.nomadDeadline+source.quoteDelayMilliseconds[0]+scaled(source.quoteDelayMilliseconds[1]);
      state.nomadEnd=state.nomadStart+(this.flag('sound',true)?this.data.missionSource.soundLengths.milliseconds[source.quote]+source.quoteTailMilliseconds:0);
      state.quotePlayed=false;state.postQuoteGate=false;
    }
    firstMissionKirkNomadTick(state,now) {
      if(!state.nomadPresent||!state.nomadPointer||state.embeddedNomadDone||now<=state.nomadDeadline||this.firstMissionKirkBlocked(state))return;
      if(state.quotePlayed&&!state.postQuoteGate&&now>state.nomadEnd){state.postQuoteGate=true;state.nomadSoundGate=false;}
      //The original constructor does not run28.Time. Defer its phase0 RNG
      //until this first eligible update, after26's voice plan was created.
      if(!state.embeddedNomad){
        state.embeddedNomad=this.firstMissionEncounter(0,state.nomadBounds,this.missionDirector.pools.general,now);
        state.embeddedNomad.soundDevice=false;
      }else this.firstMissionEncounterTick(state.embeddedNomad,now);
      const nomad=state.embeddedNomad;
      state.embeddedNomadDone=nomad.done;
      const [left,top,right,bottom]=nomad.bounds;
      const inside=nomad.x>left&&nomad.x<right-nomad.width&&nomad.y>top&&nomad.y<bottom-nomad.height;
      if(this.flag('sound',true)&&now>state.nomadStart&&![3,4].includes(state.baseMode)&&!state.quotePlayed&&!state.backgroundEffect&&inside){
        state.nomadEnd+=now-state.nomadStart;
        this.cue(this.data.actorData.kirk.embeddedNomad.quote);state.quotePlayed=true;state.nomadSoundGate=true;
      }
    }
    firstMissionKirkSelectHead(state,head) {
      if(state.head===head)return;
      state.head=head;
      //19:034b preserves overlay positions while the head turns through
      // transitional10..14. It selects overlay poses only when ready.
      if(this.firstMissionKirkHeadReady(state))state.overlayPose=head;
    }
    firstMissionKirkInitializePose(state,now,random=()=>this.firstMissionRandom()) {
      const data=this.data.actorData.kirk,parts=data.poseComponents[state.pose-1];
      if(!parts)throw Error('Invalid original Kirk pose '+state.pose);
      //21:0000 consumes the hold random value even on a fixed100ms pose.
      const hold=now+Math.floor(random()*data.holdRandomMilliseconds/32768);
      this.firstMissionKirkSelectHead(state,parts[0]);state.torso=parts[1];state.arm=parts[2];
      if([1,10,12,15].includes(state.pose)){
        if(state.effect&&state.background)this.firstMissionKirkBackgroundUpdate(state,'lamp'+state.effect,random);
        state.effect=0;
      }
      if(state.pose===21){
        if(state.effect || ![2,7].includes(state.baseMode))throw Error('Invalid original Kirk effect entry');
        state.effect=state.baseMode===2?1:2;
        if(state.background)this.firstMissionKirkBackgroundUpdate(state,'lamp'+state.effect,random);
      }
      const turning=state.baseMode===2||state.baseMode===7;
      const long=state.pose===1?!(state.previous===2&&turning):
        state.pose===2?state.chance||state.previous===10:
        state.pose===4?turning||state.chance||state.previous===12:
        state.pose===5||state.pose===7?state.chance:
        state.pose===10?state.chance||state.previous===2:
        [3,6,8,9,11,12,13].includes(state.pose);
      state.deadline=long?hold:now+data.poseMilliseconds;return state.deadline;
    }
    firstMissionKirkNextPose(state,now,random=()=>this.firstMissionRandom()) {
      // Literal21:089a graph. Branches depend on the previous global pose,
      // a continuation flag and shared26 mode; never a uniform frame cycle.
      const {pose,previous,chance,baseMode}=state;
      const choose=values=>values[Math.floor(random()*values.length/32768)];
      const invalid=()=>{throw Error('Invalid original Kirk transition '+pose+'/'+previous+'/'+baseMode);};
      switch(pose){
        case 1:
          if(baseMode===0)return choose([2,4,15,13]);
          if(baseMode===1)return 1;
          if(baseMode===2||baseMode===7)return 4;
          if(baseMode===5||baseMode===9){state.baseMode=0;return 1;}return invalid();
        case 2:
          if(previous===1)return chance?choose([10,1]):3;
          if(previous===3)return chance?choose([10,3]):1;
          if(previous===10)return chance?10:choose([1,3]);return invalid();
        case 3:return chance&&previous!==11?11:2;
        case 4:
          if(baseMode===2||baseMode===7)return 17;
          if(previous===1)return chance?choose([12,1]):5;
          if(previous===5)return chance?choose([12,5]):1;
          if(previous===12)return chance?12:choose([5,1]);return invalid();
        case 5:
          if(previous===4)return chance?4:6;
          if(previous===6)return chance?6:4;return invalid();
        case 6:return 5;
        case 7:
          if(previous===8||previous===9)return 16;
          if(previous===16)return chance?16:8;return invalid();
        case 8:case 9:return baseMode===2||baseMode===7?7:choose([7,14]);
        case 10:
          if(previous===11)return chance?choose([11,2]):13;
          if(previous===13)return chance?choose([2,13]):11;
          if(previous===2)return chance?2:choose([13,11]);return invalid();
        case 11:return chance&&previous!==3?3:10;
        case 12:return choose([13,4]);
        case 13:
          if([0,5,9].includes(baseMode))return choose([1,10,12,15]);
          if(baseMode===1||baseMode===8)return 13;
          if(baseMode===2){
            if(state.effect!==1)return 1;
            if(!state.nomadPresent || now<=state.nomadStart || now>state.nomadEnd)state.baseMode=4;
            return 13;
          }
          if(baseMode===7){if(state.effect===2){state.baseMode=8;return 13;}return 1;}return invalid();
        case 14:
          if(previous===8)return 9;
          if(previous===9)return 8;return invalid();
        case 15:
          if(previous===1||previous===13)return 16;
          if(previous===16)return choose([13,1]);return invalid();
        case 16:
          if(previous===7)return 15;
          if(previous===15)return 7;return invalid();
        case 17:return 18;
        case 18:return 19;
        case 19:return 21;
        case 20:return 13;
        case 21:return 20;
        default:return invalid();
      }
    }
    firstMissionKirkTick(state,now,random=()=>this.firstMissionRandom()) {
      const data=this.data.actorData.kirk,scaled=count=>Math.floor(random()*count/32768);
      const speaking=()=>state.baseMode===3||state.baseMode===4;
      if(state.pose===0){
        state.pose=1;state.head=2;state.torso=0;state.arm=0;state.overlayPose=2;
        state.subphase=0;state.effect=0;state.blink=false;state.blinkDeadline=now;
        this.firstMissionKirkBackgroundInitialize(state,now,random);
        if(state.nomadPresent)this.firstMissionKirkNomadInitialize(state,now,random);
      }
      // The master22 director ticks shared26 BEFORE15 at this timestamp.
      // Request1 waits for a stable head and the embedded Nomad quote window.
      if(state.baseMode===1 && this.firstMissionKirkHeadReady(state) &&
        (!state.nomadPresent || now<=state.nomadStart || now>state.nomadEnd)){
        state.baseMode=3;state.deadline=now-1;
      }
      if(!state.blink && now>state.blinkDeadline && this.firstMissionKirkHeadReady(state) && !this.firstMissionKirkBlocked(state)){
        state.blinkDeadline=now+scaled(300);state.deadline=now-1;state.blink=true;
      }
      if(speaking()&&now>state.deadline){state.mouthVisible=!state.mouthVisible;state.deadline=now+data.mouthMilliseconds;}
      if(state.blink&&now>state.deadline){state.eyesVisible=!state.eyesVisible;state.deadline=now+data.blinkMilliseconds;}
      if(!state.blink&&!speaking()&&state.baseMode!==6){
        if(state.subphase===0){
          state.chance=scaled(5)===0;
          this.firstMissionKirkInitializePose(state,now,random);state.subphase=1;
        }else if(state.subphase===1){
          if(now>state.deadline)state.subphase=2;
        }else if(state.subphase===2){
          if(state.chance)state.chance=scaled(3)===0;
          const next=this.firstMissionKirkNextPose(state,now,random);
          state.previous=state.pose;state.pose=next;state.subphase=0;state.chance=false;
        }
      }
      // These close-mouth and blink-completion branches follow the source
      // pose/effect updates, not a second independent animation interval.
      this.firstMissionKirkBackgroundTick(state,now,random);
      if(state.nomadPresent)this.firstMissionKirkNomadTick(state,now);
      if(state.baseMode===6){state.baseMode=0;state.mouthVisible=false;}
      if(state.baseMode===5)state.mouthVisible=false;
      if(state.blink&&now>state.blinkDeadline){state.blink=false;state.blinkDeadline=now+scaled(6000);state.eyesVisible=false;}
      state.last=now;state.speechReady=this.firstMissionKirkSpeechReady(state);
      state.blocked=this.firstMissionKirkBlocked(state);state.done=this.firstMissionKirkDone(state,now);return state;
    }
    firstMissionKirkCreate(key,now) {
      let state=this.kirkSourceState;
      if(!state || state.key!==key || state.layer!==this.layer || state.w!==this.w || state.h!==this.h || now<state.last){
        //15:0a0a initializes head2, torso0 and arm0. Construction is separate
        //from the first15.Time update, preserving26's initialization order.
        state=this.kirkSourceState={key,layer:this.layer,w:this.w,h:this.h,last:now,start:now,duration:0xffffffff,
          pose:0,previous:0,subphase:0,effect:0,chance:false,head:2,torso:0,arm:0,overlayPose:2,
          deadline:now,blink:false,blinkDeadline:now,eyesVisible:false,mouthVisible:false,baseMode:0,
          nomadPresent:false,nomadPointer:false,embeddedNomadDone:false,nomadDeadline:0,nomadStart:0,nomadEnd:0};
      }
      return state;
    }
    firstMissionKirkState(key,now,voice={},random=()=>this.firstMissionRandom()) {
      const state=this.firstMissionKirkCreate(key,now);
      for(const field of ['baseMode','start','duration','nomadPresent','nomadPointer','embeddedNomadDone','nomadDeadline','nomadStart','nomadEnd']){
        if(Object.hasOwn(voice,field))state[field]=voice[field];
      }
      return this.firstMissionKirkTick(state,now,random);
    }
    firstMissionKirkBackgroundPaint(g,state,paint) {
      const data=this.data.actorData,kirk=data.kirk.background,background=state.background;
      const cx=Math.trunc(this.w/2),cy=Math.trunc(this.h/2);
      //17:169e draws excluded-endpoint integer lines, then punches black
      //intersection pixels. Its cell copies are opaque, not masked sprites.
      for(let panel=0;panel<4;panel++){
        const [dx,dy]=data.consolePositions[panel],left=cx+dx,top=cy+dy;
        g.fillStyle='#000';g.fillRect(left,top,42,28);
        g.fillStyle='rgb('+kirk.console.gridRGB.join(',')+')';
        for(let column=0;column<=6;column++)g.fillRect(left+column*7,top,1,28);
        for(let row=0;row<=7;row++)g.fillRect(left,top+row*4,42,1);
        g.fillStyle='#000';
        for(let column=0;column<=6;column++)for(let row=0;row<=7;row++)g.fillRect(left+column*7,top+row*4,1,1);
        const grid=background?.consoles[panel].grid||[];
        for(let column=0;column<6;column++)for(let row=0;row<7;row++){
          const frame=grid[row*6+column];if(frame>=0)paint(3500+frame,[dx+column*7,dy+row*4],true);
        }
      }
      const meter=this.images[kirk.opaque[kirk.meter.bitmap]],flip=background?.meterFlip||[0,0];
      if(meter){
        g.save();g.translate(cx+kirk.meter.xy[0]+(flip[0]?meter.width:0),cy+kirk.meter.xy[1]+(flip[1]?meter.height:0));
        g.scale(flip[0]?-1:1,flip[1]?-1:1);g.drawImage(meter,0,0);g.restore();
      }
      if(background?.star!==false)paint(kirk.star.bitmap,kirk.star.xy,true);
      else {g.fillStyle='#000';g.fillRect(cx+kirk.star.xy[0],cy+kirk.star.xy[1],5,5);}
      kirk.lamps.forEach((lamp,index)=>{
        g.fillStyle='rgb('+(background?.lamps[index]?lamp.onRGB:lamp.offRGB).join(',')+')';
        const [left,top,right,bottom]=lamp.rect;g.fillRect(cx+left,cy+top,right-left,bottom-top);
      });
      if(state.backgroundEffect)background?.slots.forEach((frame,index)=>{
        if(frame<0)return;
        const rid=kirk.tribbles.bitmaps[frame],image=this.images[kirk.tribbles.banks[rid][0]];
        const [x,y]=kirk.tribbles.positions[index];if(image)g.drawImage(image,cx+x,cy+y-image.height);
      });
    }
    firstMissionKirk(g,cycle,state=null) {
      const data=this.data.actorData;if(!data)return;
      const cx=Math.trunc(this.w/2),cy=Math.trunc(this.h/2);
      // MISSION 17:090e selects the eight-bit bank for a colour canvas.
      // Geometry is offset from the screen center, never proportional bars.
      for(const polygon of data.polygons[0]){
        g.fillStyle='rgb('+polygon.rgb.join(',')+')';g.beginPath();
        polygon.points.forEach(([x,y],i)=>i?g.lineTo(cx+x,cy+y):g.moveTo(cx+x,cy+y));g.closePath();g.fill();
      }
      state=state||this.firstMissionKirkState('legacy-camera',Math.floor(this.t*1000));
      const paint=(id,xy,opaque=false)=>{
        const key=opaque?data.kirk.background.opaque[id]:String(id),image=this.images[key];
        if(image)g.drawImage(image,cx+xy[0],cy+xy[1]);
      };
      for(const display of data.bridgeDisplays)paint(display.bitmap,display.xy,true);
      const display=data.enterpriseDisplay,displayFrame=state.background?.enterprise===false?0:display.default;
      paint(display.bitmap+display.frames[displayFrame],display.positions[displayFrame],true);
      this.firstMissionKirkBackgroundPaint(g,state,paint);
      const kirk=data.kirk;
      paint(kirk.legs.bitmap,kirk.legs.xy);
      paint(kirk.torso.bitmap+kirk.torso.frames[state.torso],kirk.torso.positions[state.torso]);
      paint(kirk.head.bitmap+kirk.head.frames[state.head],kirk.head.positions[state.head]);
      if(state.eyesVisible)paint(kirk.eyes.bitmap+kirk.eyes.frames[state.overlayPose],kirk.eyes.positions[state.overlayPose]);
      if(state.mouthVisible&&this.flag('sound',true))paint(kirk.mouth.bitmap+kirk.mouth.frames[state.overlayPose],kirk.mouth.positions[state.overlayPose]);
      //15 initializes torso, head (which adds eyes then mouth), then arm.
      // The foreground arm can cover an overlay in the communicator pose.
      paint(kirk.arm.bitmap+kirk.arm.frames[state.arm],kirk.arm.positions[state.arm]);
      if(state.background?.moving){
        const moving=state.background.moving;
        const image=this.images[kirk.background.tribbles.banks[moving.rid][+moving.phase]];
        if(image)g.drawImage(image,moving.rect[0],moving.rect[1]);
      }
      //15 constructs Nomad after torso/head/arm; Background's sprite list
      //therefore paints it in front. Its flight bounds are not a clip rect.
      if(state.embeddedNomad)this.firstMissionPaintEncounter(g,state.embeddedNomad);
    }
    firstMissionTubePaletteSwap(state) {
      const source=this.data.actorData.tube.palette;
      const original=state.originalPalette||(state.originalPalette=source.colors.map(color=>color.slice()));
      const palette=state.palette||(state.palette=original.map(color=>color.slice()));
      const nearest=color=>{
        let winner=0,distance=Infinity;
        for(let i=0;i<palette.length;i++){
          const candidate=palette[i].reduce((sum,value,channel)=>sum+Math.abs(value-color[channel]),0);
          if(candidate<distance){winner=i;distance=candidate;}
        }
        return winner;
      };
      //45:10cc copies the CURRENT screen palette. It writes literal colors
      //after querying both indices; a second call does not restore originalRGB.
      const warm=palette.length>16?source.swapRGB:[255,0,0];
      const a=nearest(warm),b=nearest(source.alternateRGB);
      palette[a]=source.alternateRGB.slice();palette[b]=warm.slice();
      state.paletteChanges=palette.flatMap((color,index)=>color.some((value,c)=>value!==original[index][c])?[[original[index],color]]:[]);
      state.paletteKey=state.paletteChanges.map(([from,to])=>from.join(',')+'>'+to.join(',')).join(';');
      state.paletteCalls=(state.paletteCalls||0)+1;
    }
    firstMissionTubePalettePixels(pixels,state) {
      for(let i=0;i<pixels.length;i+=4){
        if(!pixels[i+3])continue;
        for(const [from,to] of state.paletteChanges||[]){
          if(pixels[i]===from[0]&&pixels[i+1]===from[1]&&pixels[i+2]===from[2]){
            pixels[i]=to[0];pixels[i+1]=to[1];pixels[i+2]=to[2];break;
          }
        }
      }
      return pixels;
    }
    firstMissionTubeImage(id,state) {
      const image=this.images[String(id)];if(!image||!state.paletteChanges?.length)return image;
      const key=id+':'+state.paletteKey;
      if(!this.tubePaletteImages)this.tubePaletteImages=new Map();
      if(this.tubePaletteImages.has(key))return this.tubePaletteImages.get(key);
      const canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height;
      const g=canvas.getContext('2d');g.drawImage(image,0,0);
      const pixels=g.getImageData(0,0,image.width,image.height);
      this.firstMissionTubePalettePixels(pixels.data,state);g.putImageData(pixels,0,0);
      this.tubePaletteImages.set(key,canvas);return canvas;
    }
    firstMissionTubeColor(color,state) {
      if(!state.paletteChanges?.length||color.every(value=>value===0)||color.every(value=>value===255))return color;
      const original=state.originalPalette;let nearest=0,distance=Infinity;
      for(let i=0;i<original.length;i++){
        const candidate=original[i].reduce((sum,value,c)=>sum+Math.abs(value-color[c]),0);
        if(candidate<distance){distance=candidate;nearest=i;}
      }
      // A procedural orange fill maps to the same original palette slot as
      //the shirt pixels, even though its literal RGB is slightly different.
      return state.palette[nearest].some((value,c)=>value!==original[nearest][c])?state.palette[nearest]:color;
    }
    firstMissionTubeSurfaceSpans(points) {
      const key=JSON.stringify(points);
      if(!this.tubeSurfaceSpans)this.tubeSurfaceSpans=new Map();
      if(this.tubeSurfaceSpans.has(key))return this.tubeSurfaceSpans.get(key);
      // NativeWindows electrical patches use integer polygon edges. Canvas
      //antialiasing loses30 full-color pixels in the hot tool plate. Follow
      //the Bresenham edge rows, excluding bottom/right boundaries; qualified
      //against all three original patches in the Cirrus256 capture.
      const edges=new Map();
      for(let i=0;i<points.length;i++){
        let [x,y]=points[i],[x2,y2]=points[(i+1)%points.length];
        if(y===y2)continue;
        if(y>y2){[x,x2]=[x2,x];[y,y2]=[y2,y];}
        const firstX=x,firstY=y,dx=Math.abs(x2-x),dy=y2-y,sx=x<x2?1:-1,rows=new Map();let error=dx-dy;
        for(;;){
          if(y<y2)rows.set(y,x);
          if(x===x2&&y===y2)break;
          const twice=2*error;
          if(twice>-dy){error-=dy;x+=sx;}
          if(twice<=dx){error+=dx;y++;}
        }
        rows.set(firstY,firstX);
        for(const [row,x] of rows){if(!edges.has(row))edges.set(row,[]);edges.get(row).push(x);}
      }
      const spans=[];
      for(const [y,xs] of [...edges].sort((a,b)=>a[0]-b[0])){
        xs.sort((a,b)=>a-b);
        for(let i=0;i+1<xs.length;i+=2)if(xs[i+1]>xs[i])spans.push([y,xs[i],xs[i+1]-xs[i]]);
      }
      this.tubeSurfaceSpans.set(key,spans);return spans;
    }
    firstMissionTubeCreate(key,now) {
      let state=this.tubeSourceState;
      if(!state || state.key!==key || state.layer!==this.layer || state.w!==this.w || state.h!==this.h || now<state.last){
        state=this.tubeSourceState={key,layer:this.layer,w:this.w,h:this.h,last:now,start:now,duration:0xffffffff,
          initialized:false,baseMode:0,head:0,arm:0,sleeve:0,headPhase:2,armPhase:2,headSteps:0,armSteps:0,
          headDeadline:now,armDeadline:now,flashPhase:0,flashSteps:0,flashDeadline:now,paletteDeadline:now,
          paletteSwapped:false,electricalOn:false,lightningOn:false};
      }
      return state;
    }
    firstMissionTubeTick(state,now,random=()=>this.firstMissionRandom()) {
      const source=this.data.actorData.tube.controller,scaled=count=>Math.floor(random()*count/32768);
      state.events=[];
      if(!state.initialized){
        state.head=state.arm=state.sleeve=0;state.headPhase=state.armPhase=2;
        state.headDeadline=now+scaled(source.headHoldRandomMilliseconds);
        state.armDeadline=now+scaled(source.armHoldRandomMilliseconds);
        state.flashDeadline=now+scaled(source.flashHoldRandomMilliseconds);state.initialized=true;
      }
      //45:08d5 acknowledges the shared26 request on the next actor tick;
      // there is no fabricated head/arm wait or independent speaking loop.
      if(state.baseMode===1)state.baseMode=3;
      else if(state.baseMode===2)state.baseMode=4;
      else if(state.baseMode===5||state.baseMode===6)state.baseMode=0;
      const electrical=()=>{state.electricalOn=!state.electricalOn;state.events.push('electrical');};
      const lightning=()=>{state.lightningOn=!state.lightningOn;state.events.push('lightning');};
      switch(state.flashPhase){
        case 0:
          if(now>state.flashDeadline){
            state.flashSteps=(scaled(3)+1)*2;electrical();state.flashPhase=1;state.flashDeadline=now+source.flashStepMilliseconds;
          }break;
        case 1:
          if(state.flashSteps===0){
            electrical();state.flashPhase=0;state.flashDeadline=now+scaled(source.flashHoldRandomMilliseconds);
          }else if(now>state.flashDeadline){
            lightning();state.flashPhase=2;state.flashSteps=(state.flashSteps-1)&65535;
            state.flashDeadline=now+source.flashStepMilliseconds;state.paletteSwapped=false;state.paletteDeadline=now+source.paletteStepMilliseconds;
          }break;
        case 2:
          if(now>state.flashDeadline&&!state.paletteSwapped){
            lightning();state.flashPhase=1;state.flashSteps=(state.flashSteps-1)&65535;state.flashDeadline=now+source.flashStepMilliseconds;
          }else if(now>state.paletteDeadline){
            state.paletteSwapped=!state.paletteSwapped;state.events.push('paletteSwap');state.paletteDeadline=now+source.paletteStepMilliseconds;
            this.firstMissionTubePaletteSwap(state);
          }break;
        default:throw Error('Invalid original Scotty flash phase');
      }
      switch(state.headPhase){
        case 2:
          if(now>state.headDeadline){state.headSteps=scaled(5);state.headPhase=scaled(2)===0?1:0;state.headDeadline=now+source.headStepMilliseconds;}break;
        case 0:case 1:
          if(state.head===(state.headPhase===0?0:4)||state.headSteps===0){
            state.headPhase=2;state.headDeadline=now+scaled(source.headHoldRandomMilliseconds);
          }else if(now>state.headDeadline){
            state.head+=state.headPhase===0?-1:1;state.headDeadline=now+source.headStepMilliseconds;state.headSteps--;
          }break;
        default:throw Error('Invalid original Scotty head phase');
      }
      switch(state.armPhase){
        case 2:
          if(now>state.armDeadline){state.armSteps=scaled(7);state.armPhase=scaled(2)===0?1:0;state.armDeadline=now+source.armStepMilliseconds;}break;
        case 0:case 1:
          if(state.armSteps===0){state.armPhase=2;state.armDeadline=now+scaled(source.armHoldRandomMilliseconds);}
          else if(state.arm===(state.armPhase===0?0:3)){state.armPhase=1-state.armPhase;}
          else if(now>state.armDeadline){
            state.arm+=state.armPhase===0?-1:1;
            if(state.armPhase===0&&state.arm===1)state.sleeve=0;
            if(state.armPhase===1&&state.arm===2)state.sleeve=1;
            state.armDeadline=now+source.armStepMilliseconds;state.armSteps--;
          }break;
        default:throw Error('Invalid original Scotty arm phase');
      }
      state.last=now;state.speechReady=this.firstMissionKirkSpeechReady(state);
      //45's vtable binds Done directly to26:0507, without a Kirk/Nomad gate.
      state.done=((now-state.start)>>>0)>(state.duration>>>0);return state;
    }
    firstMissionTube(g,state=null) {
      const data=this.data.actorData?.tube;if(!data)return;
      const cx=Math.trunc(this.w/2),cy=Math.trunc(this.h/2);
      state=state||this.firstMissionTubeTick(this.firstMissionTubeCreate('legacy-camera',Math.floor(this.t*1000)),Math.floor(this.t*1000));
      const color=rgb=>'rgb('+this.firstMissionTubeColor(rgb,state).join(',')+')';
      for(const polygon of data.polygons[1]){
        g.fillStyle=color(polygon.rgb);g.beginPath();
        polygon.points.forEach(([x,y],i)=>i?g.lineTo(cx+x,cy+y):g.moveTo(cx+x,cy+y));g.closePath();g.fill();
      }
      //46:1e80 paints this source ellipse after its cached polygon background;
      // it is the oval backplate behind Scotty, not transparent torso artwork.
      const ellipse=data.backplateEllipse,[left,top,right,bottom]=ellipse.rect;
      g.fillStyle=color(ellipse.depthColors[2]);g.beginPath();
      g.ellipse(cx+(left+right)/2,cy+(top+bottom)/2,(right-left)/2,(bottom-top)/2,0,0,Math.PI*2);g.fill();
      const electrical=data.electrical.banks[1];
      for(const lamp of electrical.lamps){
        const on=state.electricalOn?!lamp.initialOn:lamp.initialOn,[x,y,right,bottom]=lamp.rect;
        g.fillStyle=color(on?lamp.onRGB:lamp.offRGB);g.fillRect(cx+x,cy+y,right-x,bottom-y);
      }
      for(const surface of electrical.surfaces)for(const part of state.lightningOn?surface.on:surface.off){
        g.fillStyle=color(part.rgb);
        for(const [y,x,width] of this.firstMissionTubeSurfaceSpans(part.points))g.fillRect(cx+x,cy+y,width,1);
      }
      const paint=(id,xy)=>{const image=this.firstMissionTubeImage(id,state);if(image)g.drawImage(image,cx+xy[0],cy+xy[1]);};
      //41 sleeve,42 torso,43 arm and44 head load independent source parts.
      // Positions are original data99,101,103,105; no oversized cutout actor.
      paint(data.torso.bitmap,data.torso.xy);
      paint(data.sleeve.bitmap+data.sleeve.frames[state.sleeve],data.sleeve.positions[state.sleeve]);
      paint(data.arm.bitmap+data.arm.frames[state.arm],data.arm.positions[state.arm]);
      paint(data.head.bitmap+data.head.frames[state.head],data.head.positions[state.head]);
    }
    sounder(g,dt) {
      const audio=window.AfterDarkAudio;
      if(this.currentSound){
        if(this.soundPending || audio?.isPlaying(this.currentSound))return;
        this.currentSound=null;this.next=this.t+this.duration('delay',0);
      }
      if(this.t<this.next)return;
      const catalog=window.AfterDarkAudio?.catalog()||[];
      const collection=this.setting('sounds','Jim clip'),custom=!!this.setting('sound-directory',''),available=custom?catalog.map(cue=>cue.id):collection==='Jim clip'?['jim']:catalog.map(cue=>cue.id).filter(key=>key!=='jim');
      if(custom && !available.length){this.text(g,'No WAV files found in the selected folder.',20,30,14,'#ffb47c');return;}
      const keys=available.length?available:['jim'],sequence=this.setting('sequence','In Order');
      if(sequence==='Shuffle' && (!this.soundOrder || this.soundIndex%keys.length===0))this.soundOrder=shuffled(keys);
      const key=sequence==='Random'?pick(keys):sequence==='Shuffle'?this.soundOrder[this.soundIndex%keys.length]:keys[this.soundIndex%keys.length];
      this.soundIndex++;this.currentSound=key;this.soundPending=true;
      Promise.resolve(this.cue(key)).then(started=>{
        this.soundPending=false;
        if(!started){this.currentSound=null;this.next=this.t+2+this.duration('delay',0);if(audio?.status().error)this.error=audio.status().error;}
      });
    }
  }
  AD.define('after-dark-star-trek',function(el){
    const sim=new Trek(el),base=(AD.setting(el,'art')||'').replace(/\/$/,'');
    fetch(AD.bust(base+'/index.json')).then(response=>{if(!response.ok)throw Error('Cannot load Star Trek resources');return response.json();}).then(async data=>{
      const images={};await Promise.all(Object.entries(data.bitmaps).map(([id,meta])=>new Promise((resolve,reject)=>{const image=new Image();image.onload=()=>{images[id]=image;resolve();};image.onerror=()=>reject(Error('Cannot decode Star Trek bitmap '+id));image.src=AD.bust(base+'/'+meta.file);})));sim.loaded(data,images);
    }).catch(error=>{sim.error=String(error);console.error(error);});
    return sim;
  });
  window.AfterDarkStarTrek=Trek;
})();
