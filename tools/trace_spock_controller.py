#!/usr/bin/env python3
"""Trace one original Spock lyre controller in bounded private emulated memory.

This is a phase probe, not a Windows loader or complete screensaver emulator.
The input object is reconstructed from the original constructor's literal table
copies. Prop flight, canvas calls and audio are trapped; no original Windows API
or host API bridge is available. Only original arithmetic/controller segments1/7
may execute. Unknown calls, interrupts and instruction/time exhaustion fail.
Requires the optional Unicorn Python package; originals remain read-only.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from adstartrek_actors import SOURCE_HASHES

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path)
parser.add_argument('--seed',type=int,default=1992)
parser.add_argument('--phrase-row',type=int,choices=range(5),default=0)
parser.add_argument('--output',type=Path,required=True)
options=parser.parse_args();ROOT=options.source
for name,expected in [('SPOCK.AD',SOURCE_HASHES['SPOCK.AD']),('AD_MOD.DLL','dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306')]:
    if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=expected:
        raise ValueError('Controller offsets are qualified only for supplied1992 '+name)

class NE:
 def u16(self,p):return struct.unpack_from('<H',self.b,p)[0]
 def __init__(self,p):
  self.path=p;self.b=p.read_bytes();n=struct.unpack_from('<I',self.b,0x3c)[0];self.n=n
  self.names={}
  for p in [n+self.u16(n+0x26),struct.unpack_from('<I',self.b,n+0x2c)[0]]:
   while self.b[p]:
    z=self.b[p];name=self.b[p+1:p+1+z].decode('cp1252');o=self.u16(p+1+z);self.names[o]=name;p+=z+3
  self.entries={};p=n+self.u16(n+4);end=p+self.u16(n+6);o=1
  while p<end:
   count,kind=self.b[p:p+2];p+=2
   if not count:break
   if not kind:o+=count;continue
   for i in range(count):
    if kind==255:flags,_,seg,off=struct.unpack_from('<BH BH'.replace(' ',''),self.b,p);p+=6
    else:flags,off=struct.unpack_from('<BH',self.b,p);seg=kind;p+=3
    self.entries[o]=(seg,off);o+=1
  self.segs=[]
  for i in range(self.u16(n+0x1c)):
   off,size,flags,alloc=struct.unpack_from('<4H',self.b,n+self.u16(n+0x22)+8*i);off<<=self.u16(n+0x32);size=size or 65536
   self.segs.append(dict(offset=off,size=size,flags=flags,data=self.b[off:off+size]))
  it=n+self.u16(n+0x2a);self.imports=[]
  for i in range(self.u16(n+0x1e)):
   p=it+self.u16(n+self.u16(n+0x28)+2*i);self.imports.append(self.b[p+1:p+1+self.b[p]].decode('ascii'))
  self.relocs=[]
  for si,s in enumerate(self.segs,1):
   rs={}
   if s['flags']&0x100:
    p=s['offset']+s['size'];cnt=self.u16(p);p+=2
    for j in range(cnt):
     src,flags,off,a,b=struct.unpack_from('<BB3H',self.b,p+8*j);kind=flags&3
     if kind==0:target=('entry',b) if a&255==255 else ('internal',a&255,b)
     elif kind==1:target=('ordinal',self.imports[a-1],b)
     elif kind==2:
      q=it+b;target=('name',self.imports[a-1],self.b[q+1:q+1+self.b[q]].decode('ascii'))
     else:target=('osfixup',a,b)
     rs[off]=target
     if not flags&4:
      seen={off}
      while off+2<=s['size']:
       off=self.u16(s['offset']+off)
       if off==65535 or off in seen:break
       seen.add(off);rs[off]=target
   self.relocs.append(rs)

from unicorn import *
from unicorn.x86_const import *
m=NE(ROOT/'SPOCK.AD');a=NE(ROOT/'AD_MOD.DLL');u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000)
base=lambda s:0x10000+(s-1)*0x4000
sel=lambda s:base(s)//16
writew=lambda p,n:u.mem_write(p,struct.pack('<H',n&65535))
readw=lambda p:struct.unpack('<H',u.mem_read(p,2))[0]
traps={};ext={};vars={};newptr=0x80000;clock=0;events=[]
def pointer(p):return p&15,p>>4
def alloc(n=1024):
 global newptr
 p=newptr;newptr+=(n+15)//16*16;return pointer(p)
def trap(name):
 if name not in ext:
  off=0x100+len(ext)*8;ext[name]=off;traps[0xf0000+off]=name
 return ext[name],0xf000
for i,s in enumerate(m.segs,1):u.mem_write(base(i),s['data'])
for i,s in enumerate(m.segs,1):
 if not s['flags']&0x100:continue
 p=s['offset']+s['size'];cnt=m.u16(p);p+=2
 for k in range(cnt):
  width,kind,off,x,y=struct.unpack_from('<BB3H',m.b,p+8*k);t=m.relocs[i-1][off]
  if t[0]=='internal':target=(t[2],sel(t[1]))
  elif t[0]=='ordinal':
   name=a.names.get(t[2],str(t)) if t[1]=='AD_MOD' else str(t)
   if name.startswith('@') and any(q in name for q in ['their','theCachedCanvas']):
    if name not in vars:vars[name]=0x60000+len(vars)*32
    target=pointer(vars[name])
   else:target=trap(name)
  elif t[0]=='entry':target=(m.entries[t[1]][1],sel(m.entries[t[1]][0]))
  elif t[0]=='osfixup':continue
  else:raise ValueError(t)
  chain=[];at=off
  while at!=65535:
   chain.append(at)
   if kind&4:break
   at=struct.unpack_from('<H',s['data'],at)[0]
  for at in chain:
   if width==2:u.mem_write(base(i)+at,struct.pack('<H',target[1]))
   elif width==3:u.mem_write(base(i)+at,struct.pack('<HH',*target))
   elif width==5:u.mem_write(base(i)+at,struct.pack('<H',target[0]))
   else:raise ValueError(width)
# only non-drawing original controller; every rendering/prop service is trapped
for s,o,name in [(5,0x24a4,'pose-table'),(5,0x267d,'pose'),(5,0x232b,'part-center'),(5,0x2ba9,'bounds'),(4,0,'clear-parts'),(4,0x11c0,'prop-done'),(4,0x13af,'prop-update'),(4,0x10c2,'prop-start')]:traps[base(s)+o]=name
for off,name in [(0xfa9,'rand'),(0x1e9e,'setjmp')]:traps[base(1)+off]=name
# fake theirSoundDatabase not used in updater; device itself is a non-null object
w13=base(13);writew(w13+0x88,1);writew(w13+0x84,1);writew(w13+0x86,0)
clock=0;stackbase=0xe0000;obj=0x90000;objects={};seed=options.seed
#Original lyre object arrays copied exactly as ctor7:19d4
src=m.segs[14]['data']
for off,source,n in [(8,0x690,24),(0x20,0x6a8,24),(0x38,0x6c0,48),(0x68,0x6f0,28),(0x84,0x70c,14),(0x92,0x71a,80)]:u.mem_write(obj+off,src[source:source+n])
for off,n in [(4,0),(6,1),(0xee,0),(0xf0,3010),(0xf2,1580),(0xf4,940)]:writew(obj+off,n)
#Sound pointers must be distinct and map to recovered source cues
for i,cue in enumerate([1506,1507,1508]):writew(w13+0x28+i*4,cue);writew(w13+0x2a+i*4,0)
writew(obj+0xe2,options.phrase_row)
u.mem_write(base(15)+0x16fa,struct.pack('<4H',0,0,640,480))
writew(w13+0x80,320);writew(w13+0x82,120)
#Sprite global for original direct frame edits; avoid a null dereference
writew(w13+0x58,0);writew(w13+0x5a,0xa000)
def args(n=14):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 return list(struct.unpack('<'+'H'*n,u.mem_read(ss+sp+4,n*2)))
def ret(value=0):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 off,seg=struct.unpack('<HH',u.mem_read(ss+sp,4));u.reg_write(UC_X86_REG_SP,sp+4);u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,value>>16);u.reg_write(UC_X86_REG_CS,seg);u.reg_write(UC_X86_REG_IP,off)
def hook(_u,address,size,_):
 global seed
 if address==0xf0000:u.emu_stop();return
 name=traps.get(address)
 if name is None:
  if address>=0xf0000:raise RuntimeError(('Unresolved external call',hex(address)))
  if not any(base(segment)<=address<base(segment)+len(m.segs[segment-1]['data']) for segment in [1,7]):raise RuntimeError(('Forbidden source segment',hex(address)))
  return
 ar=args()
 if name=='rand':seed=(seed*0x015a4e35+1)&0xffffffff;ret((seed>>16)&32767)
 elif 'GetMilliseconds' in name:ret(clock)
 elif name in ['pose-table','pose','part-center']:
  events.append(dict(time=clock,kind=name,args=ar[:9]));ret()
 elif name=='_MoveData':
  f=ar[0]+ar[1]*16;t=ar[2]+ar[3]*16;n=ar[4]+ar[5]*65536;u.mem_write(t,bytes(u.mem_read(f,n)));ret()
 elif 'Play$' in name:events.append(dict(time=clock,kind='sound',args=ar[:4]));ret()
 elif 'Stop$' in name or 'Validate$' in name or 'OffsetXRect' in name or 'InsetXRect' in name or name in ['clear-parts','bounds','prop-update','prop-start']:ret()
 elif name=='prop-done':ret(1)
 else:raise RuntimeError((name,ar[:9],hex(address)))
u.hook_add(UC_HOOK_CODE,hook)
u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError('Forbidden interrupt')))
for reg,v in [(UC_X86_REG_DS,sel(15)),(UC_X86_REG_SS,0xe000)]:u.reg_write(reg,v)
for clock in range(0,30000,10):
 u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,0,0x9000));u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_CS,sel(7));u.reg_write(UC_X86_REG_IP,0x1f11)
 u.emu_start(base(7)+0x1f11,0xfffff,count=100000,timeout=100000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Controller instruction/time limit exhausted')
 if readw(obj+6)>=4:break
else:raise RuntimeError('Controller did not finish within30seconds')
result=dict(sourceSha256=SOURCE_HASHES['SPOCK.AD'],controller='7:1f11',seed=options.seed,phraseRow=options.phrase_row,clockStepMilliseconds=10,
    qualifications=['Starts at state1 after prop arrival with original constructor table copies.','Rendering and prop services are trapped; only source controller/arithmetic run.','Calls original logic every10ms;175ms timers therefore advance on180ms ticks.','Sound events establish identity/order, not guest audiovisual synchronization.'],durationMilliseconds=clock,events=events)
options.output.parent.mkdir(parents=True,exist_ok=True);options.output.write_text(json.dumps(result,indent=2)+'\n')
print(options.output)
