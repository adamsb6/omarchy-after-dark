#!/usr/bin/env python3
"""Execute original Tholian star initialization, blinking and cache departure.

Hash-pinned originals run only qualified THOLIAN2 and THOLIAN1 arithmetic in
one bounded MiB. Synthetic in-memory canvas, sprite and static dissolve contracts
record ordered raster requests. No host or Windows API executes. Unknown
services, interrupts and instruction/time/heap exhaustion abort. The static
Dissolve request here is a declared boundary, not a pixel-order/cadence proof.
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
vtable=alloc(192)
for slot in range(0,192,4):u.mem_write(vtable+slot,struct.pack('<HH',*trap('canvas:'+str(slot))))
canvases={};colours={};gstates={};events=[];seen_services=set();clearFirst=True
def canvas(name):
 p=alloc(16);u.mem_write(p,struct.pack('<HH',*ptr(vtable)));canvases[p]=name;colours[p]=[0,0,0];gstates[p]=[];return p
screen=canvas('screen');cacheSmall=canvas('cache-small');cacheLarge=canvas('cache-large');cacheMask=canvas('cache-large-mask');starImage=canvas('star-image');starMask=canvas('star-mask')
obj=alloc(128);enterprise=alloc(122);spriteRect=[200,160,380,242]
for off,value in [(0x6f0,screen),(0x6d0,cacheSmall),(0x6d4,cacheLarge),(0x6d8,cacheMask)]:u.mem_write(base(10)+off,struct.pack('<HH',*ptr(value)))
for off,value in [(0x12,enterprise),(0x42,starImage),(0x46,starMask)]:u.mem_write(obj+off,struct.pack('<HH',*ptr(value)))
read_rect=lambda p:list(struct.unpack('<4h',u.mem_read(p,8)))
def write_rect(p,r):u.mem_write(p,struct.pack('<4H',*(v&65535 for v in r)))
write_rect(obj+0x4a,[0,0,5,5])
def args(n=16):return list(struct.unpack('<'+'H'*n,u.mem_read(u.reg_read(UC_X86_REG_SS)*16+u.reg_read(UC_X86_REG_SP)+4,n*2)))
def ret(value=0,cleanup=0):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16;off,seg=struct.unpack('<HH',u.mem_read(ss+sp,4))
 u.reg_write(UC_X86_REG_SP,sp+4+cleanup);u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,(value>>16)&65535);u.reg_write(UC_X86_REG_CS,seg);u.reg_write(UC_X86_REG_IP,off)
def hook(_u,address,size,_):
 if address==0xf0000:u.emu_stop();return
 name=traps.get(address)
 if name is None:
  if not(base(2)+0x1014<=address<base(2)+0x1645 or base(2)+0x2bb3<=address<base(2)+0x2d89 or base(1)+0xc46<=address<base(1)+0xc62 or base(1)+0xced<=address<base(1)+0xd3d):raise RuntimeError(('Unqualified execution',hex(address)))
  return
 ar=args();seen_services.add(name);target=lin(ar)
 if name=='canvas:68' or name=='canvas:72':ret()
 elif name=='@XCanvas@0GSave$qv':gstates[target].append(colours[target][:]);ret()
 elif name=='@XCanvas@0GRestore$qv':colours[target]=gstates[target].pop();ret()
 elif name=='canvas:24':colours[target]=list(struct.unpack('<3H',u.mem_read(lin(ar,2),6)));ret()
 elif name=='canvas:84':events.append(dict(kind='point',canvas=canvases[target],point=list(struct.unpack('<2h',u.mem_read(lin(ar,2),4))),rgb=colours[target][:]));ret()
 elif name=='canvas:96':events.append(dict(kind='fill',canvas=canvases[target],rect=read_rect(lin(ar,2)),rgb=colours[target][:]));ret()
 elif name=='canvas:92':ret(1)
 elif name=='@PortableModule@0GetControlValue$qs':ret(int(clearFirst))
 elif name=='@XCanvas@0GetPixels$qv':ret(ar[0]|ar[1]<<16)
 elif name=="('ordinal', 'GDI', 34)":
  events.append(dict(kind='raster',canvas='cache-large-mask',rect=[ar[8],ar[7],ar[8]+ar[6],ar[7]+ar[5]],rop=ar[0]|ar[1]<<16));ret(1,20)
 elif name=='_PtInXRect':
  x,y=struct.unpack('<2h',u.mem_read(lin(ar),4));l,t,r,b=read_rect(lin(ar,2));ret(l<=x<r and t<=y<b)
 elif name=='_OffsetXRect':
  r=read_rect(lin(ar));dx,dy=[v if v<32768 else v-65536 for v in ar[2:4]];write_rect(lin(ar),[r[0]+dx,r[1]+dy,r[2]+dx,r[3]+dy]);ret(ar[0]|ar[1]<<16)
 elif name=='_ZeroBaseXRect':r=read_rect(lin(ar));write_rect(lin(ar),[0,0,r[2]-r[0],r[3]-r[1]]);ret(ar[0]|ar[1]<<16)
 elif name=='@XCanvas@0CopyPixelsMask$qn7XCanvast1nx5XRectt3t3':events.append(dict(kind='masked-copy',canvas=canvases[target],sourceCanvas=canvases[lin(ar,2)],maskCanvas=canvases[lin(ar,4)],source=read_rect(lin(ar,6)),mask=read_rect(lin(ar,8)),rect=read_rect(lin(ar,10))));ret()
 elif name=='@XCanvas@0CopyPixels$qn7XCanvasnx5XRectt2':events.append(dict(kind='copy',canvas=canvases[target],sourceCanvas=canvases[lin(ar,2)],source=read_rect(lin(ar,4)),rect=read_rect(lin(ar,6))));ret()
 elif name=='@Sprite@0GetSpriteRect$qn5XRect':write_rect(lin(ar,2),spriteRect);ret()
 elif name=='@XDissolve@0Dissolve$qnx7XCanvast1t1nx5XRectt4t4s':
  events.append(dict(kind='dissolve',canvas=canvases[target],sourceCanvas=canvases[lin(ar,2)],maskCanvas=None if not lin(ar,4) else canvases[lin(ar,4)],rect=read_rect(lin(ar,6)),source=read_rect(lin(ar,8)),mask=read_rect(lin(ar,10)),fill=ar[12]));ret()
 else:raise RuntimeError(('Unqualified service',name,ar))
u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError(('Forbidden interrupt',a[1]))))
u.reg_write(UC_X86_REG_DS,sel(10));u.reg_write(UC_X86_REG_SS,0xe000)
def call(offset):
 u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,*ptr(obj)));u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_CS,sel(2));u.reg_write(UC_X86_REG_IP,offset)
 u.emu_start(base(2)+offset,0xfffff,count=1000000,timeout=1000000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Instruction/time limit')
 return u.reg_read(UC_X86_REG_AX)
def rng():return struct.unpack('<I',u.mem_read(base(10)+0x51e,4))[0]
def points(offset,count):return [list(struct.unpack('<2h',u.mem_read(base(10)+offset+i*4,4))) for i in range(count)]
def flags():return list(struct.unpack('<250H',u.mem_read(base(10)+0xadc,500)))
rows=[]
for viewport in [[0,0,640,480],[10,20,863,380],[0,0,320,240]]:
 for seed in [1,42,1992,12345]:
  cache=[170,130,410,272];protected=[180,140,400,262];write_rect(base(10)+0x6dc,cache);write_rect(base(10)+0x6c6,protected);write_rect(base(10)+0x6e4,[0,0,240,142]);write_rect(base(10)+0x6be,viewport)
  ww(base(10)+0x6ec,viewport[2]-viewport[0]);ww(base(10)+0x6ee,viewport[3]-viewport[1]);u.mem_write(base(10)+0x51e,struct.pack('<I',seed))
  events.clear();call(0x2bb3);initial=dict(seed=rng(),small=points(0x6f4,250),active=flags(),large=points(0xcd0,25),events=events[:]);frames=[]
  for i in range(501):
   before=flags();events.clear();call(0x1014);after=flags()
   frames.append(dict(seed=rng(),changed=[[index,value] for index,value in enumerate(after)if value!=before[index]],events=events[:]))
  events.clear();result=call(0x1277);departure=dict(result=result,events=events[:],seed=rng())
  rows.append(dict(viewport=viewport,seed=seed,cache=cache,protected=protected,spriteRect=spriteRect,initial=initial,frames=frames,departure=departure))
preparations=[]
for clearFirst in [False,True]:
 for captured in [0,1]:
  ww(obj+0x3c,captured);ww(base(10)+0x6e8,240);ww(base(10)+0x6ea,142);events.clear();call(0x1417)
  preparations.append(dict(clear=clearFirst,captured=captured,after=rw(obj+0x3c),events=events[:]))
options.output.write_text(json.dumps(dict(sourceHashes=hashes,rows=rows,preparations=preparations,services=sorted(seen_services)),separators=(',',':'))+'\n');print(len(rows),'background profiles')
