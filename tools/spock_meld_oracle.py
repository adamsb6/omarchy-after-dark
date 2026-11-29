#!/usr/bin/env python3
"""Execute original Spock mind-meld, Horta and nested scan controller graphs.

Only original1/4/7 arithmetic executes in bounded private memory. Post-constructor
objects, constructor-expanded Horta frame bounds, transport and sound duration are declared
contracts. No guest/host APIs execute. This does not qualify native raster timing.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_horta_oracle import SpockHortaOracle,HASHES
from spock_scan_oracle import SpockScanOracle

class SpockMeldOracle(SpockHortaOracle,SpockScanOracle):
    def __init__(self,source):
        SpockHortaOracle.__init__(self,source,(1,4,5,7,13,15));self.execute_segments=[1,4,7];self.traps[self.bases[4]]='internal:4:0000'
        for offset,name in [(0x24a4,'pose-table'),(0x1d79,'transport-out')]:self.traps[self.bases[5]+offset]=name

    def hook(self,u,address,size,extra):
        if address==self.bases[4]+0xc7d:self.events.append(['horta-mode',self.args(3)[2]])
        super().hook(u,address,size,extra)

    table_sequences=[(0xa0008,0xa004e,'mind-meld'),(0xc0006,0xc0068,'scan')]
    def run(self,state):
        self.input=state;self.events=[]
        for segment,contents in self.initial.items():self.u.mem_write(self.bases[segment],contents)
        self.u.mem_write(0xe0000,bytes(65536))
        for obj in [0xa0000,0xb0000,0xc0000]:self.u.mem_write(obj,bytes(2048))
        p=self.bases[13];ds=self.bases[15];main=0xa0000;horta=0xb0000;scan=0xc0000
        for offset,value in {0x7a:state['current'],0x80:state['x'],0x84:state['present'],0x88:state['asyncCapable'],0x8c:int(state['blocked']),0x8e:int(state['drawingBlocked']),0x28:state['scanSound'],0x2c:state['quoteSound'],0x34:state['meldSound'],0x58:0,0x5a:0x9000}.items():self.word(p+offset,value)
        self.u.mem_write(p+0x7c,struct.pack('<I',state['deadline']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']));self.u.mem_write(ds+0x16fa,struct.pack('<4h',0,0,640,480))
        for destination,source,n in [(8,0x578,70),(0x4e,0x5be,70),(0x94,0x604,140)]:self.u.mem_write(main+destination,self.ne.segs[14]['data'][source:source+n])
        self.u.mem_write(main+0x120,struct.pack('<HH',0,0xb000));self.u.mem_write(main+0x126,struct.pack('<HH',0,0xc000));self.u.mem_write(main+0x12c,struct.pack('<I',state['scanDeadline']))
        for offset,key in [(4,'frame'),(6,'phase'),(0x124,'departing'),(0x12a,'remaining'),(0x130,'scanActive')]:self.word(main+offset,state[key])
        h=state['horta'];self.u.mem_write(horta,struct.pack('<HH',0,0x9300));self.set_rectangle(horta+0x28,h['rect'])
        for offset,key in [(0x62,'x'),(0x64,'y'),(0x66,'direction'),(0x68,'mode'),(0x6a,'frame'),(0x7a,'moving')]:self.word(horta+offset,h[key])
        for offset,key in [(0x6e,'deadline'),(0x76,'motionDeadline')]:self.u.mem_write(horta+offset,struct.pack('<I',h[key]))
        q=state['scan']
        for destination,source,n in [(6,0x2d8,98),(0x68,0x33a,98),(0xca,0x39c,196)]:self.u.mem_write(scan+destination,self.ne.segs[14]['data'][source:source+n])
        for offset,key in [(4,'pose'),(0x18e,'phase'),(0x190,'frame'),(0x192,'pulse'),(0x194,'remaining'),(0x19e,'quote'),(0x1a8,'propReturning'),(0x1aa,'propActive')]:self.word(scan+offset,q[key])
        for offset,key in [(0x196,'scanDeadline'),(0x1a4,'propDeadline')]:self.u.mem_write(scan+offset,struct.pack('<I',q[key]))
        for register,value in [(self.reg.UC_X86_REG_DS,ds//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[7]//16),(self.reg.UC_X86_REG_IP,0x1336)]:self.u.reg_write(register,value)
        self.u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,0,0xa000));self.u.emu_start(self.bases[7]+0x1336,0xfffff,count=500000,timeout=1000000)
        if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original mind-meld execution/ABI limit')
        signed=lambda address:struct.unpack('<h',self.u.mem_read(address,2))[0]
        dword=lambda address:struct.unpack('<I',self.u.mem_read(address,4))[0]
        output=dict(result=self.u.reg_read(self.reg.UC_X86_REG_AX),phase=signed(main+6),frame=signed(main+4),departing=signed(main+0x124),remaining=signed(main+0x12a),scanActive=signed(main+0x130),scanDeadline=dword(main+0x12c),current=self.read(p+0x7a),present=self.read(p+0x84),deadline=dword(p+0x7c),seed=dword(ds+0x14f2),events=self.events)
        if not state['scanActive'] and state['current']==3 and state['now']<state['deadline']:
            output['result']=None # Source returns an uninitialized stack word on this path.
        output['horta']={key:signed(horta+offset)for offset,key in [(0x62,'x'),(0x68,'mode'),(0x6a,'frame'),(0x7a,'moving')]};output['horta'].update(deadline=dword(horta+0x6e),motionDeadline=dword(horta+0x76),rect=self.rectangle(horta+0x28))
        output['scan']={key:signed(scan+offset)for offset,key in [(4,'pose'),(0x18e,'phase'),(0x190,'frame'),(0x192,'pulse'),(0x194,'remaining'),(0x19e,'quote'),(0x1a8,'propReturning'),(0x1aa,'propActive')]};output['scan'].update(scanDeadline=dword(scan+0x196),propDeadline=dword(scan+0x1a4))
        return output


def fixture(source):
    oracle=SpockMeldOracle(source);rows=[]
    base=dict(seed=1992,now=10000,deadline=0,blocked=False,drawingBlocked=False,current=3,present=1,asyncCapable=1,scanSound=1000,quoteSound=2000,meldSound=3000,soundLength=1500,propDone=True,x=320,phase=0,frame=0,departing=0,remaining=2,scanActive=0,scanDeadline=0,
        horta=dict(x=320,y=140,direction=1,mode=1,frame=0,moving=1,deadline=0,motionDeadline=0,rect=[270,140,370,188]),scan=dict(pose=0,phase=0,frame=0,pulse=0,remaining=2,scanDeadline=0,quote=0,propReturning=0,propActive=0,propDeadline=0))
    import copy
    for seed in [0,1,42,1992,65535]:
        for phase,frames in [(0,[0]),(1,range(5)),(2,[0,4,5]),(3,range(4)),(4,range(6))]:
            for frame in frames:
                for remaining in [-1,0,2]:
                    state=copy.deepcopy(base)|dict(seed=seed,phase=phase,frame=frame,remaining=remaining);rows.append(dict(input=state,output=oracle.run(state)))
    for phase in range(5):
        for current in [2,3,13]:
            for now in [9999,10000,10001,0xffffffff]:
                for blocked,drawingBlocked in [(False,False),(True,False),(False,True)]:
                    state=copy.deepcopy(base)|dict(phase=phase,current=current,now=now,deadline=10000,blocked=blocked,drawingBlocked=drawingBlocked);rows.append(dict(input=state,output=oracle.run(state)))
    for phase in [0,4]:
        for hortaX in [-100,120,270,315,320,325,370,520,710]:
            for direction in [-1,1]:
                state=copy.deepcopy(base)|dict(phase=phase,scanActive=1,current=2 if phase==0 else 3);state['horta'].update(x=hortaX,direction=direction,rect=[hortaX-50,140,hortaX+50,188]);rows.append(dict(input=state,output=oracle.run(state)))
    trajectories=[]
    for direction in [-1,1]:
        state=copy.deepcopy(base)|dict(current=2,scanActive=1);state['horta'].update(x=-100 if direction==1 else 740,direction=direction,mode=0);trajectory=[]
        for callback in range(3000):
            output=oracle.run(state);trajectory.append(dict(input=copy.deepcopy(state),output=output))
            if output['current']==13:break
            state=state|{key:value for key,value in output.items()if key not in ['result','events','horta','scan']}
            state['horta'].update(output['horta']);state['scan'].update(output['scan']);state['now']+=50
        else:raise RuntimeError('Mind-meld did not finish within the declared callback budget')
        trajectories.append(trajectory)
    return dict(sourceHashes=HASHES,routine='SPOCK7:1336 with original4:0a8b and nested7:0454; declared post-constructor state',rows=rows,trajectories=trajectories)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.write_text(json.dumps(fixture(args.source),separators=(',',':'))+'\n')
