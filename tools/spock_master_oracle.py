#!/usr/bin/env python3
"""Execute original Spock5:0ec3 master dispatch/transport scheduling.

Actor updates/selection and XDissolve Time return explicit supplied results;
transport completion runs actual5 code. This proves wrapper order and guards,
not whole-module scheduling, native raster or actor/RNG integration.
"""
import sys,struct,json
from pathlib import Path
from spock_transport_oracle import SpockTransportOracle,HASHES
class SpockMasterOracle(SpockTransportOracle):
 entry=0xec3
 def __init__(self,source):
  super().__init__(source);self.traps[self.bases[5]+0x1202]='master-choose'
 def prepare_extra(self,state):
  self.word(self.bases[13]+0x7a,state['current']);self.u.mem_write(0x97108,struct.pack('<HH',*self.trap('master-dissolve')))
 def hook(self,u,address,size,extra):
  name=self.traps.get(address)
  if name=='master-dissolve':self.events.append(['dissolve-step']);self.ret(self.input['dissolveResult'])
  elif name=='master-choose':
   self.events.append(['choose']);self.word(self.bases[13]+0x8c,self.input['chooseBlocked']);self.word(self.bases[13]+0x8e,self.input['chooseDrawingBlocked']);self.ret(self.input['actorResult'])
  elif name and name.startswith('internal:') and int(name.split(':')[1]) in [7,8]:self.events.append(['actor',':'.join(name.split(':')[1:])]);self.ret(self.input['actorResult'])
  elif name=='_EmptyXRect':
   rect=self.rectangle(self.lin(self.args(2)));self.ret(int(rect[0]>=rect[2]or rect[1]>=rect[3]))
  else:super().hook(u,address,size,extra)
 def run(self,state):
  out=super().run(state);out['soundEnabled']=self.read(self.bases[13]+0x8a);return out

def fixture(source):
 o=SpockMasterOracle(source);rows=[]
 base=dict(operation='tick',now=10000,bounds=[280,108,363,251],origin=[3,7],savedRect=[0,0,128,160],present=1,asyncCapable=1,soundEnabled=0,blocked=0,drawingBlocked=0,transportSound=1002,soundPending=0,deadline=123,drawingDeadline=10000,transportRect=[280,108,363,251],suppress=1,spriteRect=[0,0,1,1],banks=[0,2,0,3,4,5,6,-1,-1,7],current=0,dissolveResult=1,actorResult=1,chooseBlocked=0,chooseDrawingBlocked=0)
 for current in range(15):
  for blocked,drawingBlocked in [(0,0),(1,0),(0,1),(1,1)]:
   for now in [9999,10000,10001,0xffffffff]:
    for dissolveResult in [0,1,2]:
     for actorResult in [0,1]:
      s=base|dict(current=current,blocked=blocked,drawingBlocked=drawingBlocked,now=now,dissolveResult=dissolveResult,actorResult=actorResult);rows.append(dict(input=s,output=o.run(s)))
 for current in [0,6,9,13]:
  for bounds in [[0,0,0,0],[5,7,5,8],[10,20,9,21],[-2,-3,10,20]]:
   for asyncCapable in [0,1]:
    for transportSound in [0,1002]:
     for soundPending in [0,1]:
      s=base|dict(current=current,bounds=bounds,asyncCapable=asyncCapable,transportSound=transportSound,soundPending=soundPending,drawingBlocked=1,now=10001,dissolveResult=2);rows.append(dict(input=s,output=o.run(s)))
 for blocked,drawingBlocked in [(0,0),(1,0),(0,1),(1,1)]:
  s=base|dict(current=13,chooseBlocked=blocked,chooseDrawingBlocked=drawingBlocked);rows.append(dict(input=s,output=o.run(s)))
 return dict(sourceHashes=HASHES,routine='SPOCK5:0ec3 with actual5:1c69/1eac completion',contracts=['Actor dispatch and selection are explicit callbacks; no actor-state or shared-RNG proof implied','XDissolve Time returns supplied0/1/2; setup/raster qualified separately','Strict unsigned now>drawingDeadline and source30ms increment preserved','Geometry, background validation and audio remain named contracts'],rows=rows)

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
