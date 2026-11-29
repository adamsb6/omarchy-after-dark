#!/usr/bin/env python3
"""Execute the original Ion Storm palette and 16-bit HSV routines.

Original binaries are read-only and hash-pinned. The only imported contracts
are palette size, recording a palette entry and writing an RGB word triple.
Arithmetic and PRNG calls execute original code in one bounded MiB; no Windows
or host APIs are exposed. Each call has instruction/time limits and rejects
interrupts and unknown services. This proves color arithmetic, not native GDI
palette realization, point scheduling or audiovisual timing.
"""
import argparse,hashlib,json,struct
from pathlib import Path
from ne16 import NE
from unicorn import *
from unicorn.x86_const import *
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
options=parser.parse_args();source=options.source
hashes={'IONSTORM.AD':'88ec826a8d8026bd055b823accb5e01878af1dfbb439afd88f2f073c444a13e2','AD_MOD.DLL':'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'}
for name,expected in hashes.items():
 if hashlib.sha256((source/name).read_bytes()).hexdigest()!=expected:raise ValueError('Unqualified original '+name)
m=NE(source/'IONSTORM.AD');a=NE(source/'AD_MOD.DLL')
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000)
u.reg_write(UC_X86_REG_FPCW,0x037f);u.reg_write(UC_X86_REG_FPTAG,0xffff)
base=lambda s:0x10000+(s-1)*0x10000
sel=lambda s:base(s)//16
ptr=lambda p:(p&15,p>>4)
ww=lambda p,n:u.mem_write(p,struct.pack('<H',n&65535))
traps={};ext={}
def trap(name):
 if name not in ext:
  o=0x100+len(ext)*8;ext[name]=(o,0xf000);traps[0xf0000+o]=name
 return ext[name]
for i,s in enumerate(m.segs,1):u.mem_write(base(i),s['data'])
for i,s in enumerate(m.segs,1):
 if not s['flags']&0x100:continue
 p=s['offset']+s['size']
 for k in range(m.u16(p)):
  width,kind,off,x,y=struct.unpack_from('<BB3H',m.b,p+2+8*k);t=m.relocs[i-1][off]
  if t[0]=='internal':target=(t[2],sel(t[1]))
  elif t[0]=='ordinal':target=trap(a.names.get(t[2],str(t)) if t[1]=='AD_MOD' else str(t))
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
def ret(value=0):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 off,seg=struct.unpack('<HH',u.mem_read(ss+sp,4));u.reg_write(UC_X86_REG_SP,sp+4);u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,value>>16);u.reg_write(UC_X86_REG_CS,seg);u.reg_write(UC_X86_REG_IP,off)
def args(n=16):return list(struct.unpack('<'+'H'*n,u.mem_read(u.reg_read(UC_X86_REG_SS)*16+u.reg_read(UC_X86_REG_SP)+4,n*2)))
lin=lambda ar,i:ar[i]+16*ar[i+1]
size=234;palette=[];seen=set()
def hook(_u,address,length,_):
 if address==0xf0000:u.emu_stop();return
 name=traps.get(address)
 if not name and not any(base(i)<=address<base(i)+m.segs[i-1]['size'] for i in [1,2,3]):
  raise RuntimeError(('Execution outside qualified module arithmetic',hex(address)))
 if name:
  ar=args();seen.add(name)
  if name=='@XPalette@0GetPaletteSize$qv':ret(size)
  elif name=='@XPalette@0SetPaletteEntry$qsnx9XRGBColor':
   col=list(struct.unpack('<3H',u.mem_read(lin(ar,3),6)));palette[ar[2]]=col;ret()
  elif name=='_SetXRGBColor':u.mem_write(lin(ar,0),struct.pack('<3H',*ar[2:5]));ret()
  else:raise RuntimeError((name,ar))
u.hook_add(UC_HOOK_CODE,hook)
u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError(('Forbidden interrupt',a[1]))))
u.reg_write(UC_X86_REG_DS,sel(6));u.reg_write(UC_X86_REG_SS,0xe000)
def call(s,o,ar):
 u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(ar)),0,0xf000,*ar));u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_CS,sel(s));u.reg_write(UC_X86_REG_IP,o)
 u.emu_start(base(s)+o,0xfffff,count=2000000,timeout=2000000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Instruction/time limit')
 return u.reg_read(UC_X86_REG_AX)+65536*u.reg_read(UC_X86_REG_DX)
obj=0x80000;pal=0x81000
rows=[]
for size in [14,234,235]:
 for style in range(1,7):
  for seed in [1,42,1992,12345,0xdeadbeef]:
   palette=[None]*size;ww(obj+0x92,style);u.mem_write(base(6)+0x4fc,struct.pack('<I',seed));call(3,0x1a86,[*ptr(obj),*ptr(pal)])
   if any(value is None for value in palette):raise RuntimeError('Incomplete original palette')
   rows.append(dict(size=size,style=style,seed=seed,finalSeed=struct.unpack('<I',u.mem_read(base(6)+0x4fc,4))[0],palette=palette))
hsv=[]
hues=sorted(set([0,65535]+[x+delta for x in [0x2aaa,0x5555,0x7fff,0xaaaa,0xd554] for delta in [-1,0,1]]))
for h in hues:
 for s in [0,1,32768,65535]:
  for v in [0,1,32768,65535]:
   u.mem_write(0x82000,struct.pack('<3H',h,s,v));call(2,0x33,[*ptr(0x82000),*ptr(0x82010)])
   hsv.append(dict(hsv=[h,s,v],rgb=list(struct.unpack('<3H',u.mem_read(0x82010,6)))))
options.output.write_text(json.dumps(dict(sourceHashes=hashes,services=sorted(seen),palettes=rows,hsv=hsv),separators=(',',':'))+'\n')
print(len(rows),'original palettes,',len(hsv),'HSV boundary colors')
