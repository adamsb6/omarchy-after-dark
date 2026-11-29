#!/usr/bin/env python3
"""Bounded original Spock5:29d2 irregular cloud-mask geometry and RNG.

The original integer/x87 instructions execute with an explicitly initialized
x87 control word/tag. Canvas bounds are supplied and GDI lines/fills recorded;
this does not qualify native GDI endpoint rasterization or palette realization.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_nomad_oracle import SpockNomadOracle,HASHES

class SpockCloudOracle(SpockNomadOracle):
 def __init__(self,source,segments=(1,4,5,13,15)):
  super().__init__(source,segments);self.execute_segments=[1,4,5]
  for slot,name in [(0x4c,'cloud-bounds'),(0x44,'cloud-begin'),(0x48,'cloud-end'),(0x58,'cloud-line')]:self.u.mem_write(0xb1000+slot,struct.pack('<HH',*self.trap(name)))
 def hook(self,u,address,size,extra):
  name=self.traps.get(address);args=self.args;p=lambda a:a[0]+a[1]*16
  if name=='cloud-bounds':self.put_rect(p(args(4)[2:4]),self.input['canvasBounds']);self.ret()
  elif name in ['cloud-begin','cloud-end']:self.events.append([name[6:]]);self.ret()
  elif name=='set-pen-color':self.pen=list(struct.unpack('<3H',self.u.mem_read(p(args(4)[2:4]),6)));self.events.append(['color',self.pen]);self.ret()
  elif name=='cloud-line':
   a=args(6);self.events.append(['line',list(struct.unpack('<2h',self.u.mem_read(p(a[2:4]),4))),list(struct.unpack('<2h',self.u.mem_read(p(a[4:6]),4)))]);self.ret()
  else:super().hook(u,address,size,extra)
 def run(self,state):
  self.input=state;self.events=[];self.pen=[0,0,0]
  for s,data in self.initial.items():self.u.mem_write(self.bases[s],data)
  self.u.mem_write(0xe0000,bytes(65536));ds=self.bases[15];self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']));self.put_rect(0x91000,state['bounds'])
  self.u.reg_write(self.reg.UC_X86_REG_FPCW,0x037f);self.u.reg_write(self.reg.UC_X86_REG_FPTAG,0xffff)
  self.call(0x29d2,[0,0x9100,0,0xb000],5)
  return dict(seed=struct.unpack('<I',self.u.mem_read(ds+0x14f2,4))[0],events=self.events)

def fixture(source):
 o=SpockCloudOracle(source);rows=[]
 for seed in [0,1,42,1992,65535,0x12345678]:
  for bounds,canvas in [([0,0,40,40],[0,0,40,40]),([0,0,130,130],[0,0,130,130]),([10,20,50,60],[0,0,80,80]),([0,0,39,25],[0,0,39,25]),([-10,-20,30,60],[-10,-20,30,60]),([0,0,1,1],[0,0,1,1]),([0,0,2,2],[0,0,2,2]),([0,0,0,0],[0,0,0,0])]:
   state=dict(seed=seed,bounds=bounds,canvasBounds=canvas);rows.append(dict(input=state,output=o.run(state)))
 return dict(sourceHashes=HASHES,routine='SPOCK5:29d2; original1 arithmetic/sqrt/conversion',x87=dict(controlWord=895,tagWord=65535),contracts=['Supplied logical canvas bounds; original nonzero-origin arithmetic preserved','GDI pen/fill/Line requests recorded; native endpoint and pixel clipping excluded'],rows=rows)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
