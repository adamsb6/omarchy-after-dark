#!/usr/bin/env python3
"""Execute original AD_MOD pen/transfer-mode selection without a GDI implementation.

Original DeviceContext14/GraphicsState17 and WinPixels21 instructions select
ROP2/ROP3 codes and copy/stretch dispatch. GDI and pixel GetHdc are recorded
services; native raster pixels, device origins and sampling are excluded.
"""
import argparse
import json
from pathlib import Path
import struct
from ne16 import NE,relocated_bytes
from spock_director_oracle import SpockDirectorOracle,HASHES

class SpockPenOracle(SpockDirectorOracle):
 def __init__(self,source):
  super().__init__(source);self.shared=NE(Path(source)/'AD_MOD.DLL');self.shared_bases={14:0x60000,17:0x70000,21:0x78000,63:0x80000}
  for segment,base in self.shared_bases.items():self.u.mem_write(base,self.shared.segs[segment-1]['data'])
  for segment,base in self.shared_bases.items():
   data=self.shared.segs[segment-1];p=data['offset']+data['size']
   if not data['flags']&0x100:continue
   for i in range(self.shared.u16(p)):
    width,flags,offset,_,_=struct.unpack_from('<BB3H',self.shared.b,p+2+i*8);target=self.shared.relocs[segment-1][offset]
    if target[0]=='osfixup':continue
    if target[0]=='entry':target=('internal',*self.shared.entries[target[1]])
    destination=(target[2],self.shared_bases[target[1]]//16)if target[0]=='internal'and target[1]in self.shared_bases else self.trap('pen:'+':'.join(map(str,target)))
    seen=set();at=offset
    while at!=65535:
     if at in seen:raise RuntimeError('Pen relocation cycle')
     seen.add(at);self.u.mem_write(base+at,relocated_bytes(width,destination,data['data'][at:at+4],bool(flags&4)))
     if flags&4:break
     at=struct.unpack_from('<H',data['data'],at)[0]
 def hook(self,u,address,size,extra):
  if any(base<=address<base+len(self.shared.segs[segment-1]['data'])for segment,base in self.shared_bases.items()if segment in [14,17,21]):return
  name=self.traps.get(address)
  if name=='pen-pixel-hdc':self.ret(17 if self.args(2)[1]==0x9000 else 18)
  elif name in ['pen:ordinal:GDI:34','pen:ordinal:GDI:35']:
   count=10 if name.endswith(':34')else 12;self.events.append(['BitBlt'if count==10 else'StretchBlt',*self.args(count)]);self.ret(1,count*2)
  elif name=='pen:ordinal:GDI:4':
   rop,hdc=self.args(2);self.events.append(['SetROP2',hdc,rop]);self.ret(13,4)
  else:super().hook(u,address,size,extra)
 def run(self,mode,copy=False,stretch=False):
  self.events=[];self.u.mem_write(0x90000,bytes(256));self.word(0x90052,17);self.u.mem_write(0xe0000,bytes(65536))
  if copy:
   for base in [0x90000,0x92000]:
    self.u.mem_write(base,struct.pack('<HH',0,0x9300))
   self.u.mem_write(0x9305c,struct.pack('<HH',*self.trap('pen-pixel-hdc')));self.u.mem_write(0x94000,struct.pack('<4h',2,3,6,8));self.u.mem_write(0x95000,struct.pack('<4h',10,20,18 if stretch else 14,30 if stretch else 25))
  segment,offset=(21,0x38a)if copy else(14,0x5f7)
  for r,v in [(self.reg.UC_X86_REG_DS,self.bases[15]//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.shared_bases[segment]//16),(self.reg.UC_X86_REG_IP,offset)]:self.u.reg_write(r,v)
  args=[0,0x9000,0,0x9200,0,0x9400,0,0x9500,mode]if copy else[0,0x9000,mode]
  self.u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(args)),0,0xf000,*args));self.u.emu_start(self.shared_bases[segment]+offset,0xfffff,count=10000,timeout=1000000)
  for r,v in [(self.reg.UC_X86_REG_CS,0xf000),(self.reg.UC_X86_REG_SP,0xff04),(self.reg.UC_X86_REG_DS,self.bases[15]//16),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678)]:
   if self.u.reg_read(r)!=v:raise RuntimeError(('Original pen/copy execution/ABI limit',mode,copy,stretch,r,hex(self.u.reg_read(r)),hex(v),self.events))
  if copy:return dict(events=self.events)
  return dict(mode=self.read(0x90016),changed=self.read(0x90032),events=self.events)

def fixture(source):
 o=SpockPenOracle(source);return dict(sourceHashes=HASHES,routines=['AD_MOD14:05f7','AD_MOD17:0ad1','AD_MOD21:038a'],contract='SetROP2/BitBlt/StretchBlt and supplied pixel HDCs are recorded API contracts; native raster, origins and sampling are excluded',rows=[dict(input=mode,output=o.run(mode))for mode in range(8)],copies=[dict(mode=mode,stretch=stretch,output=o.run(mode,copy=True,stretch=stretch))for mode in range(8)for stretch in [False,True]])

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
