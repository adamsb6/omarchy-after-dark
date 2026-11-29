#!/usr/bin/env python3
"""Original Horta/Flower/Lyre masked-copy rectangles and visibility guards.

SPOCK4:0cab/1957 and base AD_MOD51:0c83 execute. Bitmap/viewport rectangles
are supplied; masked-copy calls are sinks, not native stretch/ROP pixel proof.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_nomad_oracle import SpockNomadOracle,HASHES
from background_validate_oracle import BackgroundOracle

class ActorPropOracle(SpockNomadOracle):
 def hook(self,u,address,size,extra):
  name=self.traps.get(address)
  if name and 'CopyPixelsMask' in name:
   a=self.args(12);rect=lambda i:self.rect(a[i]+16*a[i+1]);self.commands.append(dict(source=rect(6),mask=rect(8),rect=rect(10)));self.ret()
  else:super().hook(u,address,size,extra)
 def run(self,state):
  self.input=state;self.events=[];self.commands=[]
  for seg,data in self.initial.items():self.u.mem_write(self.bases[seg],data)
  self.u.mem_write(0xe0000,bytes(65536));self.u.mem_write(0xa0000,bytes(1024));self.u.mem_write(0xa0010,struct.pack('<HH',0,0xb000));self.u.mem_write(0xa001c,struct.pack('<HH',0,0xc000))
  for off,key in[(0x14,'imageRect'),(0x20,'maskRect'),(0x28,'rect')]:self.put_rect(0xa0000+off,state[key])
  self.word(0xa0066,state['frame']);self.u.mem_write(self.bases[15]+0x16fa,struct.pack('<4h',*state['viewport']));self.call(0xcab if state['kind']=='horta'else 0x1957,[0,0xa000,0,0xd000]);return self.commands

class BasePropOracle(BackgroundOracle):
 def hook(self,u,address,size,extra):
  if self.traps.get(address)=="('internal', 31, 2090)":
   a=self.args(12);rect=lambda i:self.rect(self.linear(a,i));self.commands.append(dict(source=rect(6),mask=rect(8),rect=rect(10)));self.ret()
  else:super().hook(u,address,size,extra)
 def run(self,state):
  self.commands=[];self.events=[];p=self.sprite_ptrs[0];self.u.mem_write(p,bytes(96));self.putptr(p+0x10,self.canvas);self.putptr(p+0x1c,self.canvas)
  for off,key in[(0x14,'imageRect'),(0x20,'maskRect'),(0x28,'rect')]:self.putrect(p+off,state[key])
  self.call(51,0xc83,[*self.pointer(p),*self.pointer(self.canvas)]);return self.commands

def fixture(source):
 actor=ActorPropOracle(source);base=BasePropOracle(Path(source)/'AD_MOD.DLL');rows=[]
 for kind in['horta','flower','lyre']:
  for viewport in[[0,0,640,480],[10,20,330,220],[-200,0,200,480]]:
   for rect in[[-100,208,0,256],[-99,208,1,256],[640,208,740,256],[639,208,739,256],[-50,208,50,256],[320,208,420,256],[0,-100,100,-52],[0,0,0,0]]:
    for image,mask in[([0,0,44,60],[0,0,44,60]),([2,3,20,34],[4,5,22,36])]:
     for frame in[-1,0,1,15,17]:
      state=dict(kind=kind,viewport=viewport,rect=rect,imageRect=image,maskRect=mask,frame=frame);rows.append(dict(input=state,commands=(base if kind=='lyre'else actor).run(state)))
 return dict(sourceHashes=HASHES,routines=['SPOCK4:0cab Horta strict horizontalviewport guard','SPOCK4:1957 Flower frame!=0','AD_MOD51:0c83 Lyre baseDraw'],contracts=['Source/mask/destination and viewport supplied; no bank/DIB loading or clip qualification','Actualcopy-call guard/rectangles only; native dynamic stretching/indexedROP composition separate'],rows=rows)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
