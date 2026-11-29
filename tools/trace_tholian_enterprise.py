#!/usr/bin/env python3
"""Execute original Tholian Enterprise placement, jitter and cache draw requests.

Original THOLIAN3 routines and THOLIAN1 integer/float conversion helpers run
in one bounded MiB with hash-pinned read-only originals. Shared XEnterprise
artwork, Sprite canvas operations and viewport dimensions are explicit graphics
contracts; draw requests are recorded instead of executing Windows or host APIs.
Unknown services, interrupts and instruction/time/heap exhaustion abort.
This qualifies scene geometry, jitter, deadlines and module RNG, not the shared
procedural Enterprise painter or complete Windows dirty-region scheduling.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from ne16 import NE

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path)
parser.add_argument('--output',type=Path,required=True)
options=parser.parse_args()
hashes={'THOLIAN.AD':'68ec713409db4250092cce22e08d9afb2f4d71fc36044f5c1f33a8df116fa0f2',
        'AD_MOD.DLL':'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'}
for name,digest in hashes.items():
 if hashlib.sha256((options.source/name).read_bytes()).hexdigest()!=digest:raise ValueError('Unqualified original '+name)
from unicorn import *
from unicorn.x86_const import *
m=NE(options.source/'THOLIAN.AD');a=NE(options.source/'AD_MOD.DLL')
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000)
# Unicorn does not supply the initialized x87 environment of the Windows host.
# An empty tag stack and extended precision make repeated callbacks independent.
u.reg_write(UC_X86_REG_FPCW,0x037f);u.reg_write(UC_X86_REG_FPTAG,0xffff)
base=lambda s:0x10000+(s-1)*0x4000
sel=lambda s:base(s)//16
ww=lambda p,n:u.mem_write(p,struct.pack('<H',n&65535))
rw=lambda p:struct.unpack('<H',u.mem_read(p,2))[0]
ptr=lambda p:(p&15,p>>4)
lin=lambda ar,i=0:ar[i]+16*ar[i+1]
traps={};ext={};vars={};newptr=0x80000
def alloc(n=1024):
 global newptr
 p=newptr;newptr+=(n+15)//16*16
 if newptr>=0xd0000:raise RuntimeError('Private heap exhausted')
 return p
def trap(name):
 if name not in ext:
  off=0x100+len(ext)*8;ext[name]=off;traps[0xf0000+off]=name
 return ext[name],0xf000
for i,s in enumerate(m.segs,1):u.mem_write(base(i),s['data'])
for i,s in enumerate(m.segs,1):
 if not s['flags']&0x100:continue
 p=s['offset']+s['size']
 for k in range(m.u16(p)):
  width,kind,off,x,y=struct.unpack_from('<BB3H',m.b,p+2+8*k);t=m.relocs[i-1][off]
  if t[0]=='internal':target=(t[2],sel(t[1]))
  elif t[0]=='ordinal':
   name=a.names.get(t[2],str(t)) if t[1]=='AD_MOD' else str(t)
   if name.startswith('@') and 'their' in name:
    if name not in vars:vars[name]=0x70000+len(vars)*32
    target=ptr(vars[name])
   else:target=trap(name)
  elif t[0]=='entry':target=(m.entries[t[1]][1],sel(m.entries[t[1]][0]))
  elif t[0]=='osfixup':continue
  else:raise ValueError(t)
  at=off;seen=set()
  while at!=65535:
   if at in seen:raise RuntimeError('Relocation cycle')
   seen.add(at)
   if width==2:u.mem_write(base(i)+at,struct.pack('<H',target[1]))
   elif width==3:u.mem_write(base(i)+at,struct.pack('<HH',*target))
   elif width==5:u.mem_write(base(i)+at,struct.pack('<H',target[0]))
   else:raise ValueError(width)
   if kind&4:break
   at=struct.unpack_from('<H',s['data'],at)[0]
for s,o,name in [(1,5758,'setjmp'),(8,0,'catchptr'),(8,57,'catchpop')]:traps[base(s)+o]=name
canvas=alloc(16);vtable=alloc(192)
u.mem_write(canvas,struct.pack('<HH',*ptr(vtable)))
for slot in range(0,192,4):u.mem_write(vtable+slot,struct.pack('<HH',*trap('canvas:'+str(slot))))
images={};bounds={};events=[];seen_services=set();clock=0
sprites={};viewport=[0,0,640,480]
read_rect=lambda p:list(struct.unpack('<4h',u.mem_read(p,8)))
def write_rect(p,r):u.mem_write(p,struct.pack('<4H',*(v&65535 for v in r)))
def args(n=14):return list(struct.unpack('<'+'H'*n,u.mem_read(u.reg_read(UC_X86_REG_SS)*16+u.reg_read(UC_X86_REG_SP)+4,n*2)))
def ret(value=0,cleanup=0):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 off,seg=struct.unpack('<HH',u.mem_read(ss+sp,4));u.reg_write(UC_X86_REG_SP,sp+4+cleanup)
 u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,(value>>16)&65535)
 u.reg_write(UC_X86_REG_CS,seg);u.reg_write(UC_X86_REG_IP,off)
def far(p):return (p&15)|((p>>4)<<16)
def hook(_u,address,size,_):
 if address==0xf0000:u.emu_stop();return
 name=traps.get(address)
 if name is None:
  if not(base(3)<=address<base(3)+len(m.segs[2]['data']) or base(1)+0xc46<=address<base(1)+0xc62 or base(1)+0xced<=address<base(1)+0xd3d or base(1)+0xb51<=address<base(1)+0xbaf):
   raise RuntimeError(('Unqualified execution',hex(address)))
  return
 ar=args();seen_services.add(name)
 if name=='@Background@0GetBounds$qn5XRect':write_rect(lin(ar,2),viewport);ret()
 elif name in ['setjmp','@PUSHFARCATCH$QNQL$V']:ret(0,4)
 elif name=='@Background@0GetCanvas$qv':ret(far(canvas))
 elif name=='@XCanvas@0GetDepth$qv':ret(8)
 elif name in ['canvas:0','canvas:68','canvas:72','catchptr','catchpop','@POPFARCATCH$QV']:ret()
 elif name=='@XCanvas@0CopyPixelsMask$qn7XCanvast1nx5XRectt3t3':
  events.append(dict(kind='masked-copy',canvas=lin(ar),fromCanvas=lin(ar,2),maskCanvas=lin(ar,4),source=read_rect(lin(ar,6)),mask=read_rect(lin(ar,8)),rect=read_rect(lin(ar,10))));ret()
 elif name=='_ZeroBaseXRect':
  r=read_rect(lin(ar));write_rect(lin(ar),[0,0,r[2]-r[0],r[3]-r[1]]);ret(ar[0]|ar[1]<<16)
 elif name=='_OffsetXRect':
  r=read_rect(lin(ar));dx,dy=[v if v<32768 else v-65536 for v in ar[2:4]]
  write_rect(lin(ar),[r[0]+dx,r[1]+dy,r[2]+dx,r[3]+dy]);ret(ar[0]|ar[1]<<16)
 elif name=='@Sprite@0$bctr$qv':
  target=lin(ar) or alloc(122);sprites[target]=[0,0,180,82];ret(far(target))
 elif name=='@XEnterprise@0$bctr$qv':ret(far(alloc(64)))
 elif name=='@XEnterprise@0IXEnterprise$qn7XCanvas':ret(1)
 elif name in ['@XEnterprise@0GetFrontCanvas$qv','@XEnterprise@0GetFrontMask$qv']:ret(far(canvas))
 elif name=='@XEnterprise@0DrawFront$qn7XCanvas6XPoints':events.append(dict(kind='draw-front',point=ar[4:6],phase=ar[6]));ret()
 elif name=='@XArtDatabase@0GetBounds$qssn5XRect':write_rect(lin(ar,4),[0,0,180,82]);ret()
 elif name=='@Sprite@0ISprite$qn7XCanvasn5XRectt1t2t2n10Background':sprites[lin(ar)]=read_rect(lin(ar,10));ret()
 elif name=='@Sprite@0Draw$qn7XCanvas':events.append(dict(kind='draw-sprite',rect=sprites[lin(ar)][:]));ret()
 elif name=='@Sprite@0GetSpriteRect$qn5XRect':write_rect(lin(ar,2),sprites[lin(ar)]);ret()
 elif name=='@Sprite@0MoveSpriteTo$qn5XRect':
  sprites[lin(ar)]=read_rect(lin(ar,2));events.append(dict(kind='move',rect=sprites[lin(ar)][:]));ret()
 else:raise RuntimeError(('Unqualified service',name,ar))
u.hook_add(UC_HOOK_CODE,hook)
u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError(('Forbidden interrupt',a[1]))))
u.reg_write(UC_X86_REG_DS,sel(10));u.reg_write(UC_X86_REG_SS,0xe000)
def call(segment,offset,ar):
 preserved=(u.reg_read(UC_X86_REG_SI),u.reg_read(UC_X86_REG_DI))
 u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(ar)),0,0xf000,*(v&65535 for v in ar)))
 u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_CS,sel(segment));u.reg_write(UC_X86_REG_IP,offset)
 u.emu_start(base(segment)+offset,0xfffff,count=1000000,timeout=1000000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Instruction/time limit')
 if preserved!=(u.reg_read(UC_X86_REG_SI),u.reg_read(UC_X86_REG_DI)):raise RuntimeError(('Callee-saved register corruption',segment,hex(offset)))
 return u.reg_read(UC_X86_REG_AX)+65536*u.reg_read(UC_X86_REG_DX)
for off in [0x6d4,0x6d8]:
 c=alloc(16);u.mem_write(c,struct.pack('<HH',*ptr(vtable)));u.mem_write(base(10)+off,struct.pack('<HH',*ptr(c)))
obj=alloc(122);outrect=alloc(8);timeptr=alloc(4);rows=[]
def rng():return struct.unpack('<I',u.mem_read(base(10)+0x51e,4))[0]
def state():return dict(rect=sprites[obj][:],directions=list(struct.unpack('<2h',u.mem_read(obj+0x76,4))),seed=rng())
for viewport in [[0,0,640,480],[10,20,863,380],[0,0,320,240]]:
 for seed in [1,42,1992,12345]:
  u.mem_write(base(10)+0x6be,struct.pack('<4h',*viewport));ww(base(10)+0x6ec,viewport[2]-viewport[0]);ww(base(10)+0x6ee,viewport[3]-viewport[1]);
  u.mem_write(base(10)+0x51e,struct.pack('<I',seed));call(3,0,[*ptr(obj)]);call(3,0xb1,[*ptr(obj),*ptr(canvas)]);initial=state()
  call(3,0x33c,[*ptr(obj),*ptr(outrect)]);placement=read_rect(outrect);sprites[obj]=placement[:]
  cache=[placement[0]-30,placement[1]-30,placement[2]+30,placement[3]+30];write_rect(base(10)+0x6dc,cache)
  afterPlacement=state();frames=[]
  for i in range(501):
   events.clear();clock=i*50;large=i%3!=0;due=i%4!=0
   call(3,0x303,[*ptr(obj)]);call(3,0x4cb,[*ptr(obj),int(large),int(due)])
   call(3,0x427,[*ptr(obj),*ptr(canvas)])
   for e in events:
    if e['kind']=='masked-copy':
     e['canvas']='screen';e['fromCanvas']='cache-large';e['maskCanvas']='cache-large-mask'
   u.mem_write(timeptr,struct.pack('<I',clock));nextAt=call(3,0x6ce,[*ptr(obj),*ptr(timeptr)])
   frames.append(dict(at=clock,large=large,due=due,**state(),nextAt=nextAt,events=events[:]))
  rows.append(dict(viewport=viewport,seed=seed,initial=initial,placement=placement,cache=cache,afterPlacement=afterPlacement,frames=frames))
options.output.write_text(json.dumps(dict(sourceHashes=hashes,rows=rows,services=sorted(seen_services)),separators=(',',':'))+'\n');print(len(rows),'profiles')
