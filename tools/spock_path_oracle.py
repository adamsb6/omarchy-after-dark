#!/usr/bin/env python3
"""Execute bounded original Spock prop paths and original integer sine.

Only hash-qualified original arithmetic runs in private memory. Coordinates,
path modes and screen bounds are supplied inputs; no prop constructor or
Windows/host API executes. This is not a whole-scene motion timing proof.
"""
import argparse
import struct
import json
from pathlib import Path

from spock_director_oracle import SpockDirectorOracle,HASHES
from ne16 import NE,relocated_bytes
class SpockPathOracle(SpockDirectorOracle):
 def __init__(self,source,segments=(1,4,5,13,15)):
  super().__init__(source,segments);self.execute_segments=[1,4];a=NE(Path(source)/'AD_MOD.DLL');self.math=a;self.ab={43:0x60000,63:0x70000}
  for s,b in self.ab.items():self.u.mem_write(b,a.segs[s-1]['data'])
  for s,b in self.ab.items():
   data=a.segs[s-1];p=data['offset']+data['size']
   if not data['flags']&0x100:continue
   for i in range(a.u16(p)):
    width,flags,off,_,_=struct.unpack_from('<BB3H',a.b,p+2+i*8);target=a.relocs[s-1][off]
    if target[0]=='osfixup':continue
    dest=(target[2],self.ab[target[1]]//16)if target[0]=='internal'and target[1]in self.ab else self.trap('unsupported-math:'+str(target))
    seen=set();at=off
    while at!=65535:
     if at in seen:raise RuntimeError('Relocation cycle')
     seen.add(at);self.u.mem_write(b+at,relocated_bytes(width,dest,data['data'][at:at+4],bool(flags&4)))
     if flags&4:break
     at=struct.unpack_from('<H',data['data'],at)[0]
 def hook(self,u,address,size,extra):
  if self.ab[43]<=address<self.ab[43]+len(self.math.segs[42]['data']):return
  if self.traps.get(address)=='@FSINI$QS':
   self.u.reg_write(self.reg.UC_X86_REG_CS,self.ab[43]//16);self.u.reg_write(self.reg.UC_X86_REG_IP,166);return
  super().hook(u,address,size,extra)
 def call(self,offset,args,segment=4):
  for r,v in [(self.reg.UC_X86_REG_DS,self.bases[15]//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[segment]//16),(self.reg.UC_X86_REG_IP,offset)]:self.u.reg_write(r,v)
  self.u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(args)),0,0xf000,*[v&65535 for v in args]));self.u.emu_start(self.bases[segment]+offset,0xfffff,count=500000,timeout=1000000)
  if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Execution limit/ABI')
  return self.u.reg_read(self.reg.UC_X86_REG_AX)
 def profile(self,start,end,step=10,amplitude=75,waves=1):
  self.u.mem_write(0x90000,bytes(64));self.u.mem_write(0x91000,struct.pack('<2h',*start));self.u.mem_write(0x91010,struct.pack('<2h',*end));self.u.mem_write(0x91020,struct.pack('<4h',0,0,640,480))
  self.call(0x29d9,[0,0x9000,0,0x9100,0,0x9101,step,amplitude,waves,0,0x9102]);raw=bytes(self.u.mem_read(0x90000,36));steps=struct.unpack_from('<i',raw,20)[0];out=[]
  for mode in [-1,0,1]:
   for i in range(steps+2):
    self.u.mem_write(0x92000,struct.pack('<2h',-1234,-5678));done=self.call(0x2ac2,[0,0x9000,i,0,0x9200,mode]);out.append(dict(mode=mode,index=i,done=done,point=list(struct.unpack('<2h',self.u.mem_read(0x92000,4)))))
  return dict(start=start,end=end,step=step,amplitude=amplitude,waves=waves,steps=steps,rows=out)
def fixture(source):
 p=SpockPathOracle(source)
 rows=[p.profile(*args)for args in [([-50,20],[174,400]),([710,20],[174,400]),([100,100],[100,380]),([174,400],[710,30]),([4096,0],[-50,120]),([640,400],[0,20],10,75,2)]]
 return dict(sourceHashes=HASHES, rows=rows,sine=list(struct.unpack_from('<129H',p.math.segs[62]['data'],0x30a)))

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
 args=parser.parse_args();args.output.write_text(json.dumps(fixture(args.source),separators=(',',':'))+'\n')
