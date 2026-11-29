#!/usr/bin/env python3
"""Execute original Spock pose/table/centering composition without raster APIs.

Original1/4/5 instructions operate on a ten-part sprite in bounded private
memory. The bitmap-bank service supplies original resource frame dimensions;
no original Windows API or host API executes and native pixels are not claimed.
"""
import argparse
import copy
import json
from pathlib import Path
import struct
from adextract import extract
from adstartrek import bitmap_data
from spock_horta_oracle import SpockHortaOracle,HASHES

BANKS=[3200,3200,3215,3220,3230,3245,3270,3300]
TABLES={'scan':(0x2d8,0x33a,0x39c,7,7),'communicator':(0x460,0x4a6,0x4ec,7,5),'mind-meld':(0x578,0x5be,0x604,7,5),'lyre':(0x690,0x6a8,0x6c0,6,2),'drop-tricorder':(0x76a,0x804,0x89e,7,11),'walk':(0xa12,0xb02,0xbf2,8,15),'phaser':(0xe92,0xef4,0xf56,7,7)}

class SpockSpriteOracle(SpockHortaOracle):
    def __init__(self,source):
        super().__init__(source);self.execute_segments=[1,4,5];del self.traps[self.bases[5]+0x267d];del self.traps[self.bases[5]+0x2ba9]
        path=Path(source)/'SPOCK.AD'
        _,resources=extract(path);images=bitmap_data(resources);self.dimensions={rid:list(max(items,key=lambda item:(item[2],item[0].type))[1].size)for rid,items in images.items()}
    def hook(self,u,address,size,extra):
        if self.traps.get(address)=='internal:3:0a96':
            a=self.args(5);bank=a[0]-1000;image=BANKS[bank]+a[4];w,h=self.dimensions[image];self.set_rectangle(self.point(a[2],a[3]),[0,0,w,h]);self.ret()
        else:super().hook(u,address,size,extra)
    def call(self,segment,offset,args):
        for register,value in [(self.reg.UC_X86_REG_DS,self.bases[15]//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[segment]//16),(self.reg.UC_X86_REG_IP,offset)]:self.u.reg_write(register,value)
        self.u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(args)),0,0xf000,*[v&65535 for v in args]));self.u.emu_start(self.bases[segment]+offset,0xfffff,count=500000,timeout=1000000)
        if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original sprite execution/ABI limit')
    def prepare(self,state):
        self.input={'now':0};self.events=[]
        for segment,contents in self.initial.items():self.u.mem_write(self.bases[segment],contents)
        for address in [0xe0000,0x90000,0xb0000]:self.u.mem_write(address,bytes(65536))
        self.u.reg_write(self.reg.UC_X86_REG_FPCW,0x037f);self.u.reg_write(self.reg.UC_X86_REG_FPTAG,0xffff)
        p=self.bases[13]
        for offset,value in {0x58:0,0x5a:0x9000,0x80:state['x'],0x82:state['y'],0x86:state['direction']}.items():self.word(p+offset,value)
        for bank in range(8):self.u.mem_write(p+bank*4,struct.pack('<HH',1000+bank,0))
        for slot in range(10):
            self.word(0x90062+slot*2,state['images'][slot]);self.word(0x900c6+slot*2,state['banks'][slot]);self.set_rectangle(0x90076+slot*8,state['rects'][slot])
    def output(self):
        self.call(4,0x21,[0,0x9000,0,0x9200]);read=lambda p:struct.unpack('<h',self.u.mem_read(p,2))[0]
        return dict(banks=[read(0x900c6+i*2)for i in range(10)],images=[read(0x90062+i*2)for i in range(10)],rects=[self.rectangle(0x90076+i*8)for i in range(10)],bounds=self.rectangle(0x92000))
    def step(self,op):
        if op['kind']=='pose':self.call(5,0x267d,[op['selector'],op['mirror']])
        elif op['kind']=='look':self.u.mem_write(0x91000,struct.pack('<2h',op['x'],op['y']));self.call(5,0x2ba9,[0,0x9100])
        elif op['kind']=='clear':self.call(4,0,[0,0x9000])
        elif op['kind']=='center':self.call(5,0x232b,[op['slot'],op['x'],op['y']])
        elif op['kind']=='table':
            group,frame,center,parts,frames=TABLES[op['table']];ds=self.ne.segs[14]['data']
            for to,start,n in [(0xb0000,group,parts*frames*2),(0xb1000,frame,parts*frames*2),(0xb2000,center,parts*frames*4)]:self.u.mem_write(to,ds[start:start+n])
            slot=op['slot'];self.call(5,0x24a4,[slot*frames*2,0xb000,slot*frames*2,0xb100,slot*frames*4,0xb200,op['column'],slot,op['resolve']])
        else:raise ValueError('Unknown sprite operation')
        return self.output()


def fixture(source):
    oracle=SpockSpriteOracle(source);rows=[]
    base=dict(x=320,y=120,direction=0,banks=[-1]*10,images=[0]*10,rects=[[0,0,0,0]for _ in range(10)])
    for direction in [-1,0,1]:
        for selector in range(13):
            for mirror in [0,1]:
                state=copy.deepcopy(base)|dict(direction=direction);oracle.prepare(state);op=dict(kind='pose',selector=selector,mirror=mirror);rows.append(dict(input=state,ops=[op],outputs=[oracle.step(op)]))
    for name,(_,_,_,parts,frames) in TABLES.items():
        for direction in [-1,0,1]:
            for resolve in [0,1]:
                for initialPose in [0,8]:
                    state=copy.deepcopy(base)|dict(direction=direction);oracle.prepare(state);ops=[dict(kind='pose',selector=initialPose,mirror=0)];outputs=[oracle.step(ops[0])]
                    for column in range(frames):
                        for slot in range(parts):
                            op=dict(kind='table',table=name,column=column,slot=slot,resolve=resolve);ops.append(op);outputs.append(oracle.step(op))
                    rows.append(dict(input=state,ops=ops,outputs=outputs))
    for x,y in [(-100,-50),(0,0),(32760,-32750)]:
        for direction in [-1,1]:
            state=copy.deepcopy(base)|dict(x=x,y=y,direction=direction);oracle.prepare(state);ops=[dict(kind='pose',selector=0,mirror=1),dict(kind='center',slot=2,x=-1,y=3),dict(kind='clear')];rows.append(dict(input=state,ops=ops,outputs=[oracle.step(op)for op in ops]))
    for direction in [-1,0,1]:
        for dx in [-200,-121,-120,-21,-20,0,20,21,120,121,200]:
            for dy in [-121,-120,-73,-72,-21,-20,0,20,21,72,73,120,121]:
                state=copy.deepcopy(base)|dict(direction=direction);oracle.prepare(state);op=dict(kind='look',x=state['x']+dx,y=state['y']+dy);rows.append(dict(input=state,ops=[op],outputs=[oracle.step(op)]))
    return dict(sourceHashes=HASHES,routine='SPOCK5:232b/24a4/267d with original4 Clear/Bounds; original resource-size service',rows=rows)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.write_text(json.dumps(fixture(args.source),separators=(',',':'))+'\n')
