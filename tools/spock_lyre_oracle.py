#!/usr/bin/env python3
"""Execute bounded original Spock lyre timing with declared sprite/flight services."""
import argparse
import json
from pathlib import Path
import struct
from spock_scan_oracle import SpockScanOracle,HASHES

class SpockLyreOracle(SpockScanOracle):
    def __init__(self,source):
        super().__init__(source);self.traps[self.bases[5]+0x232b]='part-center'
        from unicorn import UC_HOOK_MEM_WRITE
        self.u.hook_add(UC_HOOK_MEM_WRITE,self.sprite_write)
    def sprite_write(self,u,access,address,size,value,extra):
        writes={0x90066:('image',2),0x90074:('image',9),0x900d8:('bank',9)}
        if address in writes:
            if size!=2:raise RuntimeError('Unexpected original sprite write size')
            self.events.append([*writes[address],(value+32768)%65536-32768])
    def hook(self,u,address,size,extra):
        name=self.traps.get(address);word=lambda v:(v+32768)%65536-32768
        if name=='internal:4:11c0':self.events.append(['prop-step']);self.ret(int(self.input['propDone']))
        elif name=='internal:4:13af':self.events.append(['prop-update']);self.ret()
        elif name=='internal:4:10c2':
            args=self.args(7);points=[list(struct.unpack('<2h',self.u.mem_read(args[i]+16*args[i+1],4)))for i in [2,4]];self.events.append(['prop-start',*points,args[6]]);self.ret()
        elif name=='bounds':
            args=self.args(2);self.events.append(['look',*struct.unpack('<2h',self.u.mem_read(args[0]+16*args[1],4))]);self.ret()
        elif name=='part-center':self.events.append(['part-center',*[word(v)for v in self.args(3)]]);self.ret()
        elif name=='_OffsetXRect':
            args=self.args(4);p=args[0]+16*args[1];x,y=[word(v)for v in args[2:4]];rect=struct.unpack('<4h',self.u.mem_read(p,8));self.u.mem_write(p,struct.pack('<4h',*[word(v+(x if i%2==0 else y))for i,v in enumerate(rect)]));self.events.append(['offset-arm',x,y]);self.ret()
        else:super().hook(u,address,size,extra)
    table_sequence='lyre'
    def run(self,state):
        self.input=state;self.events=[]
        for segment,contents in self.initial.items():self.u.mem_write(self.bases[segment],contents)
        self.u.mem_write(0xe0000,bytes(65536))
        for obj in [0x90000,0xa0000,0xb0000]:self.u.mem_write(obj,bytes(2048))
        p=self.bases[13];ds=self.bases[15];obj=0xa0000
        for offset,value in {0x7a:state['current'],0x80:state['x'],0x82:state['y'],0x84:state['present'],0x86:state['direction'],0x88:1,0x8c:int(state['blocked']),0x8e:int(state['drawingBlocked']),0x28:state['sounds'][0],0x2c:state['sounds'][1],0x30:state['sounds'][2],0x58:0,0x5a:0x9000}.items():self.word(p+offset,value)
        self.u.mem_write(p+0x7c,struct.pack('<I',state['deadline']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']));self.u.mem_write(ds+0x16fa,struct.pack('<4h',0,0,state['width'],480))
        for destination,source,n in [(8,0x690,24),(0x20,0x6a8,24),(0x38,0x6c0,48),(0x68,0x6f0,28),(0x84,0x70c,14),(0x92,0x71a,80)]:self.u.mem_write(obj+destination,self.ne.segs[14]['data'][source:source+n])
        for offset,key in [(4,'frame'),(6,'phase'),(0xe2,'phraseRow'),(0xe4,'phraseIndex'),(0xe6,'armSwung'),(0xe8,'headTurn'),(0xee,'propActive')]:self.word(obj+offset,state[key])
        self.u.mem_write(obj+0xea,struct.pack('<HH',0,0xb000));self.u.mem_write(obj+0xf0,struct.pack('<3h',*state['lengths']));self.u.mem_write(0xb0062,struct.pack('<2h',*state['propPoint']))
        self.u.mem_write(0x90096,struct.pack('<4h',*state['armRect']))
        for offset,key in [(0x66,'headFrame'),(0xd8,'heldBank'),(0x74,'heldFrame')]:self.word(0x90000+offset,state[key])
        for register,value in [(self.reg.UC_X86_REG_DS,ds//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[7]//16),(self.reg.UC_X86_REG_IP,0x1f11)]:self.u.reg_write(register,value)
        self.u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,0,0xa000));self.u.emu_start(self.bases[7]+0x1f11,0xfffff,count=500000,timeout=1000000)
        if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original lyre execution/ABI limit')
        signed=lambda address:struct.unpack('<h',self.u.mem_read(address,2))[0];dword=lambda address:struct.unpack('<I',self.u.mem_read(address,4))[0]
        output=dict(result=self.u.reg_read(self.reg.UC_X86_REG_AX),current=self.read(p+0x7a),present=self.read(p+0x84),deadline=dword(p+0x7c),seed=dword(ds+0x14f2),events=self.events,armRect=list(struct.unpack('<4h',self.u.mem_read(0x90096,8))))
        for offset,key in [(4,'frame'),(6,'phase'),(0xe4,'phraseIndex'),(0xe6,'armSwung'),(0xe8,'headTurn'),(0xee,'propActive')]:output[key]=signed(obj+offset)
        for offset,key in [(0x66,'headFrame'),(0xd8,'heldBank'),(0x74,'heldFrame')]:output[key]=signed(0x90000+offset)
        return output


def fixture(source):
    oracle=SpockLyreOracle(source);rows=[]
    base=dict(seed=1992,now=10000,deadline=0,blocked=False,drawingBlocked=False,current=4,present=1,direction=0,x=320,y=120,width=640,sounds=[1506,1507,1508],lengths=[3010,1580,940],phase=1,frame=0,phraseRow=0,phraseIndex=0,armSwung=0,headTurn=0,propActive=0,propDone=True,propPoint=[200,200],armRect=[-10,-10,10,10],headFrame=0,heldBank=-1,heldFrame=0)
    for seed in [0,1,42,1992,65535]:
        for phase,frames in [(0,[0,1]),(1,range(9)),(2,[0]),(3,range(9)),(4,[0]),(5,[0])]:
            for frame in frames:
                for direction in [-1,0,1]:
                    state=base|dict(seed=seed,phase=phase,frame=frame,direction=direction);rows.append(dict(input=state,output=oracle.run(state)))
    for row in range(5):
        for index in range(8):
            for armSwung in [0,1]:
                for headTurn in [0,1]:
                    state=base|dict(phase=2,phraseRow=row,phraseIndex=index,armSwung=armSwung,headTurn=headTurn);rows.append(dict(input=state,output=oracle.run(state)))
    for phase in range(6):
        for now in [9999,10000,10001,0xffffffff]:
            for blocked,drawingBlocked in [(False,False),(True,False),(False,True)]:
                for propDone in [False,True]:
                    state=base|dict(phase=phase,now=now,deadline=10000,blocked=blocked,drawingBlocked=drawingBlocked,propActive=1,propDone=propDone,frame=1);rows.append(dict(input=state,output=oracle.run(state)))
    for sounds,lengths in [([0,0,0],[0,0,0]),([1506,0,1508],[3010,0,940])]:
        for row in range(5):
            for index in range(8):
                state=base|dict(phase=2,phraseRow=row,phraseIndex=index,sounds=sounds,lengths=lengths);rows.append(dict(input=state,output=oracle.run(state)))
    for phase in range(6):
        for frame in [0,1]:
            state=base|dict(phase=phase,frame=frame,present=0,propActive=1);rows.append(dict(input=state,output=oracle.run(state)))
    trajectories=[]
    for row in range(5):
        state=base|dict(phraseRow=row);trajectory=[]
        for callback in range(2000):
            output=oracle.run(state);trajectory.append(dict(input=state.copy(),output=output))
            if output['current']==13:break
            state=state|{key:value for key,value in output.items()if key not in ['result','events']}|dict(now=state['now']+25)
        else:raise RuntimeError('Lyre did not finish within the declared callback budget')
        trajectories.append(trajectory)
    return dict(sourceHashes=HASHES,routine='SPOCK7:1f11; controlled constructor state; look/drawing/prop contracts',rows=rows,trajectories=trajectories)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.write_text(json.dumps(fixture(args.source),separators=(',',':'))+'\n')
