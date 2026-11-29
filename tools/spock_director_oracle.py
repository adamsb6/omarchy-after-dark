#!/usr/bin/env python3
"""Execute original Spock's encounter selection with explicit helper contracts.

Only hash-qualified original1/5 arithmetic executes in bounded private memory.
Actor construction, graphics and readiness are recorded helper contracts. This
qualifies selection, rejection history and deadlines, not complete Spock scenes.
Original binaries are read-only and never loaded by the host operating system.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from ne16 import NE,relocated_bytes

HASHES={'SPOCK.AD':'080ac3c72daeba2f9e85c38cdf2134e8b1e486688f2df3157ef8dc82cdce469f',
        'AD_MOD.DLL':'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'}


class SpockDirectorOracle:
    def __init__(self,source,segments=(1,5,13,15)):
        from unicorn import Uc,UC_ARCH_X86,UC_MODE_16,UC_HOOK_CODE,UC_HOOK_INTR,x86_const
        self.reg=x86_const;source=Path(source)
        for name,digest in HASHES.items():
            if hashlib.sha256((source/name).read_bytes()).hexdigest()!=digest:raise ValueError('Unqualified '+name)
        self.ne=NE(source/'SPOCK.AD');shared=NE(source/'AD_MOD.DLL')
        self.u=Uc(UC_ARCH_X86,UC_MODE_16);self.u.mem_map(0,0x100000)
        self.bases={s:0x10000+(s-1)*0x4000 for s in segments}
        self.traps={};self.services={};self.execute_segments=[1,5]
        for s,address in self.bases.items():self.u.mem_write(address,self.ne.segs[s-1]['data'])
        for s,address in self.bases.items():
            segment=self.ne.segs[s-1]
            if not segment['flags']&0x100:continue
            table=segment['offset']+segment['size']
            for i in range(self.ne.u16(table)):
                width,flags,offset,_,_=struct.unpack_from('<BB3H',self.ne.b,table+2+8*i)
                target=self.ne.relocs[s-1][offset]
                if target[0]=='entry':target=('internal',*self.ne.entries[target[1]])
                if target[0]=='internal':
                    destination=(target[2],self.bases[target[1]]//16)if target[1]in self.bases else self.trap(f'internal:{target[1]}:{target[2]:04x}')
                elif target[0]=='ordinal':
                    name=shared.names.get(target[2],str(target))if target[1]=='AD_MOD'else str(target)
                    destination=self.trap(name)
                elif target[0]=='osfixup':continue
                else:raise ValueError(target)
                visited=set();at=offset
                while at!=65535:
                    if at in visited:raise ValueError('Relocation cycle')
                    visited.add(at)
                    data=relocated_bytes(width,destination,segment['data'][at:at+4],bool(flags&4))
                    self.u.mem_write(address+at,data)
                    if flags&4:break
                    at=struct.unpack_from('<H',segment['data'],at)[0]
        for offset,name in [(0x1f00,'cleanup'),(0x2985,'scan'),(0x2286,'point'),(0x267d,'pose'),(0x18bd,'transport'),(0x2ba9,'bounds')]:self.traps[self.bases[5]+offset]=name
        self.traps[self.bases[1]+0x1e9e]='setjmp'
        self.initial={s:bytes(self.u.mem_read(address,len(self.ne.segs[s-1]['data'])))for s,address in self.bases.items()}
        self.u.hook_add(UC_HOOK_CODE,self.hook)
        self.u.hook_add(UC_HOOK_INTR,lambda *_:(_ for _ in ()).throw(RuntimeError('Forbidden interrupt')))

    def trap(self,name):
        # Imported far-pointer data uses words0/2 of a real data segment.
        # A code-trap selector aliases those words with the return sentinel;
        # constructor probes populate this explicit private SoundDatabase cell.
        if name=='@PortableModule@0theirSoundDatabase':return 0,0x9a00
        if name not in self.services:
            offset=0x100+8*len(self.services);self.services[name]=offset;self.traps[0xf0000+offset]=name
        return self.services[name],0xf000

    def word(self,p,value):self.u.mem_write(p,struct.pack('<H',value&65535))
    def read(self,p):return struct.unpack('<H',self.u.mem_read(p,2))[0]
    def args(self,n=8):return list(struct.unpack('<'+'H'*n,self.u.mem_read(0xe0000+self.u.reg_read(self.reg.UC_X86_REG_SP)+4,n*2)))
    def ret(self,value=0,cleanup=0):
        sp=self.u.reg_read(self.reg.UC_X86_REG_SP);off,segment=struct.unpack('<HH',self.u.mem_read(0xe0000+sp,4))
        for r,v in [(self.reg.UC_X86_REG_SP,sp+4+cleanup),(self.reg.UC_X86_REG_AX,value&65535),(self.reg.UC_X86_REG_DX,value>>16),(self.reg.UC_X86_REG_CS,segment),(self.reg.UC_X86_REG_IP,off)]:self.u.reg_write(r,v)

    def hook(self,_,address,size,__):
        if address==0xf0000:self.u.emu_stop();return
        name=self.traps.get(address)
        if name is None:
            if not any(self.bases[s]<=address<self.bases[s]+len(self.initial[s])for s in self.execute_segments):raise RuntimeError(('Forbidden code',hex(address)))
            return
        if 'GetMilliseconds' in name:self.ret(self.input['now'])
        elif name in ['internal:2:0650','internal:2:06bc']:self.ret(0) # declared normal selection branch
        elif name=='internal:8:1640':self.ret(int(self.input.get('phaserPositionReady',self.input.get('flowerReady',False))))
        elif name in ['internal:6:0000','internal:6:0039']or 'POPFARCATCH' in name:self.ret()
        elif name=='setjmp'or 'PUSHFARCATCH' in name:self.ret(0,4)
        elif name=='internal:4:0000':self.events.append('clear');self.ret()
        elif name in ['cleanup','scan','transport']:self.events.append(name);self.ret()
        elif name.startswith('internal:')and int(name.split(':')[1])in [7,8]:
            self.events.append('construct:'+':'.join(name.split(':')[1:]));self.ret(0x90000000)
        else:raise RuntimeError(('Unresolved original call',name,self.args()))

    def run(self,state):
        self.input=state;self.events=[]
        for s,contents in self.initial.items():self.u.mem_write(self.bases[s],contents)
        self.u.mem_write(0xe0000,bytes(65536));p=self.bases[13];ds=self.bases[15]
        for offset,value in [(0x78,state['previous']),(0x7a,state['current']),(0x84,state['present']),(0x86,state['facing']),(0x88,1),(0x8c,int(state['blocked']))]:self.word(p+offset,value)
        self.u.mem_write(p+0x7c,struct.pack('<I',state['deadline']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
        for i,value in enumerate(state['history']):self.word(p+0xc4+i*2,value)
        for r,v in [(self.reg.UC_X86_REG_DS,ds//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[5]//16),(self.reg.UC_X86_REG_IP,0x1203)]:self.u.reg_write(r,v)
        self.u.mem_write(0xeff00,struct.pack('<HH',0,0xf000))
        self.u.emu_start(self.bases[5]+0x1203,0xfffff,count=500000,timeout=1000000)
        if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000:raise RuntimeError('Original execution bound exhausted')
        if self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original calling convention violated')
        return dict(result=self.u.reg_read(self.reg.UC_X86_REG_AX),previous=self.read(p+0x78),current=self.read(p+0x7a),
            deadline=struct.unpack('<I',self.u.mem_read(p+0x7c,4))[0],seed=struct.unpack('<I',self.u.mem_read(ds+0x14f2,4))[0],
            history=list(struct.unpack('<20h',self.u.mem_read(p+0xc4,40))),events=self.events)


def fixture(source):
    oracle=SpockDirectorOracle(source);rows=[]
    for seed in [0,1,2,3,8,42,1992,65535,0x12345678]:
        for present in [0,1]:
            for facing in [-1,0,1]:
                for flower in [False,True]:
                    for history in [[-1]*20,[2,4,1]+[-1]*17,[6,7,8,11,12]+[-1]*15]:
                        state=dict(seed=seed,now=10000,deadline=0,previous=6,current=3,present=present,facing=facing,flowerReady=flower,blocked=False,history=history)
                        rows.append(dict(input=state,output=oracle.run(state)))
    for blocked,now,deadline in [(True,10000,0),(False,9999,10000),(False,10000,10000),(False,65536,65535),(False,0xffffffff,0xffffffff)]:
        state=dict(seed=1992,now=now,deadline=deadline,previous=7,current=2,present=1,facing=0,flowerReady=True,blocked=blocked,history=[-1]*20)
        rows.append(dict(input=state,output=oracle.run(state)))
    return dict(sourceHashes=HASHES,routine='SPOCK5:1203; declared normal readiness branch',rows=rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.write_text(json.dumps(fixture(args.source),separators=(',',':'))+'\n')
