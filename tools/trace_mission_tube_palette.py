#!/usr/bin/env python3
"""Execute original45 palette swaps and AD_MOD23 Copy/Nearest/SetEntry.

Optional Unicorn; hash-pinned original1992 media is read-only. The caller
palette is initialized from the original resource with the black/white omission
shown by AD_MOD23:04a1. Original45:10cc and the actual palette arithmetic/copy
instructions execute in bounded private memory. Get/Set screen-palette contracts
are explicit stubs; this does not qualify Windows palette realization/raster or
wall-clock cadence. Unknown calls and interrupts fail. No audio or pixels emit.
"""
import argparse
import struct
import json
import hashlib
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
options=parser.parse_args()
for name,expected in [('MISSION.AD','12cdbcc9f6142095be64f4859a1c4d6eb969464e4540be49e2609c17b6622e04'),('AD_MOD.DLL','dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306')]:
 if hashlib.sha256((options.source/name).read_bytes()).hexdigest()!=expected:raise ValueError('Unqualified original '+name)
from pathlib import Path
from ne16 import NE
from adextract import extract
from unicorn import *
from unicorn.x86_const import *
root=options.source;m=NE(root/'MISSION.AD');a=NE(root/'AD_MOD.DLL')
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000)
where={('m',45):0x10000,('m',130):0x30000,('a',23):0x40000,('a',1):0x50000,('a',63):0x60000};traps={};ext={};events=[]
ptr=lambda p:(p&15,p>>4);lin=lambda ar,i=0:ar[i]+ar[i+1]*16
word=lambda p,n:u.mem_write(p,struct.pack('<H',n&65535));read=lambda p:struct.unpack('<H',u.mem_read(p,2))[0]
def far(p):o,s=ptr(p);return o+s*65536
def trap(name):
 if name not in ext:ext[name]=0x100+8*len(ext);traps[0xf0000+ext[name]]=name
 return ext[name],0xf000
for (owner,seg),base in where.items():u.mem_write(base,(m if owner=='m' else a).segs[seg-1]['data'])
for (owner,seg),base in where.items():
 ne=m if owner=='m' else a;s=ne.segs[seg-1]
 if not s['flags']&0x100:continue
 at=s['offset']+s['size']
 for j in range(ne.u16(at)):
  width,kind,o,_,_=struct.unpack_from('<BB3H',ne.b,at+2+j*8);t=ne.relocs[seg-1][o]
  if t[0]=='internal':target=(t[2],where[(owner,t[1])]//16)if(owner,t[1])in where else trap(str((owner,*t)))
  elif t[0]=='ordinal':
   name=a.names.get(t[2],str(t)) if owner=='m'and t[1]=='AD_MOD' else str(t)
   if name in ['@XPalette@0GetNearestPaletteIndex$qnx9XRGBColor','@XPalette@0SetPaletteEntry$qsnx9XRGBColor','@XPalette@0Copy$qnx8XPalette','@XPalette@0GetPaletteSize$qv']:
    sg,off=a.entries[t[2]];target=(off,where[('a',sg)]//16)
   else:target=trap(name)
  elif t[0]=='entry':sg,off=ne.entries[t[1]];target=(off,where[(owner,sg)]//16)if(owner,sg)in where else trap(str((owner,*t)))
  elif t[0]=='osfixup':continue
  else:raise RuntimeError(t)
  seen=set()
  while o!=65535:
   if o in seen:raise RuntimeError('cycle')
   seen.add(o)
   if width==2:word(base+o,target[1])
   elif width==3:u.mem_write(base+o,struct.pack('<2H',*target))
   elif width==5:word(base+o,target[0])
   else:raise RuntimeError(width)
   if kind&4:break
   o=struct.unpack_from('<H',s['data'],o)[0]
obj=0x90000;canvas=0x91000;vtable=0x91200;current=0x92000;owned=0x93000
u.mem_write(canvas,struct.pack('<2H',*ptr(vtable)))
for off,name in [(0xa0,'getPalette'),(0x9c,'setPalette')]:u.mem_write(vtable+off,struct.pack('<2H',*trap(name)))
u.mem_write(obj+0x52,struct.pack('<2H',*ptr(canvas)));u.mem_write(obj+0x8e,struct.pack('<2H',*ptr(owned)))
def args():return list(struct.unpack('<16H',u.mem_read(u.reg_read(UC_X86_REG_SS)*16+u.reg_read(UC_X86_REG_SP)+4,32)))
def ret(v=0):
 sp=u.reg_read(UC_X86_REG_SP);off,sg=struct.unpack('<2H',u.mem_read(u.reg_read(UC_X86_REG_SS)*16+sp,4));u.reg_write(UC_X86_REG_SP,sp+4);u.reg_write(UC_X86_REG_AX,v&65535);u.reg_write(UC_X86_REG_DX,v>>16);u.reg_write(UC_X86_REG_CS,sg);u.reg_write(UC_X86_REG_IP,off)
def palette(p):return [list(struct.unpack('<3H',u.mem_read(p+10+6*i,6)))for i in range(read(p+8))]
def hook(_,p,size,__):
 if p==0xf0000:u.emu_stop();return
 name=traps.get(p)
 if name is None:
  if not any(base<=p<base+len((m if owner=='m'else a).segs[seg-1]['data'])for(owner,seg),base in where.items()):raise RuntimeError(('forbidden',hex(p)))
  return
 ar=args()
 if name=='getPalette':events.append('get');ret(far(current))
 elif name=='setPalette':p=lin(ar,2);u.mem_write(current,bytes(u.mem_read(p,10+6*read(p+8))));events.append('set');ret()
 elif 'FARTHROW'in name:raise RuntimeError(('rejected',ar[:2]))
 else:raise RuntimeError((name,ar[:8]))
u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *a: (_ for _ in ()).throw(RuntimeError('interrupt')))
def call():
 u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,*ptr(obj)))
 for r,v in[(UC_X86_REG_SS,0xe000),(UC_X86_REG_SP,0xff00),(UC_X86_REG_BP,0),(UC_X86_REG_CS,0x1000),(UC_X86_REG_IP,0x10cc)]:u.reg_write(r,v)
 u.emu_start(0x110cc,0xfffff,count=1000000,timeout=1000000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('limit')
_,resources=extract(root/'MISSION.AD');result=[]
for rid in [129,132]:
 r=next(r for r in resources if r.id==rid and r.type==32515);count=struct.unpack_from('<H',r.data,2)[0];colors=[list(r.data[4+i*4:8+i*4])for i in range(count)];colors=[c[:3]for c in colors if c not in[[0,0,0,0],[255,255,255,0]]]
 word(current+8,len(colors))
 for i,c in enumerate(colors):u.mem_write(current+10+i*6,struct.pack('<3H',*[v*256 for v in c]))
 before=palette(current);states=[]
 for i in range(8):
  old=palette(current);events=[];call();new=palette(current);states.append(dict(call=i+1,changes=[dict(index=j,before=old[j],after=c)for j,c in enumerate(new)if c!=old[j]],events=events))
 result.append(dict(resource=rid,resourceSha256=hashlib.sha256(r.data).hexdigest(),count=len(colors),initialRGB=colors,states=states))
result=dict(sourceSha256=hashlib.sha256((root/'MISSION.AD').read_bytes()).hexdigest(),palettes=result)
options.output.write_text(json.dumps(result,indent=2)+'\n');print(str(options.output))
