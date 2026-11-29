#!/usr/bin/env python3
"""Execute original prop and Drop destructors at declared resource/GDI sinks."""
import argparse,json,struct
from pathlib import Path
from spock_director_oracle import SpockDirectorOracle,HASHES

PROPS={'flower':(0x170d,0x74),'lyre':(0xfc7,0x6a),'horta':(0x997,0x6c),'poof':(0x2029,0xb2),'nomad':(0x3079,0x70)}

class SpockCleanupOracle(SpockDirectorOracle):
 def __init__(self,source):
  super().__init__(source,(1,4,5,7,13,15));self.execute_segments=[1,4,7]
  from unicorn import UC_HOOK_MEM_WRITE
  self.u.hook_add(UC_HOOK_MEM_WRITE,self.write)
 def write(self,u,access,address,size,value,extra):
  if address==0x900da:self.events.append(['suppress',value])
 def hook(self,u,address,size,extra):
  n=self.traps.get(address)
  if n and 'Background@0RemoveSprite' in n:
   a=self.args(5);ptr=a[2]+16*a[3];self.events.append(['remove',self.ids[ptr],a[4],self.read(0x900da)]);self.ret()
  elif n and 'Background@0Validate' in n:self.events.append(['validate',self.read(0x900da)]);self.ret()
  elif n and ('Sprite@0$bdtr'in n or 'XObject@0$bdtr'in n or 'XObject@0$bdele'in n):self.ret()
  elif n=='delete-scan':self.events.append(['delete','scan']);self.ret()
  else:super().hook(u,address,size,extra)
 def run(self,c):
  self.events=[];self.u.mem_write(0x90000,bytes(0x800));self.u.mem_write(0xa0000,bytes(0x5000));self.u.mem_write(0xe0000,bytes(65536));p=self.bases[13]
  self.u.mem_write(p+0x54,struct.pack('<HH',0,0x9200 if c['background']else 0));self.u.mem_write(p+0x58,struct.pack('<HH',0,0x9000));self.word(0x900da,c['suppress']);self.ids={0xa0000:c['kind'],0xa1000:'flower',0xa3000:'poof'}
  if c['kind']=='drop':
   for off,ptr in[(0x2ae,0xa2000),(0x2b2,0xa1000),(0x2b6,0xa3000)]:self.u.mem_write(0xa0000+off,struct.pack('<HH',ptr&15,ptr//16))
   self.u.mem_write(0xa1000,struct.pack('<HH',0x3739,self.bases[4]//16));self.u.mem_write(0xa3000,struct.pack('<HH',0x3715,self.bases[4]//16));self.u.mem_write(0xa2000,struct.pack('<HH',0,0x9400));self.u.mem_write(0x94000,struct.pack('<HH',*self.trap('delete-scan')))
   self.word(0xa1074,c['flowerAdded']);self.word(0xa30b2,c['poofAdded']);segment,offset=7,0x2908
  else:
   offset,flag=PROPS[c['kind']];segment=4;self.word(0xa0000+flag,c['added'])
  for r,v in[(self.reg.UC_X86_REG_CS,self.bases[segment]//16),(self.reg.UC_X86_REG_IP,offset),(self.reg.UC_X86_REG_DS,self.bases[15]//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678)]:self.u.reg_write(r,v)
  self.u.mem_write(0xeff00,struct.pack('<5H',0,0xf000,0,0xa000,0));self.u.emu_start(self.bases[segment]+offset,0xfffff,count=500000,timeout=1000000)
  for r,v in[(self.reg.UC_X86_REG_CS,0xf000),(self.reg.UC_X86_REG_SP,0xff04),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678)]:
   if self.u.reg_read(r)!=v:raise RuntimeError('Original destructor instruction/ABI bound')
  return dict(events=self.events,suppress=self.read(0x900da))

def fixture(source):
 o=SpockCleanupOracle(source);rows=[]
 for background in[0,1]:
  for suppress in[0,1]:
   for kind in PROPS:
    for added in[0,1]:
     c=dict(kind=kind,background=background,suppress=suppress,added=added);rows.append(dict(input=c,output=o.run(c)))
   for flowerAdded in[0,1]:
    for poofAdded in[0,1]:
     c=dict(kind='drop',background=background,suppress=suppress,flowerAdded=flowerAdded,poofAdded=poofAdded);rows.append(dict(input=c,output=o.run(c)))
 return dict(sourceHashes=HASHES,routines=['SPOCK4 prop destructors170d/0fc7/0997/2029/3079 and7:2908 Drop destructor'],
  contracts=['Original prop-added and background-presence guards; figureDA writes recorded at actual CPU stores',
              'Background Remove/Validate are declared sinks, independently qualified by retained-background fixture',
              'Child bank/path resources are zero; scanner destructor is a declared non-drawing service; no native raster claim'],rows=rows)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
