#!/usr/bin/env python3
"""Execute original Spock's scanning action with explicit drawing/prop contracts.

The post-constructor states are supplied inputs. Original1/7 code runs only in
bounded private memory; graphics, sound duration and the independent moving prop
return declared values. No Windows/host API or original executable is loaded.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_director_oracle import SpockDirectorOracle,HASHES

class SpockScanOracle(SpockDirectorOracle):
    def __init__(self,source,segments=(1,5,7,13,15)):
        super().__init__(source,segments);self.execute_segments=[1,7]
        for offset,name in [(0x24a4,'pose-table'),(0x1d79,'transport-out')]:self.traps[self.bases[5]+offset]=name

    def hook(self,u,address,size,extra):
        name=self.traps.get(address)
        if name=='pose':self.events.append(['pose',*self.args()[:2]]);self.ret()
        elif name=='pose-table':
            args=self.args(9);tables=getattr(self,'table_sequences',None)
            sequence=next((label for start,end,label in tables if start<=args[0]+16*args[1]<end),None) if tables else getattr(self,'table_sequence','scan')
            if sequence is None:raise RuntimeError('Unqualified original pose table pointer')
            self.events.append(['table',sequence,*args[6:9]]);self.ret()
        elif name in ['transport','transport-out']:
            self.events.append([name]);self.word(self.bases[13]+0x84,int(name=='transport'));self.ret()
        elif name=='internal:4:0000':self.events.append(['clear']);self.ret()
        elif name=='internal:4:1801':self.events.append(['prop-step']);self.ret(int(self.input['propDone']))
        elif name=='internal:4:19fd':self.events.append(['prop-release']);self.ret()
        elif name and 'GetSoundLength' in name:self.ret(self.input['soundLength'])
        elif name and 'Play$' in name:self.events.append(['play',self.args()[2]]);self.ret()
        elif name and 'Stop$qv' in name:self.events.append(['stop']);self.ret()
        else:super().hook(u,address,size,extra)

    def run(self,state):
        self.input=state;self.events=[]
        for segment,contents in self.initial.items():self.u.mem_write(self.bases[segment],contents)
        self.u.mem_write(0xe0000,bytes(65536));self.u.mem_write(0xa0000,bytes(2048))
        p=self.bases[13];ds=self.bases[15];obj=0xa0000
        fields={0x7a:state['current'],0x84:state['present'],0x88:state['asyncCapable'],0x8c:int(state['blocked']),0x8e:int(state['drawingBlocked']),0x28:state['scanSound'],0x2c:state['quoteSound'],0x58:0,0x5a:0x9000}
        for offset,value in fields.items():self.word(p+offset,value)
        self.u.mem_write(p+0x7c,struct.pack('<I',state['deadline']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
        for destination,source,n in [(6,0x2d8,98),(0x68,0x33a,98),(0xca,0x39c,196)]:self.u.mem_write(obj+destination,self.ne.segs[14]['data'][source:source+n])
        for offset,key in [(4,'pose'),(0x18e,'phase'),(0x190,'frame'),(0x192,'pulse'),(0x194,'remaining'),(0x19e,'quote'),(0x1a8,'propReturning'),(0x1aa,'propActive')]:self.word(obj+offset,state[key])
        for offset,key in [(0x196,'scanDeadline'),(0x1a4,'propDeadline')]:self.u.mem_write(obj+offset,struct.pack('<I',state[key]))
        for register,value in [(self.reg.UC_X86_REG_DS,ds//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[7]//16),(self.reg.UC_X86_REG_IP,0x454)]:self.u.reg_write(register,value)
        self.u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,0,0xa000));self.u.emu_start(self.bases[7]+0x454,0xfffff,count=500000,timeout=1000000)
        if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original scan execution/ABI limit')
        signed=lambda address:struct.unpack('<h',self.u.mem_read(address,2))[0]
        dword=lambda address:struct.unpack('<I',self.u.mem_read(address,4))[0]
        return dict(result=self.u.reg_read(self.reg.UC_X86_REG_AX),pose=signed(obj+4),phase=signed(obj+0x18e),frame=signed(obj+0x190),pulse=signed(obj+0x192),remaining=signed(obj+0x194),scanDeadline=dword(obj+0x196),propReturning=signed(obj+0x1a8),propActive=signed(obj+0x1aa),propDeadline=dword(obj+0x1a4),current=self.read(p+0x7a),present=self.read(p+0x84),deadline=dword(p+0x7c),seed=dword(ds+0x14f2),events=self.events)


def fixture(source):
    oracle=SpockScanOracle(source);rows=[]
    base=dict(seed=1992,now=10000,deadline=0,blocked=False,drawingBlocked=False,current=2,present=1,asyncCapable=1,scanSound=1000,quoteSound=2000,soundLength=1500,pose=0,phase=0,frame=0,pulse=0,remaining=2,scanDeadline=0,quote=1,propReturning=0,propActive=0,propDeadline=0,propDone=True)
    for seed in [0,1,42,1992,65535]:
        for phase in range(4):
            for frame in (range(6)if phase==0 else range(5)if phase==2 else [0]):
                for pulse in (range(4)if phase==1 else [0]):
                    for remaining in [-1,0,1,5]:
                        state=base|dict(seed=seed,phase=phase,frame=frame,pulse=pulse,remaining=remaining);rows.append(dict(input=state,output=oracle.run(state)))
    for phase in range(4):
        for now in [9999,10000,10001,0xffffffff]:
            for blocked,drawingBlocked in [(False,False),(True,False),(False,True)]:
                for asyncCapable in [0,1]:
                    state=base|dict(phase=phase,now=now,deadline=10000,scanDeadline=10000,blocked=blocked,drawingBlocked=drawingBlocked,asyncCapable=asyncCapable);rows.append(dict(input=state,output=oracle.run(state)))
    for returning in [0,1]:
        for propDone in [False,True]:
            for now in [9999,10000,10001]:
                for deadline in [0,20000]:
                    state=base|dict(propActive=1,propReturning=returning,propDone=propDone,propDeadline=10000,now=now,deadline=deadline);rows.append(dict(input=state,output=oracle.run(state)))
    for present in [0,1]:
        for quote in [0,1]:
            for scanSound,quoteSound in [(0,0),(1000,0),(0,2000)]:
                state=base|dict(present=present,quote=quote,scanSound=scanSound,quoteSound=quoteSound,phase=2,frame=4);rows.append(dict(input=state,output=oracle.run(state)))
    trajectories=[]
    for seed in [0,1,42,1992,65535]:
        for asyncCapable in [0,1]:
            state=base|dict(seed=seed,asyncCapable=asyncCapable,present=0);trajectory=[]
            for callback in range(1000):
                output=oracle.run(state);trajectory.append(dict(input=state.copy(),output=output))
                if output['current']==13:break
                state=state|{key:value for key,value in output.items()if key not in ['result','events']}|dict(now=state['now']+50)
            else:raise RuntimeError('Scan trajectory did not finish within declared callback budget')
            trajectories.append(trajectory)
    return dict(sourceHashes=HASHES,routine='SPOCK7:0454 automatic scan; controlled post-constructor state',rows=rows,trajectories=trajectories)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.write_text(json.dumps(fixture(args.source),separators=(',',':'))+'\n')
