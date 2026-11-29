#!/usr/bin/env python3
"""Execute hash-pinned original Scotty audio scheduling and director decisions.

Optional dependency: Unicorn. Only SCOTTYS8:0229..05d5 and SCOTTYS2:064c..0c94
execute in bounded private memory. WAV integer lengths, fixed random words,
widget Done/line-change inputs and sound/canvas calls are explicit contracts.
This qualifies sound selection and ordering, not native widget animation or AV
alignment. No original OS, audio output, executable bytes or media are exported.
"""
import sys,struct,json,hashlib
from pathlib import Path

from ne16 import NE
from admission import sound_lengths
from unicorn import *
from unicorn.x86_const import *
root=Path(sys.argv[1])
HASHES={'SCOTTYS.AD':'782536566d3a8e8a93342a12d413321c1a95d476c1c321769f86105524f9ae6b',
 'AD_MOD.DLL':'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306',
 'ST_SND.DLL':'127044f4e7c86ed7b6a024061f80bbd7b153235ded34465ba6b46b095908cd17'}
for name,expected in HASHES.items():
 if hashlib.sha256((root/name).read_bytes()).hexdigest()!=expected:raise ValueError('Unqualified original '+name)
m=NE(root/'SCOTTYS.AD');a=NE(root/'AD_MOD.DLL');lengths=sound_lengths(root/'ST_SND.DLL')['milliseconds']
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000);code=bytearray(m.segs[7]['data']);traps={};names={}
def trap(n):
 if n not in names:names[n]=0x100+8*len(names);traps[0xf0000+names[n]]=n
 return names[n],0xf000
s=m.segs[7];p=s['offset']+s['size']
for j in range(m.u16(p)):
 w,k,o,x,y=struct.unpack_from('<BB3H',m.b,p+2+8*j);t=m.relocs[7][o]
 if t==('ordinal','AD_MOD',86):d=(0,0x9000)
 elif t[0]=='ordinal':d=trap(a.names[t[2]])
 elif t==('internal',1,845):d=trap('random')
 elif t[0]=='internal'and t[1]==8:d=(t[2],0x1000)
 else:d=trap(str(t))
 seen=set();at=o
 while at!=65535:
  if at in seen:raise ValueError('cycle')
  seen.add(at);nxt=struct.unpack_from('<H',code,at)[0]
  if w==2:struct.pack_into('<H',code,at,d[1])
  elif w==3:struct.pack_into('<HH',code,at,*d)
  elif w==5:struct.pack_into('<H',code,at,d[0])
  else:raise ValueError(w)
  if k&4:break
  at=nxt
u.mem_write(0x10000,bytes(code));u.mem_write(0x80000,m.segs[22]['data']);obj=0xb0000
ptr=lambda p:(p&15,p>>4)
lin=lambda ar,i=0:ar[i]+16*ar[i+1]
def write(p,fmt,*vs):u.mem_write(p,struct.pack(fmt,*vs))
def args():return struct.unpack('<8H',u.mem_read(0xe0000+u.reg_read(UC_X86_REG_SP)+4,16))
def ret(v=0):
 sp=u.reg_read(UC_X86_REG_SP);ip,cs=struct.unpack('<HH',u.mem_read(0xe0000+sp,4));u.reg_write(UC_X86_REG_SP,sp+4);u.reg_write(UC_X86_REG_AX,v&65535);u.reg_write(UC_X86_REG_DX,v>>16);u.reg_write(UC_X86_REG_CS,cs);u.reg_write(UC_X86_REG_IP,ip)
def far(p):return (p&15)|((p>>4)<<16)
write(0x90000,'<HH',*ptr(0xb0100));write(0xb0100,'<HH',*ptr(0xb0200));write(0xb0208,'<HH',*trap('load'));write(0x803f8,'<HH',*ptr(0xb0300))
for i in range(11):write(0xb0400+32*i,'<HH',*ptr(0xb0380))
write(0xb0380,'<HH',*trap('free'))

