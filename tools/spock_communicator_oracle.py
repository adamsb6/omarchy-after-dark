#!/usr/bin/env python3
"""Execute original Spock7:0d3d with declared post-constructor/raster contracts."""
import argparse
import json
from pathlib import Path
import struct
from spock_scan_oracle import SpockScanOracle,HASHES

class SpockCommunicatorOracle(SpockScanOracle):
    table_sequence='communicator'
    def run(self,state):
        self.input=state;self.events=[]
        for segment,contents in self.initial.items():self.u.mem_write(self.bases[segment],contents)
        self.u.mem_write(0xe0000,bytes(65536));self.u.mem_write(0xa0000,bytes(2048))
        p=self.bases[13];ds=self.bases[15];obj=0xa0000
        for offset,value in {0x7a:state['current'],0x84:state['present'],0x88:state['asyncCapable'],0x8c:int(state['blocked']),0x8e:int(state['drawingBlocked']),0x28:state['chirpSound'],0x2c:state['quoteSound'],0x58:0,0x5a:0x9000}.items():self.word(p+offset,value)
        self.u.mem_write(p+0x7c,struct.pack('<I',state['deadline']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
        self.word(obj+4,state['frame']);self.word(obj+6,state['phase'])
        for destination,source,n in [(8,0x460,70),(0x4e,0x4a6,70),(0x94,0x4ec,140)]:self.u.mem_write(obj+destination,self.ne.segs[14]['data'][source:source+n])
        for register,value in [(self.reg.UC_X86_REG_DS,ds//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[7]//16),(self.reg.UC_X86_REG_IP,0xd3d)]:self.u.reg_write(register,value)
        self.u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,0,0xa000));self.u.emu_start(self.bases[7]+0xd3d,0xfffff,count=500000,timeout=1000000)
        if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original communicator execution/ABI limit')
        signed=lambda address:struct.unpack('<h',self.u.mem_read(address,2))[0]
        dword=lambda address:struct.unpack('<I',self.u.mem_read(address,4))[0]
        return dict(result=self.u.reg_read(self.reg.UC_X86_REG_AX),phase=signed(obj+6),frame=signed(obj+4),current=self.read(p+0x7a),present=self.read(p+0x84),deadline=dword(p+0x7c),seed=dword(ds+0x14f2),events=self.events)


def fixture(source):
    oracle=SpockCommunicatorOracle(source);rows=[]
    base=dict(seed=1992,now=10000,deadline=0,blocked=False,drawingBlocked=False,current=5,present=1,asyncCapable=1,chirpSound=1000,quoteSound=2000,phase=0,frame=0)
    for phase in range(3):
        for frame in (range(6)if phase==0 else range(5)if phase==2 else [0]):
            for asyncCapable in [0,1]:
                for present in [0,1]:
                    for chirpSound,quoteSound in [(0,0),(1000,0),(0,2000),(1000,2000)]:
                        state=base|dict(phase=phase,frame=frame,asyncCapable=asyncCapable,present=present,chirpSound=chirpSound,quoteSound=quoteSound);rows.append(dict(input=state,output=oracle.run(state)))
    for phase in range(3):
        for now in [9999,10000,10001,0xffffffff]:
            for blocked,drawingBlocked in [(False,False),(True,False),(False,True)]:
                state=base|dict(phase=phase,now=now,deadline=10000,blocked=blocked,drawingBlocked=drawingBlocked);rows.append(dict(input=state,output=oracle.run(state)))
    trajectories=[]
    for asyncCapable in [0,1]:
        state=base|dict(asyncCapable=asyncCapable,present=0);trajectory=[]
        for callback in range(200):
            output=oracle.run(state);trajectory.append(dict(input=state.copy(),output=output))
            if output['current']==13:break
            state=state|{key:value for key,value in output.items()if key not in ['result','events']}|dict(now=state['now']+50)
        else:raise RuntimeError('Communicator did not finish within the declared callback budget')
        trajectories.append(trajectory)
    return dict(sourceHashes=HASHES,routine='SPOCK7:0d3d communicator; controlled post-constructor state',rows=rows,trajectories=trajectories)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.write_text(json.dumps(fixture(args.source),separators=(',',':'))+'\n')
