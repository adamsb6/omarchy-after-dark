#!/usr/bin/env python3
"""Qualify original Spock8:0643 automatic walking with recorded drawing contracts.

Inputs are controlled post-constructor walking states, not an emulated whole
scene. Original1/8 code executes with original constructor tables; composition,
transport and sound duration are declared helper contracts. Read-only originals,
private bounded memory, no Windows API execution or audio playback.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_director_oracle import SpockDirectorOracle,HASHES


class SpockWalkOracle(SpockDirectorOracle):
    def __init__(self,source):
        super().__init__(source,(1,5,8,13,15));self.execute_segments=[1,8]
        for offset,name in [(0x24a4,'pose-table'),(0x1d79,'transport-out')]:self.traps[self.bases[5]+offset]=name
        self.intro=[list(struct.unpack_from('<20h',self.ne.segs[14]['data'],0xdd2+i*40))for i in range(4)]

    def hook(self,_,address,size,__):
        name=self.traps.get(address)
        if name=='pose':self.events.append(['pose',*self.args()[:2]]);self.ret()
        elif name=='pose-table':
            args=self.args(9);self.events.append(['table','walk',*args[6:9]]);self.ret()
        elif name in ['transport','transport-out']:
            self.events.append([name]);self.word(self.bases[13]+0x84,int(name=='transport'));self.ret()
        elif name and 'GetSoundLength' in name:self.ret(self.input['soundLength'])
        elif name and 'Play$' in name:self.events.append(['play']);self.ret()
        else:super().hook(_,address,size,__)

    def run(self,state):
        self.input=state;self.events=[]
        for s,contents in self.initial.items():self.u.mem_write(self.bases[s],contents)
        self.u.mem_write(0xe0000,bytes(65536));self.u.mem_write(0xa0000,bytes(2048));self.u.mem_write(0x90000,bytes(1024))
        p=self.bases[13];ds=self.bases[15];obj=0xa0000
        fields={0x7a:6,0x80:state['x'],0x82:120,0x84:state['present'],0x86:state['direction'],0x88:state['asyncCapable'],0x8c:int(state['blocked']),0x28:1000,0x58:0,0x5a:0x9000}
        for offset,value in fields.items():self.word(p+offset,value)
        self.u.mem_write(p+0x7c,struct.pack('<I',state['deadline']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
        self.u.mem_write(ds+0x16fa,struct.pack('<4h',0,0,state['width'],480))
        for destination,source,n in [(0xc,0xa12,240),(0xfc,0xb02,240),(0x1ec,0xbf2,480),(0x3cc,0xdd2,160)]:self.u.mem_write(obj+destination,self.ne.segs[14]['data'][source:source+n])
        for offset,value in [(8,state['frame']),(10,state['phase']),(0x46c,state['pattern']),(0x470,state['remaining']),(0x478,state['quote']),(0x47a,39)]:self.word(obj+offset,value)
        self.u.mem_write(obj+0x474,struct.pack('<I',state['soundDeadline']))
        for r,v in [(self.reg.UC_X86_REG_DS,ds//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[8]//16),(self.reg.UC_X86_REG_IP,0x643)]:self.u.reg_write(r,v)
        self.u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,0,0xa000))
        self.u.emu_start(self.bases[8]+0x643,0xfffff,count=500000,timeout=1000000)
        if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000:raise RuntimeError('Original walk execution bound')
        if self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original walk ABI')
        signed=lambda address:struct.unpack('<h',self.u.mem_read(address,2))[0]
        dword=lambda address:struct.unpack('<I',self.u.mem_read(address,4))[0]
        return dict(result=self.u.reg_read(self.reg.UC_X86_REG_AX),frame=signed(obj+8),phase=signed(obj+10),remaining=signed(obj+0x470),
            soundDeadline=dword(obj+0x474),x=signed(p+0x80),present=self.read(p+0x84),current=self.read(p+0x7a),deadline=dword(p+0x7c),seed=dword(ds+0x14f2),events=self.events)


def fixture(source):
    oracle=SpockWalkOracle(source);rows=[]
    frames=[[0,1,5,6,12,18],[0,5,6],[0,5,6],list(range(7)),[1]]
    for seed in [0,1,42,1992,65535]:
        for direction in [-1,1]:
            for phase,indices in enumerate(frames):
                for frame in indices:
                    for remaining in [0,1,4]:
                        state=dict(seed=seed,direction=direction,phase=phase,frame=frame,remaining=remaining,pattern=seed%4,
                            x=320,width=640,now=10000,deadline=0,present=1,blocked=False,asyncCapable=0,quote=1,soundDeadline=0,soundLength=1500)
                        rows.append(dict(input=state,output=oracle.run(state)))
    base=rows[0]['input']|dict(phase=2,frame=6,remaining=2)
    for now in [9999,10000,10001,0xffffffff]:
        for blocked in [False,True]:
            for repeat in [0,1]:
                for quote in [0,1]:
                    state=base|dict(now=now,deadline=10000,blocked=blocked,asyncCapable=repeat,quote=quote)
                    rows.append(dict(input=state,output=oracle.run(state)))
    for x in [-100,0,39,40,600,601,640,700]:
        for direction in [-1,1]:
            for present in [0,1]:
                state=base|dict(x=x,direction=direction,present=present)
                rows.append(dict(input=state,output=oracle.run(state)))
    return dict(sourceHashes=HASHES,routine='SPOCK8:0643 automatic action6; controlled post-constructor state',intro=oracle.intro,rows=rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.write_text(json.dumps(fixture(args.source),separators=(',',':'))+'\n')
