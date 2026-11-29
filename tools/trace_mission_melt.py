#!/usr/bin/env python3
"""Execute original Melt arithmetic and record abstract mask paint commands.

Only hash-qualified AD_MOD46/1/42/63 run in a private1MiB bounded emulator.
Canvas operations record their arguments; no Windows/GDI or audio calls run.
This proves rectangle/gray/random command generation, NOT actual Windows brush
pixels, complete effect behavior or audiovisual fidelity. Unknown calls,
interrupts, instruction exhaustion and per-call walltime exhaustion fail.
The20,000-instruction cap is independent of the200ms scheduling allowance.
Requires optional Unicorn and the user's original1992 AD_MOD.DLL.
"""
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=__import__('pathlib').Path)
parser.add_argument('--input',type=__import__('pathlib').Path,required=True,
                    help='JSON list: {rect,level,resolution,seed?}')
parser.add_argument('--output',type=__import__('pathlib').Path,required=True)
options=parser.parse_args()
from pathlib import Path
import hashlib,struct,sys,json
from ne16 import NE
from unicorn import Uc,UC_ARCH_X86,UC_MODE_16,UC_HOOK_CODE,UC_HOOK_INTR
from unicorn.x86_const import *
p=options.source/'AD_MOD.DLL'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'
m=NE(p);bases={46:0x10000,1:0x20000,63:0x30000,42:0x40000};u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000)
traps={};external={}
def trap(t):
 if t not in external:external[t]=0xf0100+len(external)*8;traps[external[t]]=t
 a=external[t];return a&15,a>>4
for i,b in bases.items():u.mem_write(b,m.segs[i-1]['data'])
for i,base in bases.items():
 s=m.segs[i-1]
 if not s['flags']&0x100:continue
 q=s['offset']+s['size'];count=m.u16(q);q+=2
 for k in range(count):
  width,flags,off,a,b=struct.unpack_from('<BB3H',m.b,q+8*k);t=m.relocs[i-1][off]
  if t[0]=='osfixup':continue
  if t[0]=='entry':t=('internal',*m.entries[t[1]])
  target=(t[2],bases[t[1]]//16) if t[0]=='internal' and t[1] in bases else trap(t)
  while True:
   if width==2:u.mem_write(base+off,struct.pack('<H',target[1]))
   elif width==3:u.mem_write(base+off,struct.pack('<HH',*target))
   elif width==5:u.mem_write(base+off,struct.pack('<H',target[0]))
   else:raise RuntimeError(width)
   if flags&4:break
   off=struct.unpack_from('<H',s['data'],off)[0]
   if off==65535:break

def hook(_,address,size,__):
 if address==0xf0000:u.emu_stop();return
 if address in traps:raise RuntimeError(('unhandled',traps[address]))
 if not any(b<=address<b+len(m.segs[i-1]['data']) for i,b in bases.items()):raise RuntimeError(('forbidden',hex(address)))
u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError('interrupt')))
u.reg_write(UC_X86_REG_FPCW,0x037f)
u.reg_write(UC_X86_REG_FPTAG,0xffff)
def call(segment,offset,args):
 u.mem_write(0xeff00,struct.pack('<'+'H'*(len(args)+2),0,0xf000,*args))
 u.reg_write(UC_X86_REG_SS,0xe000);u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_CS,bases[segment]//16);u.reg_write(UC_X86_REG_IP,offset)
 u.emu_start(bases[segment]+offset,0xfffff,count=20000,timeout=200000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError(('instruction/time budget',hex(u.reg_read(UC_X86_REG_CS)),hex(u.reg_read(UC_X86_REG_IP))))
 return u.reg_read(UC_X86_REG_AX)

ops=[];color=None;origin=[0,0]
def ptr(off,seg):return off+seg*16
def words(a,n):return struct.unpack('<'+'H'*n,bytes(u.mem_read(a,n*2)))
def far(a):return ptr(*words(a,2))
def ret(ax=0):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16;ip,cs=words(ss+sp,2)
 u.reg_write(UC_X86_REG_AX,ax);u.reg_write(UC_X86_REG_SP,sp+4);u.reg_write(UC_X86_REG_CS,cs);u.reg_write(UC_X86_REG_IP,ip)
def fullhook(_,address,size,__):
 global color,origin
 if address==0xf0000:u.emu_stop();return
 if address in (0xf0200,0xf0208,0xf0210,0xf0218,0xf0220):
  sp=u.reg_read(UC_X86_REG_SP);a=u.reg_read(UC_X86_REG_SS)*16+sp+4
  if address==0xf0200:color=list(words(far(a+4),3))
  elif address==0xf0208:origin=list(words(far(a+4),2))
  elif address==0xf0210:ops.append(dict(rect=list(struct.unpack('<4h',bytes(u.mem_read(far(a+4),8)))),color=color.copy(),origin=origin.copy()))
  ret();return
 hook(_,address,size,__)
u.hook_add(UC_HOOK_CODE,fullhook)
# Fake only abstract Canvas operations; GetGrayRect/GetGrayShade remain source code.
u.mem_write(0x90000,struct.pack('<HH',0,0x7000));u.mem_write(0x90100,struct.pack('<HH',0,0x7100))
u.mem_write(0x70004,struct.pack('<HH',0x1514,0x1000));u.mem_write(0x70008,struct.pack('<HH',0x15e8,0x1000))
for slot,off in [(0x18,0x200),(0x24,0x208),(0x60,0x210),(0x44,0x218),(0x48,0x220)]:u.mem_write(0x71000+slot,struct.pack('<HH',off,0xf000))

profiles=[]
inputs=json.loads(options.input.read_text())
if not isinstance(inputs,list) or len(inputs)>2048:raise ValueError('At most2048 cases')
for case in inputs:
 rect=case['rect'];level=case['level'];res=case['resolution'];seed=case.get('seed',1)
 from mission_melt import gray_rect,gray_shade
 gray_rect(rect,res,0);gray_shade(level,res,0)
 if res>64:raise ValueError('Bounded probe permits at most64 rings')
 ops.clear();color=None;origin=[0,0]
 u.mem_write(0x90004,struct.pack('<2H',level,res))
 u.mem_write(0x90200,struct.pack('<4h',*rect))
 u.mem_write(0x309e8,struct.pack('<I',seed&0xffffffff))
 call(46,0x16c5,[0,0x9000,0x100,0x9000,0x200,0x9000])
 profiles.append(dict(resolution=res,level=level,rect=rect,seed=seed,
                      operations=ops.copy(),finalRandom=struct.unpack('<I',bytes(u.mem_read(0x309e8,4)))[0]))
options.output.write_text(json.dumps(dict(schema=1,source='AD_MOD46:16c5',
 sourceSha256=hashlib.sha256(p.read_bytes()).hexdigest(),
 rasterQualification='Abstract canvas commands only; Windows monochrome brush pixels not qualified',
 cases=profiles),indent=2)+'\n')
print('Recorded',len(profiles),'original mask command sequences')
