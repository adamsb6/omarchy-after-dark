#!/usr/bin/env python3
"""Original Lyre constructor including flying-prop allocation/path/RNG.

The two undefined Start comparison words are explicit compatibility inputs.
Heap allocation is zeroed as original XObject::new; bitmap/Background services
are declared. No native allocator ordering, GDI pixels or host API is inferred.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_ctor_oracle import SpockCtorOracle,HASHES

class SpockLyreCtorOracle(SpockCtorOracle):
    def __init__(self,source):
        super().__init__(source)
        for off in [0xd49,0x10c2]:self.traps.pop(self.bases[4]+off,None)
    def hook(self,u,address,size,extra):
        if address==self.bases[4]+0xd49:self.events.append(['construct-prop'])
        if address==self.bases[4]+0x10c2:
            a=self.args(7);points=[list(struct.unpack('<2h',self.u.mem_read(a[i]+16*a[i+1],4)))for i in [2,4]];self.events.append(['prop-start',*points,a[6]])
            direction=self.input['legacyDirection']
            if direction=='toward-target':direction=1 if points[1][0]>points[0][0]else -1
            if direction not in [-1,1]:raise ValueError('Explicit legacy comparison policy required')
            sp=u.reg_read(self.reg.UC_X86_REG_SP);self.word(0xe0000+sp-6,0 if direction==1 else 1);self.word(0xe0000+sp-10,1 if direction==1 else 0)
        name=self.traps.get(address)
        if name=='internal:3:0a96':
            a=self.args(5);self.set_rectangle(self.point(*a[2:4]),[0,0,26,55]);self.ret()
        elif name and '@Background@0AddSprite$' in name:
            a=self.args(8);rect=self.rectangle(self.point(*a[6:8]));self.set_rectangle(self.point(*a[2:4])+0x28,rect);self.events.append(['add-lyre',rect]);self.ret()
        else:super().hook(u,address,size,extra)
    def run(self,state):
        out=super().run(state);p=self.read(0xa00ea)+16*self.read(0xa00ec);path=self.read(p+0x8a)+16*self.read(p+0x8c)
        s=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0];d=lambda a:struct.unpack('<I',self.u.mem_read(a,4))[0]
        out['prop']=dict(x=s(p+0x62),y=s(p+0x64),remaining=s(p+0x88),direction=s(p+0x8e),deadline=d(p+0x66),index=d(p+0x84),start=list(struct.unpack('<2h',self.u.mem_read(p+0x90,4))),target=list(struct.unpack('<2h',self.u.mem_read(p+0x94,4))),rect=self.rectangle(p+0x28),path=dict(start=list(struct.unpack('<2h',self.u.mem_read(path+4,4))),end=list(struct.unpack('<2h',self.u.mem_read(path+8,4))),waves=s(path+0x1c)//128,steps=d(path+0x14)))
        return out

def fixture(source):
    oracle=SpockLyreCtorOracle(source);rows=[]
    for seed in [0,1,2,42,1992,65535]:
        for present in [0,1]:
            for direction in [-1,0,1]:
                for legacy in [-1,1,'toward-target']:
                    for sound in [False,True]:
                        state=dict(kind='lyre',seed=seed,present=present,current=4,direction=direction,soundAvailable=sound,asyncCapable=1,x=320,y=120,viewport=[0,0,640,480],marginX=88,marginY=123,now=10000,legacyDirection=legacy);rows.append(dict(input=state,output=oracle.run(state)))
    return dict(sourceHashes=HASHES,contracts=['Original7:19a5 and4:0d49/10c2 execute inline, with sourceplacement/mirror/random/path arithmetic','Resource3301 bank7 frame1 declared26x55; Sprite/Background initialization is geometry service','Uninitialized comparison words supplied as explicit fixed/toward-target policy; native selector order excluded'],rows=rows)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
