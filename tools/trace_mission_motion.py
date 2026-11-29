#!/usr/bin/env python3
"""Bounded source-only probe of Mission6's random/smoothed motion helper.

Only hash-pinned Mission1/6/27/130 execute in private1MiB. The sole imported
service returns a supplied clock; no Windows/raster/audio functions execute.
Unknown calls, interrupts and per-call instruction/time exhaustion fail.
"""
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=__import__('pathlib').Path)
parser.add_argument('--input',type=__import__('pathlib').Path,required=True)
parser.add_argument('--output',type=__import__('pathlib').Path,required=True)
options=parser.parse_args()
from pathlib import Path
import hashlib,struct,sys,json
from ne16 import NE
from unicorn import Uc,UC_ARCH_X86,UC_MODE_16,UC_HOOK_CODE,UC_HOOK_INTR
from unicorn.x86_const import *
p=options.source/'MISSION.AD'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='12cdbcc9f6142095be64f4859a1c4d6eb969464e4540be49e2609c17b6622e04'
m=NE(p);bases={6:0x10000,1:0x20000,27:0x30000,130:0x40000};u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000)
traps={};external={};clock=0
ad_path=options.source/'AD_MOD.DLL'
assert hashlib.sha256(ad_path.read_bytes()).hexdigest()=='dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'
ad=NE(ad_path)
timer_ordinal=next(k for k,n in ad.names.items() if n=='@XTimer@0GetMilliseconds$qv')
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
 if address in traps:
  target=traps[address]
  if target!=('ordinal','AD_MOD',timer_ordinal):raise RuntimeError(('unhandled',target))
  sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
  ip,cs=struct.unpack('<HH',bytes(u.mem_read(ss+sp,4)))
  u.reg_write(UC_X86_REG_AX,clock&65535);u.reg_write(UC_X86_REG_DX,clock>>16)
  u.reg_write(UC_X86_REG_SP,sp+4);u.reg_write(UC_X86_REG_CS,cs);u.reg_write(UC_X86_REG_IP,ip);return
 if not any(b<=address<b+len(m.segs[i-1]['data']) for i,b in bases.items()):raise RuntimeError(('forbidden',hex(address)))
u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError('interrupt')))
u.reg_write(UC_X86_REG_FPCW,0x037f)
def call(segment,offset,args):
 u.mem_write(0xeff00,struct.pack('<'+'H'*(len(args)+2),0,0xf000,*args))
 u.reg_write(UC_X86_REG_SS,0xe000);u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_CS,bases[segment]//16);u.reg_write(UC_X86_REG_IP,offset)
 u.emu_start(bases[segment]+offset,0xfffff,count=20000,timeout=20000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('budget')
 return u.reg_read(UC_X86_REG_AX)

def snapshot():
 data=bytes(u.mem_read(0x90000,44));w=lambda at:struct.unpack_from('<H',data,at)[0]
 return dict(start=list(struct.unpack_from('<2h',data,12)),target=list(struct.unpack_from('<2h',data,16)),
  raw=list(struct.unpack_from('<2h',data,20)),filter=list(struct.unpack_from('<2h',data,24)),
  follow=list(struct.unpack_from('<2h',data,28)),duration=struct.unpack_from('<I',data,32)[0],
  startTime=struct.unpack_from('<I',data,36)[0],stopped=bool(w(40)),fast=bool(w(42)))
inputs=json.loads(options.input.read_text())
if not isinstance(inputs,list) or len(inputs)>100:raise ValueError('At most100 profiles')
profiles=[];total=0
for case in inputs:
 clock=0;bounds=case['bounds'];step=case.get('stepMs',20);duration=case.get('durationMs',10000);seed=case['seed']
 if len(bounds)!=4 or not 10<=step<=2000 or not 0<=duration<=120000:raise ValueError('Invalid bounded motion profile')
 from mission_motion import create_motion
 create_motion(bounds,lambda:0)
 total+=duration//step+1
 if total>20000:raise ValueError('At most20000 bounded updates')
 u.mem_write(0x90000,bytes(44));u.mem_write(0x90100,struct.pack('<4h',*bounds));u.mem_write(0x40798,struct.pack('<I',seed&0xffffffff))
 call(6,0x99,[0,0x9000,0x100,0x9000])
 if case.get('fast'):call(6,0x4a2,[0,0x9000])
 initial=snapshot();samples=[]
 for clock in range(0,duration+1,step):
  call(6,0x1b4,[0,0x9000]);at=u.reg_read(UC_X86_REG_AX)+u.reg_read(UC_X86_REG_DX)*16
  samples.append(dict(time=clock,position=list(struct.unpack('<2h',bytes(u.mem_read(at,4)))),state=snapshot(),
    finalRandom=struct.unpack('<I',bytes(u.mem_read(0x40798,4)))[0]))
 profiles.append(dict(input=case,initial=initial,samples=samples))
options.output.write_text(json.dumps(dict(sourceSha256=hashlib.sha256(p.read_bytes()).hexdigest(),
 controller='6:0099/01b4/04a2',cases=profiles),indent=2)+'\n')
print('Probed',sum(len(p['samples']) for p in profiles),'original motion states')
