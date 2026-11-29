#!/usr/bin/env python3
"""Execute original Tholian Web bitmap-bank setup and six mesh stamp modes.

Hash-pinned originals are read-only. Original THOLIAN6 arithmetic, constructors,
view selection and drawing run with its original THOLIAN1 PRNG in one bounded
MiB. Explicit synthetic canvas contracts record masked copies, cached mask AND
copies, flips and rectangle operations. No Windows or host API executes. Unknown
services, interrupts and instruction/time/heap exhaustion abort. Fixtures qualify
stamp geometry and ordered RNG at supplied callbacks, not the module's dirty
region scheduler, native palette realization or historical CPU cadence.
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
bitmap_bounds={2400:(81,3),2401:(59,59),2402:(90,5),2403:(67,67)}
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
  if not(base(6)<=address<base(6)+len(m.segs[5]['data']) or base(1)+0xc46<=address<base(1)+0xc62 or base(1)+0xced<=address<base(1)+0xd3d or base(2)+0x1645<=address<base(2)+0x17c9):
   raise RuntimeError(('Unqualified execution',hex(address)))
  return
 ar=args();seen_services.add(name)
 if name=='@XObject@0$bnew$qui':ret(far(alloc(ar[0])))
 elif name=='@XObject@0$bctr$qv':ret(ar[0]|ar[1]<<16)
 elif name in ['@XImage@0$bctr$qv','@WinOffScreenCanvas@0$bctr$qv']:
  p=lin(ar) or alloc(32);u.mem_write(p,struct.pack('<HH',*ptr(vtable)));ret(far(p))
 elif name=='@WinOffScreenCanvas@0IOffScreenCanvas$qnx5XRectnx7XCanvass':bounds[lin(ar)]=read_rect(lin(ar,2));ret()
 elif name=='@Background@0GetBounds$qn5XRect':write_rect(lin(ar,2),[0,0,640,480]);ret()
 elif name in ['setjmp','@PUSHFARCATCH$QNQL$V']:ret(0,4)
 elif name=='@Background@0GetCanvas$qv':ret(far(canvas))
 elif name=='@XCanvas@0GetDepth$qv':ret(8)
 elif name=='@XImage@0LoadImage$qss' or name=='@XImage@0LoadMask$qss':
  images[lin(ar)]={'bitmap':ar[2]+ar[3],'mask':'LoadMask' in name};ret(1)
 elif name=='@XImage@0GetBounds$qn5XRect':
  w,h=bitmap_bounds[images[lin(ar)]['bitmap']];write_rect(lin(ar,2),[0,0,w,h]);ret()
 elif name=='canvas:144':events.append(dict(kind='image',canvas=lin(ar),image=images[lin(ar,2)],rect=read_rect(lin(ar,4))));ret()
 elif name=='canvas:32':events.append(dict(kind='mode',canvas=lin(ar),mode=ar[2]));ret()
 elif name=='canvas:156':ret()
 elif name=='@XPalette@0SetPaletteEntry$qsnx9XRGBColor':
  events.append(dict(kind='palette',index=ar[2],rgb=list(struct.unpack('<3H',u.mem_read(lin(ar,3),6)))));ret()
 elif name=='@XTimer@0GetMilliseconds$qv':ret(clock)
 elif name in ['canvas:0','canvas:68','canvas:72','catchptr','catchpop','@POPFARCATCH$QV']:ret()
 elif name=='@XCanvas@0FlipCanvas$qnx5XRectss':events.append(dict(kind='flip',canvas=lin(ar),rect=read_rect(lin(ar,2)),flip=ar[4:6]));ret()
 elif name=='@XCanvas@0CopyPixels$qn7XCanvasnx5XRectt2':
  events.append(dict(kind='copy',canvas=lin(ar),fromCanvas=lin(ar,2),source=read_rect(lin(ar,4)),rect=read_rect(lin(ar,6))));ret()
 elif name=='@XCanvas@0CopyPixelsMask$qn7XCanvast1nx5XRectt3t3':
  events.append(dict(kind='masked-copy',canvas=lin(ar),fromCanvas=lin(ar,2),maskCanvas=lin(ar,4),source=read_rect(lin(ar,6)),mask=read_rect(lin(ar,8)),rect=read_rect(lin(ar,10))));ret()
 elif name=='_SectXRect':
  a,b=read_rect(lin(ar)),read_rect(lin(ar,2));r=[max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])]
  write_rect(lin(ar,4),r);ret(r[0]<r[2] and r[1]<r[3])
 elif name=='_ZeroBaseXRect':
  r=read_rect(lin(ar));write_rect(lin(ar),[0,0,r[2]-r[0],r[3]-r[1]]);ret(ar[0]|ar[1]<<16)
 elif name=='_SetXRect':write_rect(lin(ar),ar[2:6]);ret(ar[0]|ar[1]<<16)
 elif name=='_OffsetXRect':
  r=read_rect(lin(ar));dx,dy=[v if v<32768 else v-65536 for v in ar[2:4]]
  write_rect(lin(ar),[r[0]+dx,r[1]+dy,r[2]+dx,r[3]+dy]);ret(ar[0]|ar[1]<<16)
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
u.mem_write(base(10)+0x6be,struct.pack('<4h',0,0,640,480))
call(6,0x406,[*ptr(canvas)])
u.mem_write(base(10)+0x6dc,struct.pack('<4h',240,200,400,280))
for off in [0x6d0,0x6d4,0x6d8]:
 c=alloc(16);u.mem_write(c,struct.pack('<HH',*ptr(vtable)));u.mem_write(base(10)+off,struct.pack('<HH',*ptr(c)))
cacheNames={rw(base(10)+off)+16*rw(base(10)+off+2):name for off,name in [(0x6d0,'cache-small'),(0x6d4,'cache-large'),(0x6d8,'cache-large-mask')]};cacheNames[canvas]='screen'
mesh=alloc(36);rptr=alloc(8);rows=[]
bankNames={rw(base(9)+off)+16*rw(base(9)+off+2):name for off,name in [(0,'h-small'),(4,'h-large'),(8,'h-small-mask'),(12,'h-large-mask'),(16,'down-left-small'),(20,'down-right-small'),(24,'down-left-small-mask'),(28,'down-right-small-mask'),(32,'down-left-large'),(36,'down-right-large'),(40,'down-left-large-mask'),(44,'down-right-large-mask')]}
for seed in [1,42,1992]:
 for mode in range(6):
  for large in [0,1]:
   for speed in [2,4,6]:
    call(6,0xc07,[*ptr(mesh)]);call(6,0x1639,[*ptr(mesh),mode,large,speed]);u.mem_write(base(10)+0x51e,struct.pack('<I',seed));frames=[]
    for i in range(80):
     rect=([-20,-20,-1,-1] if i==0 else [700,500,740,530] if i==1 else [-2,10,60,32] if i==2 else [620,470,666,516] if i==3 else [288+(i%5),228,352+(i%5),253] if i%3==0 else [30,80,77,127] if i%3==1 else [288+(i%5),228,352+(i%5),252])
     u.mem_write(rptr,struct.pack('<4h',*rect));events.clear();call(6,0x1147,[*ptr(mesh),*ptr(canvas),*ptr(rptr)])
     commands=[]
     for e in events:
      if e['kind']=='masked-copy':commands.append(dict(kind='masked-copy',canvas=cacheNames[e['canvas']],sourceBank=bankNames[e['fromCanvas']],maskBank=bankNames[e['maskCanvas']],source=e['source'],mask=e['mask'],rect=e['rect']))
      elif e['kind']=='copy':commands.append(dict(kind='copy',mode=1,canvas=cacheNames[e['canvas']],sourceBank=bankNames[e['fromCanvas']],source=e['source'],rect=e['rect']))
     frames.append(dict(input=rect,rect=list(struct.unpack('<4h',u.mem_read(rptr,8))),texture=list(struct.unpack('<4h',u.mem_read(mesh+4,8))),seed=struct.unpack('<I',u.mem_read(base(10)+0x51e,4))[0],commands=commands))
    rows.append(dict(seed=seed,mode=mode,large=large,speed=speed,thickness=rw(mesh+14),bank=bankNames[rw(mesh+24)+16*rw(mesh+26)],sourceRect=list(struct.unpack('<4h',u.mem_read(mesh+16,8))),frames=frames))
paletteRows=[];obj=alloc(64)
u.mem_write(obj+0x22,struct.pack('<HH',*ptr(canvas)))
u.mem_write(base(10)+0x6f0,struct.pack('<HH',*ptr(canvas)))
ww(base(10)+0x6a,1);ww(base(10)+0x6e,2)
for phase in range(6):
 for direction in [-1,1]:
  ww(base(10)+0x72,phase);ww(base(10)+0x74,direction);frames=[]
  for clock in [0,50,200,201,400,65535,65536,100000,100200,100400,100600,100800,4294967200]:
   events.clear();call(2,0x1645,[*ptr(obj)])
   frames.append(dict(at=clock,phase=rw(base(10)+0x72),direction=struct.unpack('<h',u.mem_read(base(10)+0x74,2))[0],
                      nextAt=struct.unpack('<I',u.mem_read(obj+0x36,4))[0],events=events[:]))
  paletteRows.append(dict(phase=phase,direction=direction,frames=frames))
options.output.write_text(json.dumps(dict(sourceHashes=hashes,rows=rows,paletteRows=paletteRows,services=sorted(seen_services)),separators=(',',':'))+'\n')
print(len(rows),'mesh profiles,',len(paletteRows),'palette profiles')
