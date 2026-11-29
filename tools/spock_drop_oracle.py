#!/usr/bin/env python3
"""Execute original Spock7:2a11 including the nested original scan controller.

Flower/Poof completion and draw requests are explicit contracts. All original
code executes only in bounded private memory; no Windows or host API executes.
"""
import argparse
import copy
import json
from pathlib import Path
import struct
from spock_scan_oracle import SpockScanOracle,HASHES

class SpockDropOracle(SpockScanOracle):
    def __init__(self,source):
        super().__init__(source);self.traps[self.bases[5]+0x232b]='part-center'
        from unicorn import UC_HOOK_MEM_WRITE
        self.recordWrites=False;self.u.hook_add(UC_HOOK_MEM_WRITE,self.write_hook)
    def write_hook(self,u,access,address,size,value,extra):
        if self.recordWrites and size==2 and address in [0x90074,0x900d8]:self.events.append(['image'if address==0x90074 else'bank',9,value if value<32768 else value-65536])
    def hook(self,u,address,size,extra):
        name=self.traps.get(address)
        if name=='internal:4:21a5':self.events.append(['poof-step']);self.ret(int(self.input['poofDone']))
        elif name in ['internal:4:275f','internal:4:281f']:self.events.append(['poof-next-symbols'if name.endswith('275f')else'poof-hide']);self.ret()
        elif name=='part-center':self.events.append(['part-center',*self.args(3)]);self.ret()
        else:super().hook(u,address,size,extra)
    table_sequences=[(0xa0008,0xa00a2,'drop-tricorder'),(0xc0006,0xc0068,'scan')]
    def run(self,state):
        self.input=state;self.events=[]
        for segment,contents in self.initial.items():self.u.mem_write(self.bases[segment],contents)
        self.u.mem_write(0xe0000,bytes(65536))
        for obj in [0x90000,0xa0000,0xc0000]:self.u.mem_write(obj,bytes(2048))
        p=self.bases[13];ds=self.bases[15];obj=0xa0000;scan=0xc0000
        for offset,value in {0x7a:state['current'],0x84:state['present'],0x88:state['asyncCapable'],0x8c:int(state['blocked']),0x8e:int(state['drawingBlocked']),0x28:state['scanSound'],0x2c:state['quoteSound'],0x34:state['dropSound'],0x38:state['replySound'],0x58:0,0x5a:0x9000}.items():self.word(p+offset,value)
        self.u.mem_write(p+0x7c,struct.pack('<I',state['deadline']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
        for destination,source,n in [(8,0x76a,154),(0xa2,0x804,154),(0x13c,0x89e,308),(0x270,0x9d2,48),(0x2a0,0xa02,14)]:self.u.mem_write(obj+destination,self.ne.segs[14]['data'][source:source+n])
        self.u.mem_write(obj+0x2ae,struct.pack('<HH',0,0xc000))
        for offset,key in [(4,'frame'),(6,'phase'),(0x2be,'scanActive')]:self.word(obj+offset,state[key])
        for offset,key in [(0x2ba,'replyDeadline'),(0x2c0,'scanDeadline')]:self.u.mem_write(obj+offset,struct.pack('<I',state[key]))
        q=state['scan']
        for destination,source,n in [(6,0x2d8,98),(0x68,0x33a,98),(0xca,0x39c,196)]:self.u.mem_write(scan+destination,self.ne.segs[14]['data'][source:source+n])
        for offset,key in [(4,'pose'),(0x18e,'phase'),(0x190,'frame'),(0x192,'pulse'),(0x194,'remaining'),(0x19e,'quote'),(0x1a8,'propReturning'),(0x1aa,'propActive')]:self.word(scan+offset,q[key])
        for offset,key in [(0x196,'scanDeadline'),(0x1a4,'propDeadline')]:self.u.mem_write(scan+offset,struct.pack('<I',q[key]))
        for offset,key in [(0xd8,'heldBank'),(0x74,'heldFrame')]:self.word(0x90000+offset,state[key])
        for register,value in [(self.reg.UC_X86_REG_DS,ds//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[7]//16),(self.reg.UC_X86_REG_IP,0x2a11)]:self.u.reg_write(register,value)
        self.u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,0,0xa000));self.recordWrites=True;self.u.emu_start(self.bases[7]+0x2a11,0xfffff,count=500000,timeout=1000000);self.recordWrites=False
        if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original drop execution/ABI limit')
        signed=lambda address:struct.unpack('<h',self.u.mem_read(address,2))[0];dword=lambda address:struct.unpack('<I',self.u.mem_read(address,4))[0]
        output=dict(result=self.u.reg_read(self.reg.UC_X86_REG_AX),current=self.read(p+0x7a),present=self.read(p+0x84),deadline=dword(p+0x7c),seed=dword(ds+0x14f2),events=self.events)
        for offset,key in [(4,'frame'),(6,'phase'),(0x2be,'scanActive')]:output[key]=signed(obj+offset)
        for offset,key in [(0x2ba,'replyDeadline'),(0x2c0,'scanDeadline')]:output[key]=dword(obj+offset)
        for offset,key in [(0xd8,'heldBank'),(0x74,'heldFrame')]:output[key]=signed(0x90000+offset)
        output['scan']={key:signed(scan+offset)for offset,key in [(4,'pose'),(0x18e,'phase'),(0x190,'frame'),(0x192,'pulse'),(0x194,'remaining'),(0x19e,'quote'),(0x1a8,'propReturning'),(0x1aa,'propActive')]};output['scan'].update(scanDeadline=dword(scan+0x196),propDeadline=dword(scan+0x1a4))
        return output


def fixture(source):
    oracle=SpockDropOracle(source);rows=[]
    base=dict(seed=1992,now=10000,deadline=0,blocked=False,drawingBlocked=False,current=8,present=1,asyncCapable=1,scanSound=1000,quoteSound=2000,dropSound=1909,replySound=1510,soundLength=1500,propDone=True,poofDone=True,phase=0,frame=0,scanActive=1,scanDeadline=0,replyDeadline=0,heldBank=-1,heldFrame=0,
        scan=dict(pose=0,phase=0,frame=0,pulse=0,remaining=2,scanDeadline=0,quote=0,propReturning=0,propActive=0,propDeadline=0))
    for seed in [0,1,42,1992,65535]:
        for phase,frames in [(0,[0]),(1,range(6)),(2,[0]),(3,[0,1]),(4,range(24)),(5,range(7)),(6,[0])]:
            for frame in frames:
                state=copy.deepcopy(base)|dict(seed=seed,phase=phase,frame=frame,scanActive=0);rows.append(dict(input=state,output=oracle.run(state)))
    for phase in range(7):
        for now in [9999,10000,10001,0xffffffff]:
            for blocked,drawingBlocked in [(False,False),(True,False),(False,True)]:
                for propDone in [False,True]:
                    state=copy.deepcopy(base)|dict(phase=phase,now=now,deadline=10000,blocked=blocked,drawingBlocked=drawingBlocked,propDone=propDone,poofDone=propDone);rows.append(dict(input=state,output=oracle.run(state)))
    for now in [9999,10000,10001]:
        for frame in range(24):
            state=copy.deepcopy(base)|dict(phase=4,frame=frame,replyDeadline=10000,now=now,scanActive=0);rows.append(dict(input=state,output=oracle.run(state)))
    trajectories=[]
    for seed in [0,1,42,1992,65535]:
        state=copy.deepcopy(base)|dict(seed=seed);trajectory=[]
        for callback in range(1500):
            output=oracle.run(state);trajectory.append(dict(input=copy.deepcopy(state),output=output))
            if output['current']==13:break
            state=state|{key:value for key,value in output.items()if key not in ['result','events','scan']};state['scan'].update(output['scan']);state['now']+=25
        else:raise RuntimeError('Drop did not finish within the declared callback budget')
        trajectories.append(trajectory)
    return dict(sourceHashes=HASHES,routine='SPOCK7:2a11 with original nested7:0454; declared Flower/Poof contracts',rows=rows,trajectories=trajectories)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.write_text(json.dumps(fixture(args.source),separators=(',',':'))+'\n')
