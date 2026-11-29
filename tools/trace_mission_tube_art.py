#!/usr/bin/env python3
"""Execute source46's original electrical geometry and drawing contracts.

Requires optional Unicorn. SHA-pinned original NE code runs in1MiB private
memory. Canvas bounds/depth, sprite registration, shape storage and GDI calls
are declared contracts; unknown calls, interrupts and budget exhaustion fail.
Polygon points remain source center-relative; rectangle events use canvas
coordinates. This qualifies geometry/colors/toggle state, not Windows GDI raster
edges or palette realization. No capture/image/audio is written or played.
"""
import argparse
import json
import struct
import hashlib
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path)
parser.add_argument('--depth',type=int,choices=[1,4,8,32],default=8)
parser.add_argument('--can-change-palette',action='store_true')
parser.add_argument('--width',type=int,default=640)
parser.add_argument('--height',type=int,default=360)
parser.add_argument('--output',type=Path,required=True)
options=parser.parse_args()
if not 160<=options.width<=4096 or not 120<=options.height<=4096:parser.error('Invalid private canvas dimensions')
for name,expected in [('MISSION.AD','12cdbcc9f6142095be64f4859a1c4d6eb969464e4540be49e2609c17b6622e04'),('AD_MOD.DLL','dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306')]:
 if hashlib.sha256((options.source/name).read_bytes()).hexdigest()!=expected:raise ValueError('Unqualified original '+name)
from pathlib import Path
from ne16 import NE
from unicorn import *
from unicorn.x86_const import *
root=options.source;m=NE(root/'MISSION.AD');a=NE(root/'AD_MOD.DLL')
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000);bases=[];p=0x10000
for s in m.segs:bases.append(p);u.mem_write(p,s['data']);p+=(len(s['data'])+31)//16*16
base=lambda s:bases[s-1];sel=lambda s:base(s)//16
ptr=lambda p:(p&15,p>>4)
word=lambda p,n:u.mem_write(p,struct.pack('<H',n&65535));read=lambda p:struct.unpack('<H',u.mem_read(p,2))[0]
traps={};ext={};heap=0x80000;events=[];shapes={};parts=[];depth=options.depth;can_change=options.can_change_palette;bounds=[0,0,options.width,options.height];color=[0,0,0]
def alloc(n=128):
 global heap
 p=heap;heap+=(n+15)//16*16
 if heap>0xd0000:raise RuntimeError('heap')
 return p
def trap(name):
 if name not in ext:ext[name]=0x100+len(ext)*8;traps[0xf0000+ext[name]]=name
 return ext[name],0xf000
for i,s in enumerate(m.segs,1):
 if not s['flags']&0x100:continue
 at=s['offset']+s['size']
 for j in range(m.u16(at)):
  width,kind,o,_,_=struct.unpack_from('<BB3H',m.b,at+2+j*8);t=m.relocs[i-1][o]
  if t[0]=='internal':target=(t[2],sel(t[1]))
  elif t[0]=='ordinal':target=trap(a.names.get(t[2],str(t)) if t[1]=='AD_MOD' else str(t))
  elif t[0]=='entry':sg,of=m.entries[t[1]];target=(of,sel(sg))
  elif t[0]=='osfixup':continue
  else:raise RuntimeError(t)
  seen=set()
  while o!=65535:
   if o in seen:raise RuntimeError('cycle')
   seen.add(o)
   if width==2:word(base(i)+o,target[1])
   elif width==3:u.mem_write(base(i)+o,struct.pack('<2H',*target))
   elif width==5:word(base(i)+o,target[0])
   else:raise RuntimeError(width)
   if kind&4:break
   o=struct.unpack_from('<H',s['data'],o)[0]
for s,o,name in [(55,0,'context'),(55,0x40,'context'),(1,0xcdc,'context'),(51,0,'sprite-ctor'),(51,0x99,'sprite-init'),(51,0x197,'sprite-invalidate'),(29,0x1d1,'background-init'),(34,0x1ee,'shape-ctor'),(34,0x3bb,'shape-load'),(34,0x295,'shape-draw')]:traps[base(s)+o]=name
obj=0x90000;canvas=0x91000;vtable=0x91200
u.mem_write(canvas,struct.pack('<2H',*ptr(vtable)))
for slot in range(0,0x200,4):u.mem_write(vtable+slot,struct.pack('<2H',*trap('canvas-'+hex(slot))))
lin=lambda ar,i=0:ar[i]+ar[i+1]*16
rect=lambda p:list(struct.unpack('<4h',u.mem_read(p,8)))
def args():
 p=u.reg_read(UC_X86_REG_SS)*16+u.reg_read(UC_X86_REG_SP)+4
 return list(struct.unpack('<20H',u.mem_read(p,40)))
def ret(v=0):
 p=u.reg_read(UC_X86_REG_SS)*16+u.reg_read(UC_X86_REG_SP);o,s=struct.unpack('<2H',u.mem_read(p,4))
 u.reg_write(UC_X86_REG_SP,u.reg_read(UC_X86_REG_SP)+4);u.reg_write(UC_X86_REG_AX,v&65535);u.reg_write(UC_X86_REG_DX,v>>16);u.reg_write(UC_X86_REG_CS,s);u.reg_write(UC_X86_REG_IP,o)
