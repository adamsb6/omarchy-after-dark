#!/usr/bin/env python3
"""Execute the original Tribbles controller against declared logical services.

Hash-pinned TRIBBLE2/3/4 and1 RNG execute in bounded private memory. The seven
original actor initializers, source reset, height-field collision, child launch,
shared-cursor list queries, sound arbitration and main Time all execute. Windows
Sprite/Background operations are logical adapters; no pixels or audio execute.
Synthetic cue lengths make sound deadlines reproducible and explicitly do not
qualify original PCM durations, dirty-region raster, host callback cadence or AV
synchronization. Inputs, memory, calls, instructions and walltime are bounded;
unknown calls and interrupts fail. Original files remain read-only.
"""
from pathlib import Path
import sys,struct,json,hashlib,random
REPO=Path(__file__).resolve().parents[1]
from ne16 import NE, relocated_bytes
from unicorn import *
from unicorn.x86_const import *
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path)
parser.add_argument('--frames',type=int,default=601)
parser.add_argument('--step-ms',type=int,default=50)
parser.add_argument('--width',type=int,default=640)
parser.add_argument('--height',type=int,default=480)
parser.add_argument('--seed',type=int,default=1992)
parser.add_argument('--reproduce',type=int,default=50)
parser.add_argument('--klingon',type=int,default=20)
parser.add_argument('--async',dest='asynchronous',type=int,choices=[0,1],default=1)
parser.add_argument('--summary',action='store_true')
parser.add_argument('--output',type=Path,required=True)
options=parser.parse_args()
if not 1<=options.frames<=24001 or not 1<=options.step_ms<=1000 or not 0<=options.seed<=65535:parser.error('Bounded frame count, step and seed required')
if not 0<=options.reproduce<=100 or not 0<=options.klingon<=100:parser.error('Original controls must be0..100')
if not 64<=options.width<=4096 or not 64<=options.height<=2160:parser.error('Bounded positive viewport required')
source=options.source/'TRIBBLE.AD'

assert hashlib.sha256(source.read_bytes()).hexdigest()=='583983304a73078b40af638d74ead2fecaa762ad169c2da8574f0ee75639d6fe'
assert hashlib.sha256((source.parent/'AD_MOD.DLL').read_bytes()).hexdigest()=='dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'
ad=NE(source.parent/'AD_MOD.DLL');variables={}
n=NE(source);u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000);bases={1:0x10000,2:0x20000,3:0x30000,7:0x40000,8:0x50000,10:0x60000,4:0x71000,9:0x73000};traps={};ext={}
def trap(t):
 if t[0]=='ordinal' and t[1]=='AD_MOD' and 'their' in ad.names.get(t[2],''):
  name=ad.names[t[2]]
  if name not in variables:variables[name]=0x70000+len(variables)*32
  p=variables[name];return p&15,p>>4
 if t not in ext:ext[t]=0xf0100+len(ext)*8;traps[ext[t]]=t
 p=ext[t];return p&15,p>>4
for i,b in bases.items():u.mem_write(b,n.segs[i-1]['data'])
for i,base in bases.items():
 s=n.segs[i-1]
 if not s['flags']&0x100:continue
 at=s['offset']+s['size']
 for j in range(n.u16(at)):
  width,flags,off,_,_=struct.unpack_from('<BB3H',n.b,at+2+j*8);t=n.relocs[i-1][off]
  if t[0]=='osfixup':continue
  if t[0]=='entry':t=('internal',*n.entries[t[1]])
  target=(t[2],bases[t[1]]//16)if t[0]=='internal'and t[1]in bases else trap(t)
  seen=set()
  while off!=65535:
   if off in seen:raise RuntimeError('reloccycle')
   seen.add(off)
   u.mem_write(base+off,relocated_bytes(width,target,s['data'][off:off+4],bool(flags&4)))
   if flags&4:break
   off=struct.unpack_from('<H',s['data'],off)[0]
from collections import deque
history=deque(maxlen=20);clock=0;events=[];sprites={};order=[];cursor=-1;controls=[50,20,1]
module=0x85000;actors=[0x80000+i*0x100 for i in range(7)];klingon=0x81000;vt=0x86000;bg=0x89000
rects=[[0,0,67,64],[0,0,84,56],[0,0,63,54],[0,0,49,52],[0,0,66,60]]
def arguments():return list(struct.unpack('<20H',u.mem_read(0xe0000+u.reg_read(UC_X86_REG_SP)+4,40)))
def linear(a,i=0):return a[i]+16*a[i+1]
def far(p):return [p&15,p>>4]
def signed(n):return n if n<32768 else n-65536
def ww(p,n):u.mem_write(p,struct.pack('<H',n&65535))
def dd(p,n):u.mem_write(p,struct.pack('<I',n&0xffffffff))
def rw(p):return struct.unpack('<H',u.mem_read(p,2))[0]
def rd(p):return struct.unpack('<I',u.mem_read(p,4))[0]
def rect(p):return list(struct.unpack('<4h',u.mem_read(p,8)))
def ret(value=0):
 sp=u.reg_read(UC_X86_REG_SP);ip,cs=struct.unpack('<2H',u.mem_read(0xe0000+sp,4));u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,value>>16);u.reg_write(UC_X86_REG_SP,sp+4);u.reg_write(UC_X86_REG_CS,cs);u.reg_write(UC_X86_REG_IP,ip)