# Relocate selected director segment. Cross references are trapped unless scheduler.
c2=bytearray(m.segs[1]['data']);s2=m.segs[1];rp=s2['offset']+s2['size']
for j in range(m.u16(rp)):
 w,k,o,x,y=struct.unpack_from('<BB3H',m.b,rp+2+8*j);t=m.relocs[1][o]
 if t[0]=='internal'and t[1]==8:d=(t[2],0x1000)
 elif t==('internal',3,902):d=trap('done')
 elif t==('internal',1,845):d=trap('random')
 elif t[0]=='ordinal':d=trap(a.names[t[2]] if t[1]=='AD_MOD'else str(t))
 else:d=trap(str(t))
 at=o;seen=set()
 while at!=65535:
  if at in seen:raise RuntimeError('cycle2')
  seen.add(at);nxt=struct.unpack_from('<H',s2['data'],at)[0]
  if w==2:struct.pack_into('<H',c2,at,d[1])
  elif w==3:struct.pack_into('<HH',c2,at,*d)
  elif w==5:struct.pack_into('<H',c2,at,d[0])
  else:raise ValueError(w)
  if k&4:break
  at=nxt
u.mem_write(0x20000,bytes(c2));director=0xb1000;canvas=0xb1800;cv=0xb1900;wv=0xb1a00
write(0x803d2,'<HH',*ptr(canvas));write(canvas,'<HH',*ptr(cv));write(cv+0x24,'<HH',*trap('origin'))
write(wv+4,'<HH',*trap('widget-time'));write(wv+0x18,'<HH',*trap('line-changed'))
for i in range(8):write(0xb2000+256*i,'<HH',*ptr(wv))
traps[0x205b4]='pause' # Declared converted pause, outside bounded director routine.
clock=1000;events=[];randoms=iter([]);widgets={};pause=0

