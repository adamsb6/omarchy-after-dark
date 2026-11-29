#!/usr/bin/env python3
"""Execute original Ship Panels permutation, full-frame director and placement.

Optional Unicorn dependency. Actual PANELS10 callbacks, original RNG/compiler
arithmetic and AD_MOD42 CenterXRect/OffsetXRect run in bounded private memory.
Instrument constructor/Init/Time are explicit NO-RNG contracts: this isolates
selection, point placement, controls and tick-versus-redraw ordering. Separate
instrument oracles qualify their actual RNG/drawing. Window/heap/graphics state
services are recorded contracts; no Windows or host API is exposed. Unknown
services, code, interrupts and instruction overruns fail. Original files remain
read-only. Seed is the original unsigned16-bit srand input.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from ne16 import NE
from unicorn import Uc,UC_ARCH_X86,UC_MODE_16,UC_HOOK_CODE,UC_HOOK_INTR
from unicorn.x86_const import *

parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path)
parser.add_argument('--output',type=Path,required=True);parser.add_argument('--actions',type=Path)
parser.add_argument('--seed',type=int,default=1992);parser.add_argument('--bounds',type=int,nargs=4,default=[0,0,640,480])
options=parser.parse_args();bounds=options.bounds
if not 0<=options.seed<=65535 or any(not -16000<=v<=16000 for v in bounds)or bounds[2]<=bounds[0]or bounds[3]<=bounds[1]:
    parser.error('Unsigned16-bit seed and bounded nonempty signed viewport required')
hashes={'PANELS.AD':'570d7284142c5d147223e5f3934955af11d061c2259e6d74686620c9df7261b5',
        'AD_MOD.DLL':'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'}
for name,expected in hashes.items():
    if hashlib.sha256((options.source/name).read_bytes()).hexdigest()!=expected:raise ValueError('Unqualified original '+name)
m=NE(options.source/'PANELS.AD');a=NE(options.source/'AD_MOD.DLL')
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000);u.reg_write(UC_X86_REG_FPCW,0x037f);u.reg_write(UC_X86_REG_FPTAG,0xffff)
base=lambda s:0x10000+(s-1)*0x4000
sel=lambda s:base(s)//16
ptr=lambda p:(p&15,p>>4)
linear=lambda args,i=0:args[i]+16*args[i+1]
word=lambda p,v:u.mem_write(p,struct.pack('<H',v&65535))
read=lambda p:struct.unpack('<H',u.mem_read(p,2))[0]
farvalue=lambda p:(p&15)|((p>>4)<<16)
traps={};external={};seen=set();events=[];clock=0;controls=[0,5];caps=False;current=None
def trap(name):
    if name not in external:
        external[name]=0x100+8*len(external);traps[0xf0000+external[name]]=name
    return external[name],0xf000
for segment in range(1,len(m.segs)+1):u.mem_write(base(segment),m.segs[segment-1]['data'])
for segment,data in enumerate(m.segs,1):
    if not data['flags']&0x100:continue
    at=data['offset']+data['size']
    for i in range(m.u16(at)):
        width,kind,offset,_,_=struct.unpack_from('<BB3H',m.b,at+2+i*8);target=m.relocs[segment-1][offset]
        if target[0]=='internal':resolved=(target[2],sel(target[1]))
        elif target[0]=='ordinal':
            name=a.names.get(target[2],str(target))if target[1]=='AD_MOD'else str(target)
            resolved=(286,0x6000)if name=='_CenterXRect'else(102,0x6000)if name=='_OffsetXRect'else trap(name)
        elif target[0]=='entry':sg,off=m.entries[target[1]];resolved=(off,sel(sg))
        elif target[0]=='osfixup':continue
        else:raise ValueError(target)
        chain=set()
        while offset!=65535:
            if offset in chain:raise RuntimeError('Relocation cycle')
            chain.add(offset)
            if width==2:word(base(segment)+offset,resolved[1])
            elif width==3:u.mem_write(base(segment)+offset,struct.pack('<2H',*resolved))
            elif width==5:word(base(segment)+offset,resolved[0])
            else:raise ValueError(width)
            if kind&4:break
            offset=struct.unpack_from('<H',data['data'],offset)[0]
u.mem_write(0x60000,a.segs[41]['data'])
# Both pure rectangle helpers have an unused DS relocation, no data reads.
word(0x60000+287,sel(17));word(0x60000+103,sel(17))
for index,sg in enumerate([2,4,6,7,8,13,11,12]):traps[base(sg)]='construct-'+str(index)
for sg,off,name in[(1,12585,'setjmp'),(15,0,'catchptr'),(15,57,'catchpop')]:traps[base(sg)+off]=name
canvas=0x80000;cv=0x80100;actor=0x80300;av=0x80400;obj=0x80500;mv=0x80600
u.mem_write(canvas,struct.pack('<2H',*ptr(cv)));u.mem_write(actor,struct.pack('<2H',*ptr(av)));u.mem_write(obj,struct.pack('<2H',*ptr(mv)))
for slot in[4,68,72]:u.mem_write(cv+slot,struct.pack('<2H',*trap('canvas-'+str(slot))))
for slot,name in[(0,'destroy'),(4,'tick'),(52,'initialize')]:u.mem_write(av+slot,struct.pack('<2H',*trap(name)))
for slot,offset in[(12,0xb6c),(16,0xf3b),(20,0xf93)]:u.mem_write(mv+slot,struct.pack('<2H',offset,sel(10)))
u.mem_write(obj+10,struct.pack('<2H',*ptr(canvas)));u.mem_write(obj+14,struct.pack('<4h',*bounds))
allowed={'@POPFARCATCH$QV','@PUSHFARCATCH$QNQL$V','@PortableModule@0DoBlankScreen$qv',
 '@PortableModule@0GetCapsLockChange$qv','@PortableModule@0GetControlValue$qs','@XCanvas@0GRestore$qv','@XCanvas@0GSave$qv',
 '@XHeap@0RestoreHeap$qv','@XHeap@0UseHeap$qv','@XTimer@0GetMilliseconds$qv','canvas-4','canvas-68','canvas-72','catchpop','catchptr','setjmp','destroy','tick','initialize'}
allowed|={'construct-'+str(i)for i in range(8)}
window_end=None
def hook(_u,address,size,_):
    global current
    if address==0xf0000 or address==window_end:u.emu_stop();return
    name=traps.get(address)
    if name is None:
        if not(base(1)<=address<base(1)+len(m.segs[0]['data'])or base(10)<=address<base(10)+len(m.segs[9]['data'])or 0x60000<=address<0x601b0):
            raise RuntimeError(('Unqualified code',hex(address)))
        return
    if name not in allowed:raise RuntimeError(('Unqualified service',name))
    seen.add(name);sp=u.reg_read(UC_X86_REG_SP);ss=16*u.reg_read(UC_X86_REG_SS);args=list(struct.unpack('<8H',u.mem_read(ss+sp+4,16)))
    value=0;cleanup=0
    if name.startswith('construct-'):current=int(name.split('-')[1]);events.append(dict(kind='construct',index=current));value=farvalue(actor)
    elif name=='initialize':events.append(dict(kind='initialize',index=current,point=list(struct.unpack('<2h',u.mem_read(linear(args,4),4))),seed=struct.unpack('<I',u.mem_read(base(17)+0x624,4))[0]))
    elif name in['tick','destroy']:events.append(dict(kind=name,index=current))
    elif 'GetControlValue' in name:value=controls[args[0]]
    elif 'GetCapsLockChange' in name:value=int(caps)
    elif 'GetMilliseconds' in name:value=clock
    elif 'DoBlankScreen' in name:events.append(dict(kind='blank'))
    elif name=='setjmp'or'PUSHFARCATCH'in name:cleanup=4
    off,sg=struct.unpack('<2H',u.mem_read(ss+sp,4));u.reg_write(UC_X86_REG_SP,sp+4+cleanup)
    u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,(value>>16)&65535);u.reg_write(UC_X86_REG_CS,sg);u.reg_write(UC_X86_REG_IP,off)
u.hook_add(UC_HOOK_CODE,hook)
u.hook_add(UC_HOOK_INTR,lambda *args:(_ for _ in()).throw(RuntimeError('Forbidden interrupt')))
u.reg_write(UC_X86_REG_DS,sel(17));u.reg_write(UC_X86_REG_SS,0xe000)
def call(sg,offset,args):
    u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(args)),0,0xf000,*args))
    for register,value in[(UC_X86_REG_SP,0xff00),(UC_X86_REG_BP,0),(UC_X86_REG_CS,sel(sg)),(UC_X86_REG_IP,offset)]:u.reg_write(register,value)
    u.emu_start(base(sg)+offset,0xfffff,count=100000,timeout=1000000)
    if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Instruction/time budget exhausted')
call(1,0xed4,[options.seed])
frame=0xef000;u.mem_write(frame-0x100,bytes(0x200));u.mem_write(frame+6,struct.pack('<2H',*ptr(obj)));window_end=base(10)+0x4e1
for register,value in[(UC_X86_REG_SS,0xe000),(UC_X86_REG_SP,0xef00),(UC_X86_REG_BP,0xf000),(UC_X86_REG_DS,sel(17)),(UC_X86_REG_CS,sel(10)),(UC_X86_REG_IP,0x45e)]:u.reg_write(register,value)
u.emu_start(base(10)+0x45e,0xfffff,count=100000,timeout=1000000)
if u.reg_read(UC_X86_REG_IP)!=0x4e1:raise RuntimeError('Permutation window did not complete')
window_end=None
def state():
    return dict(seed=struct.unpack('<I',u.mem_read(base(17)+0x624,4))[0],order=list(u.mem_read(obj+30,8)),cursor=u.mem_read(obj+38,1)[0],
        display=u.mem_read(obj+39,1)[0],redraw=u.mem_read(obj+40,1)[0],deadline=struct.unpack('<I',u.mem_read(obj+26,4))[0],current=current)
initial=state();rows=[]
actions=json.loads(options.actions.read_text())if options.actions else[dict(at=i*15000)for i in range(20)]
if len(actions)>2000:raise ValueError('At most2000 actions per source profile')
for action in actions:
    clock=action['at'];controls=[action.get('choice',controls[0]),action.get('redraw',controls[1])];caps=action.get('caps',False)
    if not isinstance(clock,int)or not 0<=clock<=2000000000 or not 0<=controls[0]<=8 or not 0<=controls[1]<=100:raise ValueError('Invalid bounded clock/control')
    events.clear();call(10,0x959,list(ptr(obj)));rows.append(dict(input=action,state=state(),events=events[:]))
options.output.write_text(json.dumps(dict(sourceHashes=hashes,seed=options.seed,viewport=bounds,initial=initial,rows=rows,services=sorted(seen)),separators=(',',':'))+'\n')
print(len(rows),'original director frames; seed',options.seed,'bounds',bounds)
