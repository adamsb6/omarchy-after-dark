#!/usr/bin/env python3
"""Qualify original XDissolve Cue/Time pixel ordering in bounded memory.

Original AD_MOD1 integer helpers, AD_MOD32 routines and the AD_MOD17 pen
color reference getter execute. The
originals are read-only and hash-pinned; source data and monitor flags occupy
separate private segments. Synthetic canvases declare pixel getters, color,
mask and GDI raster commands without exposing Windows or host APIs. Unknown
services/interrupts and instruction, callback or heap exhaustion abort.

This qualifies LFSR traversal, masked rejection, strict chunk limits and final
raster calls. Device-color conversion is a declared synthetic24-bit contract. Both source monitor/backend flag branches and static Dissolve execute. Destination origins0,0 and5,7 execute with source/mask origins0,0. Native
GDI realization, nonzero source/mask offsets and CPU cadence remain separate. The installed renderer needs no emulator or originals.
"""
import argparse,struct,json,hashlib
from pathlib import Path
from ne16 import NE
from unicorn import *
from unicorn.x86_const import *
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
options=parser.parse_args();source=options.source/'AD_MOD.DLL'
source_hash='dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'
if hashlib.sha256(source.read_bytes()).hexdigest()!=source_hash:raise ValueError('Unqualified AD_MOD.DLL')
m=NE(source)
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000)
u.reg_write(UC_X86_REG_FPCW,0x037f);u.reg_write(UC_X86_REG_FPTAG,0xffff)
bases={1:0x10000,32:0x20000,63:0x30000,54:0x40000,17:0x50000};sel=lambda s:bases[s]//16
ptr=lambda p:(p&15,p>>4)
ww=lambda p,n:u.mem_write(p,struct.pack('<H',n&65535))
rw=lambda p:struct.unpack('<H',u.mem_read(p,2))[0]
traps={};ext={}
def trap(name):
 if name not in ext:
  o=0x100+len(ext)*8;ext[name]=(o,0xf000);traps[0xf0000+o]=name
 return ext[name]
for i in [1,32,63,54,17]:u.mem_write(bases[i],m.segs[i-1]['data'])
for i in [1,32,63,54,17]:
 s=m.segs[i-1]
 if not s['flags']&0x100:continue
 p=s['offset']+s['size']
 for k in range(m.u16(p)):
  width,kind,off,x,y=struct.unpack_from('<BB3H',m.b,p+2+8*k);t=m.relocs[i-1][off]
  if t[0]=='internal':target=(t[2],sel(t[1])) if t[1] in bases else trap(f'internal:{t[1]}:{t[2]}')
  elif t[0]=='ordinal':target=trap(f'ordinal:{t[1]}:{t[2]}')
  elif t[0]=='entry':
   seg,o=m.entries[t[1]];target=(o,sel(seg)) if seg in bases else trap(m.names.get(t[1],str(t)))
  elif t[0]=='osfixup':continue
  else:raise ValueError(t)
  at=off;seen=set()
  while at!=65535:
   if at in seen:raise RuntimeError('Relocation cycle')
   seen.add(at)
   if width==2:u.mem_write(bases[i]+at,struct.pack('<H',target[1]))
   elif width==3:u.mem_write(bases[i]+at,struct.pack('<HH',*target))
   elif width==5:u.mem_write(bases[i]+at,struct.pack('<H',target[0]))
   else:raise ValueError(width)
   if kind&4:break
   at=struct.unpack_from('<H',s['data'],at)[0]
nextptr=0x70000
live={};events=[];seen_services=set();width=4;height=3

def alloc(n):
 global nextptr
 p=nextptr;nextptr+=(n+15)//16*16
 if nextptr>=0xd0000:raise RuntimeError('Heap budget')
 return p

def ret(value=0,cleanup=0):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 off,seg=struct.unpack('<HH',u.mem_read(ss+sp,4));u.reg_write(UC_X86_REG_SP,sp+4+cleanup);u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,(value>>16)&65535);u.reg_write(UC_X86_REG_CS,seg);u.reg_write(UC_X86_REG_IP,off)
def args(n=18):return list(struct.unpack('<'+'H'*n,u.mem_read(u.reg_read(UC_X86_REG_SS)*16+u.reg_read(UC_X86_REG_SP)+4,n*2)))
lin=lambda ar,i=0:ar[i]+16*ar[i+1]
far=lambda p:(p&15)|((p>>4)<<16)
def signed(v):return v if v<32768 else v-65536

def pixel(hdc,x,y):
 if x<0 or y<0 or x>=width or y>=height:return 0xffffffff
 if hdc==3:return 0xffffff if (x+y)%3==0 else 0
 return (x+1)|((y+2)<<8)|(hdc<<16)

