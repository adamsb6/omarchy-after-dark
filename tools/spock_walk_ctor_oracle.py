#!/usr/bin/env python3
"""Execute original Spock8:0168 walk/action11 constructor and5 placement.

Original table copying, arithmetic, placement and RNG execute in bounded private
memory. Sound loads/play and bank mirroring are explicit services. Heap is
zero initialized; no assumption is made that native caller stack locals are zero.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from adextract import extract
from adstartrek import bitmap_data
from spock_scan_oracle import SpockScanOracle,HASHES
from spock_ctor_oracle import SpockCtorOracle
from spock_sprite_oracle import BANKS

class SpockWalkCtorOracle(SpockCtorOracle):
 def __init__(self,source):
  SpockScanOracle.__init__(self,source,(1,4,5,8,13,15));self.execute_segments=[1,4,5,8]
  del self.traps[self.bases[5]+0x2286];del self.traps[self.bases[5]+0x2985]
  pointer=self.trap('constructor-load-sound');self.u.mem_write(0x9a000,struct.pack('<HH',0,0x9b00));self.u.mem_write(0x9b000,struct.pack('<HH',0,0x9c00))
  for offset in [8,16]:self.u.mem_write(0x9c000+offset,struct.pack('<HH',*pointer))
  _,resources=extract(Path(source)/'SPOCK.AD');images=bitmap_data(resources);self.dimensions={rid:list(max(items,key=lambda item:(item[2],item[0].type))[1].size)for rid,items in images.items()}
 def hook(self,u,address,size,extra):
  if self.traps.get(address)=='internal:3:0a96':
   a=self.args(5);w,h=self.dimensions[BANKS[a[0]-1000]+a[4]];self.set_rectangle(self.point(*a[2:4]),[0,0,w,h]);self.ret()
  else:super().hook(u,address,size,extra)
 def run(self,state):
  self.input=state;self.events=[];self.next_object=0xb0000;self.horta_frames=[]
  for segment,data in self.initial.items():self.u.mem_write(self.bases[segment],data)
  self.u.mem_write(0xe0000,bytes([state.get('stackByte',0)])*65536);self.u.mem_write(0xa0000,bytes(2048));self.u.mem_write(0x90000,bytes(1024));obj=0xa0000;p=self.bases[13];ds=self.bases[15]
  for off,value in {0x7a:state['current'],0x86:state['direction'],0x80:state['x'],0x82:state['y'],0x84:state['present'],0x88:state['asyncCapable'],0x70:state['marginX'],0x72:state['marginY'],0x58:0,0x5a:0x9000}.items():self.word(p+off,value)
  for i in range(8):self.word(p+i*4,1000+i)
  self.u.mem_write(p+0x7c,struct.pack('<I',state['deadline']));self.u.mem_write(ds+0x16fa,struct.pack('<4h',*state['viewport']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
  for r,v in [(self.reg.UC_X86_REG_DS,ds//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[8]//16),(self.reg.UC_X86_REG_IP,0x168)]:self.u.reg_write(r,v)
  self.u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,0,0xa000));self.u.emu_start(self.bases[8]+0x168,0xfffff,count=500000,timeout=1000000)
  if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original walk constructor execution/ABI limit')
  s=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0];d=lambda a:struct.unpack('<I',self.u.mem_read(a,4))[0]
  out=dict(seed=d(ds+0x14f2),x=s(p+0x80),y=s(p+0x82),direction=s(p+0x86),present=self.read(p+0x84),deadline=d(p+0x7c),walkSound=self.read(p+0x28),events=self.events,tableSha256=hashlib.sha256(self.u.mem_read(obj+0xc,1120)).hexdigest(),target=list(struct.unpack('<2h',self.u.mem_read(obj+4,4))))
  for off,key in [(8,'frame'),(10,'phase'),(0x46c,'pattern'),(0x470,'remaining'),(0x472,'carryQuoted'),(0x478,'quote'),(0x47a,'boundaryMargin')]:out[key]=s(obj+off)
  out['soundDeadline']=d(obj+0x474);return out

def fixture(source):
 o=SpockWalkCtorOracle(source);rows=[];base=dict(seed=1992,now=10000,deadline=7777,current=6,present=1,direction=1,x=320,y=120,viewport=[0,0,640,480],marginX=88,marginY=123,asyncCapable=1,soundAvailable=True)
 for seed in [0,1,2,42,1992,65535]:
  for current in [6,11]:
   for present in [0,1]:
    for direction in [-1,0,1]:
     for asyncCapable in [0,1]:
      for soundAvailable in [False,True]:
       state=base|dict(seed=seed,current=current,present=present,direction=direction,asyncCapable=asyncCapable,soundAvailable=soundAvailable);rows.append(dict(input=state,output=o.run(state)))
 for viewport in [[10,20,650,500],[-100,-50,540,430],[0,0,192,160]]:
  for seed in [0,42,1992]:
   for current in [6,11]:
    for direction in [-1,1]:
     state=base|dict(seed=seed,current=current,viewport=viewport,direction=direction,present=0);rows.append(dict(input=state,output=o.run(state)))
 for byte in [0x55,0xa5,0xff]:
  for current in [6,11]:
   state=base|dict(stackByte=byte,current=current,present=0);rows.append(dict(input=state,output=o.run(state)))
 return dict(sourceHashes=HASHES,routine='SPOCK8:0168 with original5:2286 placement',contracts=['Soundloading availability and playback are recordedservices','Original3276 bitmap bounds59x58 establish39pixelboundarymargin','Explicitzeroedheap, variedcallerstackbytes; no stack-zero assumption','Literal11discardedcoin/right-minus-right anddouble-currentX target retained'],rows=rows)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
