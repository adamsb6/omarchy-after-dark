#!/usr/bin/env python3
"""Execute original XObject::new while recording bounded Kernel API contracts.

GlobalAlloc/GlobalLock are modeled services; no Windows API or host API runs.
The original wrapper establishes allocation flags, pointer and calling convention.
"""
import argparse
import json
from pathlib import Path
import struct
from ne16 import NE,relocated_bytes
from spock_director_oracle import SpockDirectorOracle,HASHES

class SpockAllocationOracle(SpockDirectorOracle):
    def __init__(self,source):
        super().__init__(source);self.shared=NE(Path(source)/'AD_MOD.DLL');self.ab={37:0x60000,63:0x70000}
        for segment,base in self.ab.items():self.u.mem_write(base,self.shared.segs[segment-1]['data'])
        for segment,base in self.ab.items():
            data=self.shared.segs[segment-1];p=data['offset']+data['size']
            if not data['flags']&0x100:continue
            for i in range(self.shared.u16(p)):
                width,flags,offset,_,_=struct.unpack_from('<BB3H',self.shared.b,p+2+i*8);target=self.shared.relocs[segment-1][offset]
                if target[0]=='osfixup':continue
                if target[0]=='entry':target=('internal',*self.shared.entries[target[1]])
                destination=(target[2],self.ab[target[1]]//16)if target[0]=='internal'and target[1]in self.ab else self.trap('allocation:'+':'.join(map(str,target)))
                seen=set();at=offset
                while at!=65535:
                    if at in seen:raise RuntimeError('Allocation relocation cycle')
                    seen.add(at);self.u.mem_write(base+at,relocated_bytes(width,destination,data['data'][at:at+4],bool(flags&4)))
                    if flags&4:break
                    at=struct.unpack_from('<H',data['data'],at)[0]
    def hook(self,u,address,size,extra):
        if self.ab[37]<=address<self.ab[37]+len(self.shared.segs[36]['data']):return
        name=self.traps.get(address)
        if name=='allocation:ordinal:KERNEL:15':
            low,high,flags=self.args(3);count=low+65536*high
            if count!=self.count:raise RuntimeError('Unexpected original allocation size')
            self.events.append(['GlobalAlloc',flags,count]);self.u.mem_write(0x90000,bytes(count)if flags&0x40 else bytes([0xa5])*count);self.ret(1,6)
        elif name=='allocation:ordinal:KERNEL:18':
            handle=self.args(1)[0];self.events.append(['GlobalLock',handle]);self.ret(0x90000000,2)
        else:super().hook(u,address,size,extra)
    def run(self,count):
        self.count=count;self.events=[];self.u.mem_write(0xe0000,bytes(65536));self.u.mem_write(0x90000,bytes([0xa5])*count)
        for register,value in [(self.reg.UC_X86_REG_DS,self.bases[15]//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.ab[37]//16),(self.reg.UC_X86_REG_IP,0x7b)]:self.u.reg_write(register,value)
        self.u.mem_write(0xeff00,struct.pack('<3H',0,0xf000,count));self.u.emu_start(self.ab[37]+0x7b,0xfffff,count=10000,timeout=1000000)
        expected=[(self.reg.UC_X86_REG_CS,0xf000),(self.reg.UC_X86_REG_SP,0xff04),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_DS,self.bases[15]//16)]
        if any(self.u.reg_read(register)!=value for register,value in expected):raise RuntimeError('Original allocation execution/ABI limit')
        return dict(size=count,pointer=[self.u.reg_read(self.reg.UC_X86_REG_AX),self.u.reg_read(self.reg.UC_X86_REG_DX)],zeroed=not any(self.u.mem_read(0x90000,count)),events=self.events)


def fixture(source):
    oracle=SpockAllocationOracle(source)
    return dict(sourceHashes=HASHES,routine='AD_MOD37:007b XObject::new',kernelContract='Win16 GMEM_MOVEABLE=2, GMEM_ZEROINIT=64; successful GlobalAlloc/GlobalLock',rows=[oracle.run(count)for count in [1,4,124,244,308,428,708,1024,1148]])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.write_text(json.dumps(fixture(args.source),separators=(',',':'))+'\n')