def hook(_,address,size,__):
 global cursor
 history.append(hex(address))
 if address==0xf0000:u.emu_stop();return
 target=traps.get(address)
 if not target:
  if not any(b<=address<b+len(n.segs[i-1]['data']) for i,b in bases.items()):raise RuntimeError(('forbidden',hex(address),list(history)))
  return
 name=ad.names.get(target[2],str(target))if target[0]=='ordinal'and target[1]=='AD_MOD'else str(target);a=arguments();p=linear(a)
 if name=='@XTimer@0GetMilliseconds$qv':ret(clock);return
 if name=='@PortableModule@0GetControlValue$qs':ret(controls[a[0]]);return
 if name in ['@XHeap@0UseHeap$qv','@XHeap@0RestoreHeap$qv']:ret();return
 if name=='@PortableModule@0WantRestart$qv':events.append(dict(kind='restart'));ret();return
 if name in ['@PortableModule@0DoBlankScreen$qv','@PortableModule@0BlankOtherMonitors$qs']:events.append(dict(kind='blank'));ret();return
 if name=='@XSoundDevice@0Play$qnx6XSound':events.append(dict(kind='play',cue=a[2]));ret();return
 if name=='@XSoundDevice@0Stop$qv':events.append(dict(kind='stop'));ret();return
 if name=='@Background@0Validate$qv':events.append(dict(kind='validate'));ret();return
 if name=='@Background@0GetBounds$qn5XRect':u.mem_write(linear(a,2),struct.pack('<4h',0,0,options.width,options.height));ret();return
 if name=='@Background@0GetCanvas$qv':ret(0x90000000);return
 if name=='@XCanvas@0GetDepth$qv':ret(8);return
 if name=='@Sprite@0ISprite$qn7XCanvasn5XRectt1t2t2n10Background':
  sprites[p]['frame']=rect(linear(a,4));sprites[p]['rect']=sprites[p]['frame'][:];u.mem_write(p+0xc,struct.pack('<HH',*far(linear(a,12))));ret();return
 if name.startswith('@Background@0Get') and 'Sprite$qv' in name:
  method=name.split('@0Get')[1].split('Sprite')[0]
  cursor=0 if method=='First' else len(order)-1 if method=='Last' else cursor+1 if method=='Next' else cursor-1
  value=order[cursor]if 0<=cursor<len(order)else 0
  ret((value&15)|((value>>4)<<16));return
 if name in ['@Sprite@0GetSpriteRect$qn5XRect','@Sprite@0GetImageRect$qn5XRect']:
  u.mem_write(linear(a,2),struct.pack('<4h',*sprites[p]['rect' if 'SpriteRect'in name else 'frame']));ret();return
 if name=='@Sprite@0MoveSprite$qss':
  dx,dy=map(signed,a[2:4]);sprites[p]['rect']=[signed(x+(dy if i%2 else dx))for i,x in enumerate(sprites[p]['rect'])];ret();return
 if name=='@Sprite@0MoveSpriteTo$qn5XRect' or target==('external','moveTo'):
  sprites[p]['rect']=rect(linear(a,2));ret();return
 if name=='_EqualXRect':ret(int(rect(p)==rect(linear(a,2))));return
 if name=='_SectXRect':
  x,y=rect(p),rect(linear(a,2));r=[max(x[0],y[0]),max(x[1],y[1]),min(x[2],y[2]),min(x[3],y[3])];hit=r[2]>r[0]and r[3]>r[1];u.mem_write(linear(a,4),struct.pack('<4h',*(r if hit else [0,0,0,0])));ret(int(hit));return
 if name=='_ZeroBaseXRect':
  r=rect(p);u.mem_write(p,struct.pack('<4h',0,0,r[2]-r[0],r[3]-r[1]));ret(a[0]|a[1]<<16);return
 if name=='_OffsetXRect':
  r=rect(p);dx,dy=map(signed,a[2:4]);u.mem_write(p,struct.pack('<4h',*[signed(x+(dy if i%2 else dx))for i,x in enumerate(r)]));ret(a[0]|a[1]<<16);return
 if name.startswith('@Sprite@0Set'):
  kind=name.split('@0Set')[1].split('$')[0]
  if kind=='ImageRect':sprites[p]['frame']=rect(linear(a,2))
  ret();return
 if name=='@Background@0RemoveSprite$qn6Sprites':
  p=linear(a,2);events.append(dict(kind='remove',id=sprites[p]['id'],keep=a[4],rect=sprites[p]['rect'][:],frame=rw(p+0x8e)if p!=klingon else 5,image=sprites[p]['frame'][:]))
  if p in order:order.remove(p)
  ret();return
 if name=='@Background@0AddSprite$qn6Spritet1n5XRect':
  p=linear(a,2);insert=linear(a,4);sprites[p]['rect']=rect(linear(a,6));assert p not in order
  # Original49 AddBefore; NULL InsertFirst.
  order.insert(order.index(insert)if insert in order else 0,p)
  events.append(dict(kind='add',id=sprites[p]['id'],before=sprites[insert]['id']if insert else None,rect=sprites[p]['rect'][:]))
  ret();return
 raise RuntimeError(('unhandled',target,name,hex(address),list(history),a))
