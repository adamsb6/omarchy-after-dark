#!/usr/bin/env python3
"""Original Spock selector transport guard and CapsLock cursor branch.

Actual5 selector and placement execute. Key toggle, environment rectangle,
cursor, constructor/sound/transport/drawing services are explicit inputs, not
native host events. Normal-selection history/RNG remain in the same source.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_director_oracle import SpockDirectorOracle,HASHES

class SpockInteractiveOracle(SpockDirectorOracle):
 def __init__(self,source):
  super().__init__(source);self.traps.pop(self.bases[5]+0x2286,None)
  self.u.mem_write(0xd0000,struct.pack('<HH',0,0xd010))
  for off,name in[(0x44,'interactive-begin'),(0x48,'interactive-end')]:self.u.mem_write(0xd0100+off,struct.pack('<HH',*self.trap(name)))
 def hook(self,u,address,size,extra):
  if address==self.bases[5]+0x1203:
   p=self.bases[13];self.word(p+0x8e,self.input['drawingBlocked']);self.word(p+0x80,self.input['x']);self.word(p+0x82,self.input['y']);self.word(p+0x70,self.input['marginX']);self.word(p+0x72,self.input['marginY']);self.u.mem_write(self.bases[15]+0x16fa,struct.pack('<4h',*self.input['viewport']));self.u.mem_write(self.bases[15]+0x170a,struct.pack('<HH',0,0xd000))
  name=self.traps.get(address)
  if name=='internal:2:0650':self.ret(int(self.input['interactive']))
  elif name=='internal:2:06bc':
   r=self.input['environmentRect'];self.ret(int(r[0]!=r[2]and r[1]!=r[3]))
  elif name=='internal:2:066e':
   a=self.args(2);self.u.mem_write(a[0]+16*a[1],struct.pack('<2h',*self.input['cursor']));self.ret()
  elif name in['interactive-begin','interactive-end']:self.events.append([name[12:],'screen']);self.ret()
  elif name=='bounds':
   a=self.args(2);self.events.append(['look',*struct.unpack('<2h',self.u.mem_read(a[0]+16*a[1],4))]);self.ret()
  elif name=='pose':self.events.append(['pose',*self.args(2)]);self.ret()
  elif name=='transport':self.events.append(['transport']);self.word(self.bases[13]+0x84,1);self.ret()
  else:super().hook(u,address,size,extra)
 def run(self,state):
  out=super().run(state);p=self.bases[13];s=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0]
  out.update(x=s(p+0x80),y=s(p+0x82),present=s(p+0x84),blocked=s(p+0x8c),drawingBlocked=s(p+0x8e));return out

def fixture(source):
 o=SpockInteractiveOracle(source);rows=[]
 base=dict(previous=13,current=13,history=[-2]*20,seed=1992,now=10000,deadline=10000,x=320,y=120,facing=-1,present=1,blocked=0,drawingBlocked=0,interactive=True,environmentRect=[0,0,640,480],viewport=[0,0,640,480],cursor=[400,200],marginX=88,marginY=123,phaserPositionReady=False)
 for seed in[0,42,1992]:
  for present in[0,1]:
   for facing in[-1,0,1]:
    for blocked,drawing in[(0,0),(1,0),(0,1),(1,1)]:
     for now in[9999,10000,10001]:
      for environment in[[0,0,640,480],[0,0,0,480],[0,0,640,0],[640,480,0,0]]:
       state=base|dict(seed=seed,present=present,facing=facing,blocked=blocked,drawingBlocked=drawing,now=now,environmentRect=environment);rows.append(dict(input=state,output=o.run(state)))
 for cursor in[[-100,-50],[0,0],[320,120],[640,480],[900,700]]:
  state=base|dict(cursor=cursor);rows.append(dict(input=state,output=o.run(state)))
 for seed in[0,42,1992]:
  state=base|dict(interactive=False,seed=seed);rows.append(dict(input=state,output=o.run(state)))
 return dict(sourceHashes=HASHES,routine='SPOCK5:1203 selector,2:0650 key-toggle/06bc nonzero dimensions/066e cursor contracts',contracts=['Original5 selector/placement executes; key/environment/cursor and constructor/graphics/transport services declared','blocked OR drawingBlocked preventscleanup/RNG/construction; cursorbranch leaveshistory/current/previous unchanged','No native key-event or fullscene raster/transport qualification'],rows=rows)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