def far(p):o,s=ptr(p);return o+s*65536
def rgb(p):return [n>>8 for n in struct.unpack('<3H',u.mem_read(p,6))]
def hook(_,p,size,__):
 global color
 if p==0xf0000:u.emu_stop();return
 name=traps.get(p)
 if name is None:
  if not any(base(s)<=p<base(s)+len(m.segs[s-1]['data']) for s in [1,27,46]):raise RuntimeError(('forbidden',hex(p)))
  return
 ar=args();target=lin(ar)
 if name=='@XObject@0$bnew$qui':ret(far(alloc(ar[0])))
 elif name=='sprite-ctor':ret(far(target or alloc()))
 elif name=='sprite-init':
  r=rect(lin(ar,4));u.mem_write(target+0x62,struct.pack('<4h',*r));parts.append(dict(address=target,rect=r));ret()
 elif name=='background-init':u.mem_write(target+8,struct.pack('<4h',*bounds));ret()
 elif name=='@Background@0GetBounds$qn5XRect':u.mem_write(lin(ar,2),struct.pack('<4h',*bounds));ret()
 elif name=='_OffsetXRect':
  r=rect(target);x,y=(n if n<32768 else n-65536 for n in ar[2:4]);u.mem_write(target,struct.pack('<4h',r[0]+x,r[1]+y,r[2]+x,r[3]+y));ret()
 elif name=='shape-ctor':p=target or alloc();shapes[p]=[];ret(far(p))
 elif name=='shape-load':
  n=ar[2];table=lin(ar,3)
  for i in range(n):
   co,cs,count,po,ps=struct.unpack('<5H',u.mem_read(table+i*10,10));shapes[target].append(dict(rgb=rgb(co+cs*16),points=[list(struct.unpack('<2h',u.mem_read(po+ps*16+4*j,4))) for j in range(count)]))
  ret()
 elif name=='shape-draw':events.extend([dict(kind='polygon',**p) for p in shapes[target]]);ret()
 elif name=='@XRegion@0$bctr$qv':ret(far(target or alloc()))
 elif name=='@XRegion@0RectRegion$qnx5XRect':ret()
 elif name=='@XCanvas@0GetDepth$qv':ret(depth)
 elif name=='canvas-0x4c':u.mem_write(lin(ar,2),struct.pack('<4h',*bounds));ret()
 elif name=='canvas-0x98':ret(can_change)
 elif name=='canvas-0x18':color=rgb(lin(ar,2));ret()
 elif name in ['canvas-0x60','canvas-0x68']:events.append(dict(kind='rect' if name.endswith('60') else 'ellipse',rect=rect(lin(ar,2)),rgb=color));ret()
 elif name in ['canvas-0x44','canvas-0x48','canvas-0xc','canvas-0x50']:ret()
 elif name in ['context','sprite-invalidate'] or 'FARCATCH'in name or 'Invalidate'in name:ret()
 elif 'FARTHROW'in name:raise RuntimeError(('rejected',ar[:2]))
 else:raise RuntimeError((name,ar[:10],hex(p)))
u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError('interrupt')))
def call(s,o,ar):
 u.mem_write(0xeff00,struct.pack('<'+'H'*(len(ar)+2),0,0xf000,*ar))
 for r,v in [(UC_X86_REG_SS,0xe000),(UC_X86_REG_SP,0xff00),(UC_X86_REG_BP,0),(UC_X86_REG_CS,sel(s)),(UC_X86_REG_IP,o)]:u.reg_write(r,v)
 u.emu_start(base(s)+o,0xfffff,count=1000000,timeout=1000000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('limit')
call(46,0x211,[])
call(46,0x172a,[*ptr(obj),*ptr(canvas),0])

lamps=[];surfaces=[]
for offset in [0x60,0x64]:
 p=read(obj+offset)+16*read(obj+offset+2)
 lamps.append(dict(rect=rect(p+0x62),onRGB=rgb(p+0x6a),offRGB=rgb(p+0x70),initialOn=read(p+0x76)))
for offset in [0x68,0x6c]:
 p=read(obj+offset)+16*read(obj+offset+2);on=read(p+0x6a)+16*read(p+0x6c);off=read(p+0x6e)+16*read(p+0x70)
 surfaces.append(dict(rect=rect(p+0x62),onPolygons=shapes[on],offPolygons=shapes[off],initialOn=read(p+0x72)))
states=[];lamp_state=surface_state=0
for lamp,surface in [(0,0),(1,0),(1,1),(0,1)]:
 if lamp!=lamp_state:call(46,0x1de1,list(ptr(obj)));lamp_state=lamp
 if surface!=surface_state:call(46,0x22b9,list(ptr(obj)));surface_state=surface
 events=[]
 for i in [0x60,0x64]:
  p=read(obj+i)+16*read(obj+i+2);call(46,0x14b,[*ptr(p),*ptr(canvas)])
 for i in [0x68,0x6c]:
  p=read(obj+i)+16*read(obj+i+2);call(46,0x220c,[*ptr(p),*ptr(canvas)])
 states.append(dict(lamps=lamp,surfaces=surface,events=events))
result=dict(depth=depth,canChangePalette=can_change,viewport=bounds,lamps=lamps,surfaces=surfaces,states=states)
result['sourceSha256']=hashlib.sha256((root/'MISSION.AD').read_bytes()).hexdigest()
options.output.write_text(json.dumps(result,indent=2)+'\n')
print(str(options.output))