u.hook_add(UC_HOOK_BLOCK,hook);u.hook_add(UC_HOOK_INTR,lambda *_:(_ for _ in()).throw(RuntimeError('interrupt')))
def call(seg,off,args):
 u.mem_write(0xeff00,struct.pack('<'+'H'*(len(args)+2),0,0xf000,*[x&65535 for x in args]));u.reg_write(UC_X86_REG_DS,bases[10]//16);u.reg_write(UC_X86_REG_SS,0xe000);u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_SI,0x1357);u.reg_write(UC_X86_REG_DI,0x2468);u.reg_write(UC_X86_REG_CS,bases[seg]//16);u.reg_write(UC_X86_REG_IP,off)
 u.emu_start(bases[seg]+off,0,count=300000,timeout=2000000)
 assert u.reg_read(UC_X86_REG_CS)==0xf000,(hex(off),list(history))
 assert u.reg_read(UC_X86_REG_SP)==0xff04 and u.reg_read(UC_X86_REG_SI)==0x1357 and u.reg_read(UC_X86_REG_DI)==0x2468
 return u.reg_read(UC_X86_REG_AX)|u.reg_read(UC_X86_REG_DX)<<16
u.mem_write(variables['@PortableModule@0theirModule'],struct.pack('<HH',*far(module)))
u.mem_write(vt+4,struct.pack('<HH',0x14f6,bases[2]//16));u.mem_write(module,struct.pack('<HH',*far(vt)));u.mem_write(module+0xe,struct.pack('<HH',*far(bg)))
for i,r in enumerate(rects):
 u.mem_write(bases[7]+0x818+i*4,struct.pack('<HH',i+1,0x8700));u.mem_write(bases[7]+0x82c+i*4,struct.pack('<HH',i+11,0x8700));u.mem_write(bases[7]+0x840+i*4,struct.pack('<HH',i*8,0x8800));u.mem_write(0x88000+i*8,struct.pack('<4h',*r))
u.mem_write(bases[7]+0xe,struct.pack('<4h',0,0,options.width,options.height));ww(bases[7]+0x14,options.height);ww(bases[7]+6,3)
u.mem_write(bases[10]+0x31c,struct.pack('<4h',0,0,135,71));ww(bases[10]+0x324,27);u.mem_write(bases[9]+0x14,struct.pack('<4h',0,0,135,71));ww(bases[10]+0x52,-1)
for o,c in [(0x85a,1603),(0x85e,1602),(0x862,1600),(0x866,1601),(0x86a,1905)]:u.mem_write(bases[7]+o,struct.pack('<HH',c,0x8700))
def start(seed,reproduce=50,klingon_value=20,asynchronous=1):
 global events,order,cursor,clock,controls
 events=[];order=[];cursor=-1;clock=0;controls=[reproduce,klingon_value,1];dd(bases[10]+0x2fe,seed);ww(bases[10]+0x52,-1);ww(bases[10]+0x8e,0)
 for i,p in enumerate(actors):
  u.mem_write(p,b'\0'*0x98);u.mem_write(p,struct.pack('<HH',0x1194,bases[3]//16));sprites[p]=dict(id=i,rect=rects[0][:],frame=rects[0][:]);frame=call(1,0x3db,[])%5
  # Original constructor3:008c; declared savedcanvas rectangle80x80.
  u.mem_write(0x8a000,struct.pack('<4h',0,0,80,80));call(3,0x8c,far(p)+far(bg)+far(0x8a000)+[frame,1 if i>=5 else 0,1 if 0<i<5 else 0])
  u.mem_write(module+(0x12+i*4 if i<5 else 0x26+(i-5)*4),struct.pack('<HH',*far(p)))
 u.mem_write(klingon,b'\0'*0x80);u.mem_write(klingon,struct.pack('<HH',0x0d14,bases[4]//16));sprites[klingon]=dict(id=7,rect=[0,0,135,71],frame=[0,0,135,71]);u.mem_write(module+0x2e,struct.pack('<HH',*far(klingon)))
 for o,v in [(8,reproduce),(10,klingon_value),(12,1),(0x872,asynchronous)]:ww(bases[7]+o,v)
 call(3,0xe59,[reproduce]);dd(module+0x32,500);dd(module+0x36,800);dd(module+0x3a,1200);dd(module+0x3e,1500);dd(module+0x46,500);dd(bases[7]+0x86e,1000)
 call(2,0x13c5,far(module));events.clear()
def snapshot():
 return dict(seed=rd(bases[10]+0x2fe),minimum=signed(rw(bases[7]+0x816)),heights=list(struct.unpack('<1024h',u.mem_read(bases[7]+0x16,2048))),order=[sprites[p]['id']for p in order],actors=[dict(words=list(struct.unpack('<27H',u.mem_read(p+0x62,54))),rect=sprites[p]['rect'][:],frame=sprites[p]['frame'][:])for p in actors],klingon=dict(words=list(struct.unpack('<15H',u.mem_read(klingon+0x62,30))),rect=sprites[klingon]['rect'][:],frame=sprites[klingon]['frame'][:]),nextAmbient=rd(module+0x32),choice=signed(rw(bases[10]+0x52)),pauseLatch=rw(bases[10]+0x8e),active=rw(bases[7]+0x854),clear=rw(bases[7]+12))

start(options.seed,options.reproduce,options.klingon,options.asynchronous)
initial=snapshot();rows=[];samples=[];state_hash=hashlib.sha256();event_hash=hashlib.sha256();prefixes={};phases=set();klingon_phases=set();clears=0
encode=lambda value:json.dumps(value,separators=(',',':')).encode()+b'\n'
for frame in range(options.frames):
 clock=frame*options.step_ms;events.clear();call(2,0x152a,far(module));state=snapshot()
 state_hash.update(encode(state));event_hash.update(encode(events))
 actor_phases={row['words'][6]for row in state['actors']};kp=state['klingon']['words'][0]
 unseen=not actor_phases.issubset(phases)or kp not in klingon_phases
 phases.update(actor_phases);klingon_phases.add(kp);clears+=sum(e['kind']=='blank'for e in events)
 if options.summary:
  if unseen or frame%1000==0 or frame==options.frames-1:samples.append(dict(now=clock,state=state,events=events[:]))
  if frame in [100,600]:prefixes[str(frame+1)]=dict(state=state_hash.hexdigest(),events=event_hash.hexdigest())
 else:rows.append(dict(now=clock,state=state,events=events[:]))
result=dict(initial=initial,seed=options.seed,reproduce=options.reproduce,klingon=options.klingon,asynchronous=options.asynchronous,
 width=options.width,height=options.height,
 durations={'1600':1200,'1601':1500,'1602':800,'1603':1000},
 stepMilliseconds=options.step_ms,frameCount=options.frames,sourceSha256=hashlib.sha256(source.read_bytes()).hexdigest(),
 contract='Original2/3/4, caller-supplied clock; declared logical Sprite/Background services; synthetic audio fixture durations [800,1000,1200,1500]ms')
if options.summary:result.update(stateSha256=state_hash.hexdigest(),eventsSha256=event_hash.hexdigest(),prefixSha256=prefixes,samples=samples,actorPhases=sorted(phases),klingonPhases=sorted(klingon_phases),clearCount=clears)
else:result['cases']=rows
options.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
print('Probed',options.frames,'original Tribbles callbacks;',len(phases),'actor phases;',len(klingon_phases),'Klingon phases;',clears,'clears')
