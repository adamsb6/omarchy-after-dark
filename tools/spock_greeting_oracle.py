#!/usr/bin/env python3
"""Bounded original Spock actions0/1/12, with explicit graphics/prop contracts.

The original constructor/update instructions execute in private memory. Nested
scan and Nomad motion are declared caller-supplied results, not emulated here.
No original binary is loaded by Windows or by the host operating system.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_director_oracle import SpockDirectorOracle,HASHES

class SpockGreetingOracle(SpockDirectorOracle):
    def trap(self,name):
        if 'theirSoundDatabase' in name:return 0,0x9a00
        return super().trap(name)

    def __init__(self,source):
        super().__init__(source,(1,5,7,8,13,15));self.execute_segments=[1,5,7,8]
        for seg,offset,name in [(5,0x232b,'part-center'),(5,0x1d79,'transport-out'),(5,0x2ba9,'look'),(7,0x0000,'construct-scan'),(7,0x0454,'nested-scan')]:self.traps[self.bases[seg]+offset]=name
        self.u.mem_write(0x9a000,struct.pack('<HH',0,0x9b00));self.u.mem_write(0x9b000,struct.pack('<HH',0,0x9c00))
        for off in [8,16]:self.u.mem_write(0x9c000+off,struct.pack('<HH',*self.trap('load-sound')))
        self.u.mem_write(0x90000,struct.pack('<HH',0,0x9300));self.u.mem_write(0x93004,struct.pack('<HH',*self.trap('move-spock')))
        from unicorn import UC_HOOK_MEM_WRITE
        self.recordWrites=False;self.u.hook_add(UC_HOOK_MEM_WRITE,self.write_hook)

    def write_hook(self,u,access,address,size,value,extra):
        if not self.recordWrites or size!=2:return
        for start,label in [(0x90062,'image'),(0x900c6,'bank')]:
            if start<=address<start+20 and (address-start)%2==0:self.events.append([label,(address-start)//2,value if value<32768 else value-65536])

    def hook(self,u,address,size,extra):
        name=self.traps.get(address);args=self.args
        point=lambda a:list(struct.unpack('<2h',self.u.mem_read(a[1]*16+a[0],4)))
        if name=='point':
            if self.input.get('realPlace'):return
            self.events.append(['point']);self.ret()
        elif name=='part-center':self.events.append([name,*[v if v<32768 else v-65536 for v in args(3)]]);self.ret()
        elif name in ['transport','transport-out']:
            self.events.append([name]);self.word(self.bases[13]+0x84,int(name=='transport'));self.ret()
        elif name=='scan':
            if self.input.get('realMirror'):return
            self.events.append(['scan']);self.ret()
        elif name=='internal:3:0b0b':self.events.append(['mirror-bank',args(2)[0]-1000]);self.ret()
        elif name=='pose':self.events.append(['pose',*args(2)]);self.ret()
        elif name=='look':self.events.append(['look',*point(args(2))]);self.ret()
        elif name=='internal:4:0000':self.events.append(['clear']);self.ret()
        elif name=='internal:4:0021':self.u.mem_write(args(4)[3]*16+args(4)[2],bytes(8));self.events.append(['get-rect']);self.ret()
        elif name=='move-spock':self.events.append(['move-spock']);self.ret()
        elif name and 'Background@0Validate' in name:self.events.append(['validate']);self.ret()
        elif name and 'Play$' in name:self.events.append(['play',args(4)[2]]);self.ret()
        elif name and 'GetSoundLength' in name:self.ret(self.input['soundLength'])
        elif name and 'XObject@0$bctr' in name:self.ret()
        elif name=='load-sound':
            a=args(4);cue=a[2]+a[3];self.events.append(['load-sound',cue]);self.ret(cue if self.input.get('soundAvailable',True)else 0)
        elif name=='construct-scan':self.events.append([name]);self.ret(0xa1000000)
        elif name=='internal:4:2d5b':self.events.append(['construct-nomad']);self.ret(0xa2000000)
        elif name=='internal:4:323e':
            a=args(6);self.events.append(['nomad-path',point(a[2:4]),point(a[4:6])]);self.ret()
        elif name=='internal:4:3276':self.events.append(['nomad-step',args(3)[2]if args(3)[2]<32768 else args(3)[2]-65536]);self.ret(int(self.input['propDone']))
        elif name=='internal:4:3343':self.events.append(['nomad-spin']);self.ret()
        elif name=='nested-scan':
            self.events.append(['nested-scan']);self.word(self.bases[13]+0x7a,self.input['scanCurrent']);self.u.mem_write(self.bases[13]+0x7c,struct.pack('<I',self.input['scanDeadline']));self.ret(self.input['scanResult'])
        else:super().hook(u,address,size,extra)

    def run(self,state):
        self.input=state;self.events=[]
        for seg,contents in self.initial.items():self.u.mem_write(self.bases[seg],contents)
        self.u.mem_write(0xe0000,bytes(65536));self.u.mem_write(0xa0000,bytes(1024));self.u.mem_write(0xa2000,bytes(256))
        p=self.bases[13];ds=self.bases[15];obj=0xa0000
        fields={0x7a:state['current'],0x84:state['present'],0x86:state['facing'],0x88:state['asyncCapable'],0x8c:int(state['blocked']),0x8e:int(state['drawingBlocked']),0x28:state['sound'],0x3c:state['nomadSound'],0x58:0,0x5a:0x9000,0x80:state['x'],0x82:state['y']}
        for off,v in fields.items():self.word(p+off,v)
        for bank in range(8):self.word(p+bank*4,1000+bank)
        self.word(p+0x70,state.get('marginX',88));self.word(p+0x72,state.get('marginY',123))
        self.u.mem_write(p+0x7c,struct.pack('<I',state['deadline']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
        for off,v in [(0x16fa,state['left']),(0x16fc,0),(0x16fe,state['width']),(0x1700,state['height'])]:self.word(ds+off,v)
        self.u.mem_write(0x90062,struct.pack('<7h',*state['images']));self.u.mem_write(0x900c6,struct.pack('<7h',*state['banks']))
        action=state['action'];constructor=state.get('constructor',False)
        if action==0:
            self.u.mem_write(obj+4,struct.pack('<I',state['finishDeadline']));self.word(obj+8,state['phase']);self.word(obj+10,state['frame']);segment,offset=8,0xe05 if constructor else 0xf18
        elif action==1:
            self.word(obj+4,state['phase']);self.word(obj+6,state['frame']);segment,offset=8,0x12a1 if constructor else 0x13e6
        elif action==12:
            for off,key in [(4,'phase'),(0x12,'arrive'),(0x18,'plays')]:self.word(obj+off,state[key])
            for off,key in [(0xe,'spinDeadline'),(0x14,'quoteDeadline')]:self.u.mem_write(obj+off,struct.pack('<I',state[key]))
            self.u.mem_write(obj+6,struct.pack('<4H',0,0xa100,0,0xa200));self.u.mem_write(0xa2062,struct.pack('<2h',*state['propPoint']));segment,offset=7,0x2f44 if constructor else 0x32f5
        else:raise ValueError('Unsupported action')
        for r,v in [(self.reg.UC_X86_REG_DS,ds//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[segment]//16),(self.reg.UC_X86_REG_IP,offset)]:self.u.reg_write(r,v)
        self.u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,0,0xa000));self.recordWrites=True;self.u.emu_start(self.bases[segment]+offset,0xfffff,count=500000,timeout=1000000);self.recordWrites=False
        if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original greeting execution/ABI limit')
        s=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0];d=lambda a:struct.unpack('<I',self.u.mem_read(a,4))[0]
        out=dict(result=self.u.reg_read(self.reg.UC_X86_REG_AX),current=self.read(p+0x7a),present=self.read(p+0x84),deadline=d(p+0x7c),seed=d(ds+0x14f2),images=list(struct.unpack('<7h',self.u.mem_read(0x90062,14))),banks=list(struct.unpack('<7h',self.u.mem_read(0x900c6,14))),events=self.events)
        if constructor:out.pop('result');out.update(sound=self.read(p+0x28),nomadSound=self.read(p+0x3c))
        if constructor or state.get('realPlace')or state.get('realMirror'):out.update(x=s(p+0x80),y=s(p+0x82),facing=s(p+0x86))
        if action==0:out.update(phase=s(obj+8),frame=s(obj+10),finishDeadline=d(obj+4))
        elif action==1:out.update(phase=s(obj+4),frame=s(obj+6))
        else:out.update(phase=s(obj+4),arrive=s(obj+0x12),plays=s(obj+0x18),spinDeadline=d(obj+0xe),quoteDeadline=d(obj+0x14))
        return out


def fixture(source):
    oracle=SpockGreetingOracle(source);rows=[];constructors=[]
    base=dict(seed=1992,now=10000,deadline=0,blocked=False,drawingBlocked=False,current=0,present=0,facing=0,asyncCapable=1,sound=1001,nomadSound=1912,soundLength=2300,phase=0,frame=0,finishDeadline=0,images=[0]*7,banks=[0]*7,x=320,y=140,left=0,width=640,height=480,arrive=0,plays=0,spinDeadline=0,quoteDeadline=0,propDone=False,propPoint=[300,200],scanResult=1,scanCurrent=12,scanDeadline=12000)
    for action in [0,1,12]:
        for present in [0,1]:
            for facing in [0,1]:
                for asyncCapable in [0,1]:
                    for seed in [0,42,1992]:
                        state=base|dict(action=action,current=action,present=present,facing=facing,asyncCapable=asyncCapable,seed=seed,constructor=True);constructors.append(dict(input=state,output=oracle.run(state)))
        for present in [0,1]:
            for facing in [-1,0,1]:
                for soundAvailable in [False,True]:
                    state=base|dict(action=action,current=action,present=present,facing=facing,soundAvailable=soundAvailable,constructor=True,realPlace=True,realMirror=True,viewport=[0,0,640,480],marginX=88,marginY=123);constructors.append(dict(input=state,output=oracle.run(state)))
        for phase in range(3):
            for frame in (range(7)if action==0 and phase==1 else range(5)if action==1 and phase==0 else [0]):
                for asyncCapable in [0,1]:
                    for sound in [0,1001]:
                        for now in [9999,10000,10001,0xffffffff]:
                            state=base|dict(action=action,current=action,phase=phase,frame=frame,asyncCapable=asyncCapable,sound=sound,now=now,deadline=10000);rows.append(dict(input=state,output=oracle.run(state)))
        for phase in range(3):
            for blocked,drawingBlocked in [(True,False),(False,True)]:
                state=base|dict(action=action,current=action,phase=phase,blocked=blocked,drawingBlocked=drawingBlocked);rows.append(dict(input=state,output=oracle.run(state)))
    for seed in [0,1,42,1992,65535]:
        for phase in range(3):
            for arrive in [0,1]:
                for propDone in [False,True]:
                    for scanCurrent in [12,13]:
                        for plays in [0,2,3]:
                            state=base|dict(action=12,current=12,phase=phase,arrive=arrive,propDone=propDone,scanCurrent=scanCurrent,seed=seed,plays=plays);rows.append(dict(input=state,output=oracle.run(state)))
    for now in [9999,10000,10001]:
        for phase in [1,2]:
            for nomadSound in [0,1912]:
                state=base|dict(action=12,current=12,phase=phase,now=now,quoteDeadline=10000,spinDeadline=10000,nomadSound=nomadSound);rows.append(dict(input=state,output=oracle.run(state)))
    for seed in [0,1,42,1992,65535]:
        state=base|dict(action=0,current=0,seed=seed,realPlace=True,viewport=[0,0,640,480],marginX=88,marginY=123);rows.append(dict(input=state,output=oracle.run(state)))
    trajectories=[]
    for action in [0,1]:
        for seed in [0,1,42,1992,65535]:
            for asyncCapable in [0,1]:
                state=base|dict(action=action,current=action,seed=seed,asyncCapable=asyncCapable,constructor=True)
                initialized=oracle.run(state);state=state|{k:v for k,v in initialized.items()if k!='events'}|dict(constructor=False);trajectory=[]
                for callback in range(400):
                    output=oracle.run(state);trajectory.append(dict(input=state.copy(),output=output))
                    if output['current']==13:break
                    state=state|{k:v for k,v in output.items()if k not in ['result','events']}|dict(now=state['now']+50)
                else:raise RuntimeError('Original greeting/salute did not finish in the declared callback budget')
                trajectories.append(trajectory)
    return dict(sourceHashes=HASHES,routines=['SPOCK8:0e05/0f18/1121','SPOCK8:12a1/13e6','SPOCK7:2f44/32f5'],contracts=['Sprite clear/position/center and transport are recorded requests','Nested scan result/current/deadline and moving Nomad result/point are supplied','Sound loading returns the literal base+index cue identifier; supplied length is milliseconds','Sound imported data pointer is explicitly allocated, preserving NE additive offsets'],constructors=constructors,rows=rows,trajectories=trajectories)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
