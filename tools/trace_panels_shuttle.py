#!/usr/bin/env python3
"""Execute the original Shuttle scan controller for regression fixtures.

Optional research dependency: Unicorn. Original files are hash-pinned and read
only. Only the PANELS11:1381 tick and Borland RNG/multiplication helpers execute.
Graphics and sound devices are declared in-memory services: raster work is
omitted, sound lengths come from original PCM samples, no host API or Windows
API is exposed. Unknown services and all interrupts abort. Native frames
independently qualify the separate scan-line raster.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path)
parser.add_argument('--output',type=Path,required=True)
options=parser.parse_args()
SOURCE_HASHES={
 'PANELS.AD':'570d7284142c5d147223e5f3934955af11d061c2259e6d74686620c9df7261b5',
 'AD_MOD.DLL':'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306',
 'ST_SND.DLL':'127044f4e7c86ed7b6a024061f80bbd7b153235ded34465ba6b46b095908cd17'}
for name,expected in SOURCE_HASHES.items():
 if hashlib.sha256((options.source/name).read_bytes()).hexdigest()!=expected:
  raise ValueError('Unqualified original module: '+name)
from ne16 import NE

from unicorn import *
from unicorn.x86_const import *
m=NE(options.source/'PANELS.AD');a=NE(options.source/'AD_MOD.DLL')
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000)
base=lambda s:0x10000+(s-1)*0x4000
sel=lambda s:base(s)//16
ptr=lambda p:(p&15,p>>4)
lin=lambda ar,i=0:ar[i]+16*ar[i+1]
traps={};ext={};vars={}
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
from admission import sound_lengths
lengths=sound_lengths(options.source/'ST_SND.DLL')['milliseconds']
obj=0x80000;screen=0x81000;image=0x81100;mask=0x81200;vtable=0x82000
origin=0x83000;background=0x84000;sound=0x85000;sprite=0x86000
sprite_vtable=0x87000;pixels=0x88000;pixels_vtable=0x89000;ds=base(17)
for p in [screen,image,mask]:u.mem_write(p,struct.pack('<HH',*ptr(vtable)))
for offset in range(0,192,4):u.mem_write(vtable+offset,struct.pack('<HH',*trap('canvas-'+str(offset))))
u.mem_write(sprite,struct.pack('<HH',*ptr(sprite_vtable)))
u.mem_write(sprite_vtable+4,struct.pack('<HH',*trap('move-sprite')))
u.mem_write(pixels,struct.pack('<HH',*ptr(pixels_vtable)))
u.mem_write(pixels_vtable+92,struct.pack('<HH',*trap('get-dc')))
now=0;events=[];loaded_cue=1104

def args():
 p=u.reg_read(UC_X86_REG_SS)*16+u.reg_read(UC_X86_REG_SP)+4
 return list(struct.unpack('<16H',u.mem_read(p,32)))

def ret(value=0,cleanup=0):
 sp=u.reg_read(UC_X86_REG_SP);p=u.reg_read(UC_X86_REG_SS)*16+sp
 off,seg=struct.unpack('<HH',u.mem_read(p,4));u.reg_write(UC_X86_REG_SP,sp+4+cleanup)
 u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,(value>>16)&65535)
 u.reg_write(UC_X86_REG_CS,seg);u.reg_write(UC_X86_REG_IP,off)

def farvalue(p):return (p&15)|((p>>4)<<16)

def hook(_u,address,size,_):
 global loaded_cue
 if address==0xf0000:u.emu_stop();return
 name=traps.get(address)
 if name is None:
  if not any(base(s)<=address<base(s)+len(m.segs[s-1]['data']) for s in [1,11]):
   raise RuntimeError(('Forbidden code',hex(address)))
  return
 ar=args()
 if 'GetMilliseconds' in name:ret(now)
 elif name=='_SetXPoint':u.mem_write(lin(ar),struct.pack('<2H',*ar[2:4]));ret()
 elif name=='canvas-64':ret(farvalue(origin))
 elif name=='canvas-76':u.mem_write(lin(ar,2),struct.pack('<4h',0,0,105,200));ret()
 elif name=='@XCanvas@0GetPixels$qv':ret(farvalue(pixels))
 elif name=='get-dc':ret(1)
 elif name in ['canvas-20','canvas-24','canvas-36','canvas-68','canvas-72','canvas-88','canvas-96','move-sprite']:ret()
 elif name=="('ordinal', 'GDI', 34)":ret(1,cleanup=20)
 elif '@Sprite@0GetSpriteRect' in name:u.mem_write(lin(ar,2),struct.pack('<4h',95,50,200,250));ret()
 elif '@Background@0Validate' in name:ret()
 elif '@XSound@0LoadSound' in name:loaded_cue=ar[2]+ar[3];ret(1)
 elif '@XSound@0GetSoundLength' in name:ret(lengths[str(loaded_cue)])
 elif '@XSoundDevice@0Play' in name:events.append(loaded_cue);ret(1)
 else:raise RuntimeError(('Unqualified service',name,ar[:8]))

u.hook_add(UC_HOOK_CODE,hook)
u.hook_add(UC_HOOK_INTR,lambda *args:(_ for _ in ()).throw(RuntimeError('Forbidden interrupt')))
u.reg_write(UC_X86_REG_DS,sel(17));u.reg_write(UC_X86_REG_SS,0xe000)

def run(state,clock):
 global now,events
 now=clock;events=[]
 u.mem_write(obj,b'\0'*512)
 for offset,p in [(4,screen),(0x8e,sound),(0xa2,image),(0xa6,mask),(0xaa,background),(0xae,sprite)]:
  u.mem_write(obj+offset,struct.pack('<HH',*ptr(p)))
 for offset,key in [(0x1c,'next'),(0x92,'soundNext')]:u.mem_write(obj+offset,struct.pack('<I',state[key]))
 u.mem_write(obj+0xb2,struct.pack('<Bb',state['position'],state['velocity']))
 u.mem_write(ds+0x624,struct.pack('<I',state['seed']))
 u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,*ptr(obj)))
 u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0)
 u.reg_write(UC_X86_REG_CS,sel(11));u.reg_write(UC_X86_REG_IP,0x1381)
 u.emu_start(base(11)+0x1381,0xfffff,count=200000,timeout=200000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Instruction/time budget exhausted')
 result=dict(position=u.mem_read(obj+0xb2,1)[0],velocity=struct.unpack('<b',u.mem_read(obj+0xb3,1))[0],
  next=struct.unpack('<I',u.mem_read(obj+0x1c,4))[0],soundNext=struct.unpack('<I',u.mem_read(obj+0x92,4))[0],
  seed=struct.unpack('<I',u.mem_read(ds+0x624,4))[0])
 return result,events[:]

cases=[]
for seed in range(1,513):
 for velocity in [-10,-2,2,10]:
  state=dict(position=[2,40,82][seed%3],velocity=velocity,next=999+seed%3,soundNext=999+(seed//3)%3,seed=seed)
  expected,cues=run(state,1000);cases.append(dict(state=state,now=1000,expected=expected,cues=cues))
for seed in [1,42,1992,4294967295]:
 state=dict(position=10,velocity=10,next=0,soundNext=0,seed=seed);clock=0
 for index in range(500):
  clock+=[0,10,9,11,16,25,6,33][index%8]
  expected,cues=run(state,clock);cases.append(dict(state=state,now=clock,expected=expected,cues=cues));state=expected
options.output.write_text(json.dumps(dict(sourceHashes=SOURCE_HASHES,scope='Original tick/RNG; declared graphics services omit raster work',cases=cases),separators=(',',':'))+'\n')
print(f'{len(cases)} original Shuttle tick cases')
