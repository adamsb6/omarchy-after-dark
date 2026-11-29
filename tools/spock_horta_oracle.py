#!/usr/bin/env python3
"""Execute original Spock4:0a8b Horta arithmetic with declared frame bounds.

The original controller runs in bounded private memory. Sprite rectangles use
explicit constructor-expanded frame dimensions; no Windows API or host API executes.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_director_oracle import SpockDirectorOracle,HASHES

class SpockHortaOracle(SpockDirectorOracle):
    def __init__(self,source,segments=(1,4,5,13,15)):
        SpockDirectorOracle.__init__(self,source,segments);self.execute_segments=[1,4]
        destination=self.trap('set-destination');self.u.mem_write(0x93004,struct.pack('<HH',*destination))

    def point(self,offset,segment):return segment*16+offset
    def rectangle(self,p):return list(struct.unpack('<4h',self.u.mem_read(p,8)))
    def set_rectangle(self,p,values):self.u.mem_write(p,struct.pack('<4h',*values))
    def hook(self,u,address,size,extra):
        name=self.traps.get(address)
        if name=='internal:3:0a96':
            args=self.args(5);frame=args[4];width=[100,96,98][frame]
            self.set_rectangle(self.point(args[2],args[3]),[0,0,width,48]);self.events.append(['frame',frame]);self.ret()
        elif name and ('SetImageRect' in name or 'SetMaskRect' in name):
            args=self.args(4);rect=self.rectangle(self.point(args[2],args[3]));self.events.append(['image' if 'SetImageRect' in name else 'mask',rect]);self.ret()
        elif name=='_ZeroBaseXRect':
            args=self.args(2);p=self.point(*args);l,t,r,b=self.rectangle(p);self.set_rectangle(p,[0,0,r-l,b-t]);self.ret()
        elif name=='_OffsetXRect':
            args=self.args(4);p=self.point(*args[:2]);word=lambda v:(v+32768)%65536-32768;x,y=[word(v)for v in args[2:4]]
            self.set_rectangle(p,[word(v+(x if i%2==0 else y))for i,v in enumerate(self.rectangle(p))]);self.ret()
        elif name=='set-destination':
            args=self.args(4);rect=self.rectangle(self.point(*args[2:4]));self.set_rectangle(self.point(*args[:2])+0x28,rect);self.events.append(['destination',rect]);self.ret()
        else:super().hook(u,address,size,extra)

    def run(self,state):
        self.input=state;self.events=[]
        for segment,contents in self.initial.items():self.u.mem_write(self.bases[segment],contents)
        self.u.mem_write(0xe0000,bytes(65536));self.u.mem_write(0xa0000,bytes(1024));obj=0xa0000;ds=self.bases[15]
        self.u.mem_write(obj,struct.pack('<HH',0,0x9300));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
        for offset,key in [(0x62,'x'),(0x64,'y'),(0x66,'direction'),(0x68,'mode'),(0x6a,'frame'),(0x7a,'moving')]:self.word(obj+offset,state[key])
        for offset,key in [(0x6e,'deadline'),(0x76,'motionDeadline')]:self.u.mem_write(obj+offset,struct.pack('<I',state[key]))
        self.set_rectangle(obj+0x28,state['rect'])
        for register,value in [(self.reg.UC_X86_REG_DS,ds//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[4]//16),(self.reg.UC_X86_REG_IP,0xa8b)]:self.u.reg_write(register,value)
        self.u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,0,0xa000));self.u.emu_start(self.bases[4]+0xa8b,0xfffff,count=500000,timeout=1000000)
        if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original Horta execution/ABI limit')
        signed=lambda address:struct.unpack('<h',self.u.mem_read(address,2))[0]
        dword=lambda address:struct.unpack('<I',self.u.mem_read(address,4))[0]
        return dict(x=signed(obj+0x62),frame=signed(obj+0x6a),moving=signed(obj+0x7a),deadline=dword(obj+0x6e),motionDeadline=dword(obj+0x76),rect=self.rectangle(obj+0x28),seed=dword(ds+0x14f2),events=self.events)


def fixture(source):
    oracle=SpockHortaOracle(source);rows=[]
    base=dict(seed=1992,now=10000,deadline=0,motionDeadline=0,x=320,y=140,direction=1,mode=0,frame=0,moving=1,rect=[270,140,370,188])
    for seed in [0,1,42,1992,65535]:
        for mode in range(5):
            for direction in [-1,1]:
                for frame in range(3):
                    for moving in [0,1]:
                        state=base|dict(seed=seed,mode=mode,direction=direction,frame=frame,moving=moving);rows.append(dict(input=state,output=oracle.run(state)))
    for now in [9999,10000,10001,0xffffffff]:
        for deadline in [0,10000]:
            for mode in range(5):
                for x in [-32768,-50,0,640,32767]:
                    state=base|dict(now=now,deadline=deadline,motionDeadline=10000,mode=mode,x=x);rows.append(dict(input=state,output=oracle.run(state)))
    trajectories=[]
    for mode in [0,1,2,3,4]:
        state=base|dict(mode=mode);trajectory=[]
        for callback in range(401):
            output=oracle.run(state);trajectory.append(dict(input=state.copy(),output=output))
            state=state|{key:value for key,value in output.items()if key!='events'}|dict(now=state['now']+25)
        trajectories.append(trajectory)
    return dict(sourceHashes=HASHES,routine='SPOCK4:0a8b; declared constructor-expanded100/96/98 by48 frame bounds',rows=rows,trajectories=trajectories)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.write_text(json.dumps(fixture(args.source),separators=(',',':'))+'\n')