def hook(_u,address,length,_):
 if address==0xf0000:u.emu_stop();return
 name=traps.get(address)
 if not name:
  if not(any(bases[i]<=address<bases[i]+m.segs[i-1]['size'] for i in [1,32]) or bases[17]+0xccc<=address<bases[17]+0xce5):raise RuntimeError(('Unqualified code',hex(address)))
  return
 ar=args();seen_services.add(name)
 if name=='internal:37:123':ret(far(alloc(ar[0])))
 elif name=='internal:37:0':ret(ar[0]|ar[1]<<16)
 elif name=='internal:31:2284':ret(far(live[lin(ar)]['pixels']))
 elif name=='canvas:68' or name=='canvas:72':ret()
 elif name=='canvas:168':
  rgb=struct.unpack('<3H',u.mem_read(lin(ar,2),6));value=(rgb[0]>>8)|((rgb[1]>>8)<<8)|((rgb[2]>>8)<<16)
  u.mem_write(lin(ar,4),struct.pack('<I',value));ret(1)
 elif name=='pixel-dc':ret(live[lin(ar)]['dc'])
 elif name=='ordinal:GDI:83':ret(pixel(ar[2],signed(ar[1]),signed(ar[0])),6)
 elif name=='ordinal:GDI:31':events.append(dict(kind='set',dc=ar[4],x=signed(ar[3]),y=signed(ar[2]),colour=(ar[0]|ar[1]<<16)&0xffffff));ret(ar[0]|ar[1]<<16,10)
 elif name=='ordinal:GDI:34':
  events.append(dict(kind='copy',dc=ar[9],x=signed(ar[8]),y=signed(ar[7]),w=signed(ar[6]),h=signed(ar[5]),fromDc=ar[4],sx=signed(ar[3]),sy=signed(ar[2]),rop=ar[0]|ar[1]<<16));ret(1,20)
 else:raise RuntimeError((name,ar[:12],hex(address)))

u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError(('Forbidden interrupt',a[1]))))
u.reg_write(UC_X86_REG_DS,sel(63));u.reg_write(UC_X86_REG_SS,0xe000)
canvasTable=alloc(192);pixelsTable=alloc(96)
for o in range(0,192,4):u.mem_write(canvasTable+o,struct.pack('<HH',*trap('canvas:'+str(o))))
u.mem_write(pixelsTable+0x5c,struct.pack('<HH',*trap('pixel-dc')))
canvases=[]
for dc in [1,2,3]:
 c=alloc(32);p=alloc(16);u.mem_write(c+0xc,struct.pack('<3H',0x1200,0x3400,0x5600));u.mem_write(c,struct.pack('<HH',*ptr(canvasTable)));u.mem_write(p,struct.pack('<HH',*ptr(pixelsTable)));live[c]={'pixels':p,'dc':dc};live[p]={'dc':dc};canvases.append(c)
colour=alloc(6);u.mem_write(colour,struct.pack('<3H',0x1200,0x3400,0x5600));rectA=alloc(8);rectB=alloc(8);rectC=alloc(8)
def call(s,o,ar):
 u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(ar)),0,0xf000,*ar));u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_CS,sel(s));u.reg_write(UC_X86_REG_IP,o)
 u.emu_start(bases[s]+o,0xfffff,count=1000000,timeout=1000000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Instruction/time limit')
 return u.reg_read(UC_X86_REG_AX)|u.reg_read(UC_X86_REG_DX)<<16
out=[]
for origin in [(0,0),(5,7)]:
 for slow_monitor in [False,True]:
  ww(bases[54]+0x2e,int(slow_monitor))
  for width,height in [(1,1),(4,3),(8,8),(9,7),(17,13)]:
   for mask in [False,True]:
    for fill in [False,True]:
     for chunk in [0,1,7,1000]:
      for p in [rectA,rectB,rectC]:u.mem_write(p,struct.pack('<4h',*(origin if p==rectA else (0,0)),origin[0]+width if p==rectA else width,origin[1]+height if p==rectA else height))
      value=call(32,0,[0,0]);obj=(value&65535)+16*(value>>16);call(32,332,[*ptr(obj),*ptr(canvases[1]),*ptr(canvases[0]),*ptr(canvases[2] if mask else 0),*ptr(rectA),*ptr(rectB),*ptr(rectC),chunk,int(fill)])
      rows=[]
      for n in range(10000):
       events.clear();result=call(32,761,list(ptr(obj)))&65535;rows.append(dict(result=result,state=struct.unpack('<I',u.mem_read(bases[63]+0x131e,4))[0],events=events[:]))
       if result==2:break
      else:raise RuntimeError('Callback limit')
      out.append(dict(size=[width,height],origin=list(origin),slowMonitor=slow_monitor,mask=mask,fill=fill,chunk=chunk,rows=rows))
static_cases=[]
for origin in [(0,0),(5,7)]:
 for slow_monitor in [False,True]:
  ww(bases[54]+0x2e,int(slow_monitor))
  for width,height in [(1,1),(4,3),(8,8),(9,7),(17,13)]:
   for mask in [False,True]:
    for fill in [False,True]:
     for p in [rectA,rectB,rectC]:u.mem_write(p,struct.pack('<4h',*(origin if p==rectA else (0,0)),origin[0]+width if p==rectA else width,origin[1]+height if p==rectA else height))
     events.clear();call(32,2245,[*ptr(canvases[1]),*ptr(canvases[0]),*ptr(canvases[2] if mask else 0),*ptr(rectA),*ptr(rectB),*ptr(rectC),int(fill)])
     static_cases.append(dict(size=[width,height],origin=list(origin),slowMonitor=slow_monitor,mask=mask,fill=fill,events=events[:]))
options.output.write_text(json.dumps(dict(sourceSha256=source_hash,services=sorted(seen_services),cases=out,staticCases=static_cases),separators=(',',':'))+'\n');print(len(out),'Time cases,',len(static_cases),'static cases')