def hook(_u,address,size,_):
 if address==0xf0000:u.emu_stop();return
 n=traps.get(address)
 if n is None:
  if not any(lo<=address<hi for lo,hi in[(0x10229,0x104b7),(0x104ce,0x105d6),(0x2064c,0x20c95)]):raise RuntimeError(('forbidden',hex(address)))
  return
 ar=args()
 if n=='random':v=next(randoms);events.append(['random',v]);ret(v)
 elif 'GetMilliseconds'in n:ret(clock)
 elif n=='done':ret(int(widgets[(lin(ar)-0xb2000)//256].get('done',False)))
 elif n=='line-changed':ret(int(widgets[(lin(ar)-0xb2000)//256].get('changed',False)))
 elif n=='widget-time':events.append(['widget',int((lin(ar)-0xb2000)//256)]);ret()
 elif n=='pause':ret(pause)
 elif 'GSave'in n or 'GRestore'in n or n=='origin':ret()

 elif n=='load':cue=ar[2]+ar[3];events.append(['load',cue]);ret(far(0xb0400+32*(cue-1100)))
 elif 'GetSoundLength'in n:ret(lengths[str(1100+(lin(ar)-0xb0400)//32)])
 elif 'XSoundDevice@0Play'in n:events.append(['cue',1100+(lin(ar,2)-0xb0400)//32]);ret(1)
 elif 'XSoundDevice@0Stop'in n:events.append(['stop']);ret()
 elif n=='free':events.append(['free']);ret()
 else:raise RuntimeError((n,ar))
u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *args:(_ for _ in()).throw(RuntimeError('interrupt')))
def call(off,segment=0x1000,target=obj):
 for r in[UC_X86_REG_AX,UC_X86_REG_BX,UC_X86_REG_CX,UC_X86_REG_DX,UC_X86_REG_BP,UC_X86_REG_SI,UC_X86_REG_DI]:u.reg_write(r,0)
 for r,v in[(UC_X86_REG_CS,segment),(UC_X86_REG_IP,off),(UC_X86_REG_DS,0x8000),(UC_X86_REG_SS,0xe000),(UC_X86_REG_SP,0xff00)]:u.reg_write(r,v)
 write(0xeff00,'<4H',0,0xf000,*ptr(target));u.emu_start(segment*16+off,0xfffff,count=30000,timeout=1000000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('bound')

initial=bytes(u.mem_read(0,0x100000))
def get_state():
 state,pending=struct.unpack('<HH',u.mem_read(obj+4,4));soundptr=struct.unpack('<HH',u.mem_read(obj+8,4));sound=1100+(lin(soundptr)-0xb0400)//32 if any(soundptr)else None
 return dict(state=state,pending=pending,sound=sound,deadline=struct.unpack('<I',u.mem_read(obj+12,4))[0],
  asyncCapable=bool(struct.unpack('<H',u.mem_read(obj+16,2))[0]),previous=struct.unpack('<h',u.mem_read(0x803d0,2))[0])
def preset(inputs):
 global clock,events,randoms,widgets,pause
 u.mem_write(0,initial);clock=inputs.get('now',1000);events=[];randoms=iter(inputs.get('random',[]));widgets={};pause=inputs.get('pause',0)
 u.mem_write(obj,b'\0'*18);write(obj+4,'<HH',inputs.get('state',100),inputs.get('pending',0));write(obj+12,'<IH',inputs.get('deadline',0),int(inputs.get('asyncCapable',True)));write(0x803d0,'<H',inputs.get('previous',-1)&65535)
 if inputs.get('sound')is not None:write(obj+8,'<HH',*ptr(0xb0400+32*(inputs['sound']-1100)))
 write(0x80052,'<H',int(inputs.get('asyncCapable',True)))
def scheduler_case(inputs):
 preset(inputs);call(0x551 if inputs.get('selector')else 0x23a)
 return dict(input=inputs,expected=get_state(),events=events)
def director_case(inputs):
 global widgets
 preset(inputs);stage=inputs['stage'];u.mem_write(director,b'\0'*128);write(director+4,'<HH',*ptr(obj));write(director+0x58,'<H',stage)
 write(0x803cc,'<I',inputs.get('finishAt',0));widgets={int(k):v for k,v in inputs.get('widgets',{}).items()}
 for i,widget in widgets.items():
  write(director+8+4*i,'<HH',*ptr(0xb2000+256*i));write(director+0x28+2*i,'<H',int(widget.get('enabled',True)))
 call(0x64c,0x2000,director)
 return dict(input=inputs,expected=dict(audio=get_state(),stage=struct.unpack('<H',u.mem_read(director+0x58,2))[0],finishAt=struct.unpack('<I',u.mem_read(0x803cc,4))[0]),events=events)

def generate():
 scheduler=[]
 for pending in range(1,13):scheduler.append(scheduler_case(dict(pending=pending)))
 for r in range(9):
  for second in([0,1]if r==8 else[0]):scheduler.append(scheduler_case(dict(selector=True,random=[r,second])))
 scheduler.append(scheduler_case(dict(selector=True,previous=2,random=[2,2,7])))
 for state in[1,3,100]:
  for async_ in[False,True]:
   for now in[999,1000,1001,1400]:
    for pending in[0,5]:scheduler.append(scheduler_case(dict(state=state,asyncCapable=async_,now=now,pending=pending,deadline=1000,sound=1100,random=[0])))
 for r in[0,1]:scheduler.append(scheduler_case(dict(state=1,random=[r])))
 # Signed 32-bit original difference and unsigned sound-clock wrapping.
 for now,deadline in[(0xfffffff0,0xffffffe0),(0xfffffff0,0),(10,0xfffffff0)]:scheduler.append(scheduler_case(dict(state=1,now=now,deadline=deadline,random=[1])))
 director_cases=[]
 for stage,slot in enumerate([0,4,5,3,6,7,1,2]):
  for async_ in[False,True]:
   for mode in['missing','disabled','busy','done','changed']:
    for odd in([0,1]if mode=='changed'else[1]):
     widgets={}if mode=='missing'else{str(slot):dict(enabled=mode!='disabled',done=mode=='done',changed=mode=='changed')}
     director_cases.append(director_case(dict(stage=stage,widgets=widgets,asyncCapable=async_,random=[odd,2,3],deadline=1000,pause=15000)))
 for now in[999,1000,1001,18000,18001]:
  director_cases.append(director_case(dict(stage=8,now=now,deadline=1000,finishAt=18000)))
 return dict(sourceHashes=HASHES,lengths={str(i):lengths[str(i)]for i in range(1100,1111)},
  qualification='Whole original sound Time/selector and director decision routines; declared widget Done/line-change, converted pause, fixed random words, WAV lengths and no-op canvas/sound callbacks. Native widget animation and AV clock alignment are not qualified.',
  scheduler=scheduler,director=director_cases)
if __name__=='__main__':
 result=generate();Path(sys.argv[2]).write_text(json.dumps(result,separators=(',',':'))+'\n');print(len(result['scheduler']),'original Scotty scheduler cases;',len(result['director']),'director decisions')
