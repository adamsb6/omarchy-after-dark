#!/usr/bin/env python3
"""Original Spock figure Draw4:012e ordered masked copies and tricorder fixes.

Actual source instructions choose/offset/omit parts. Original bitmap dimensions
are supplied by the hash-qualified resource service. CopyPixelsMask is a sink;
this does not qualify native palette/indexed composition or sampling pixels.
"""
import argparse
import copy
import json
from pathlib import Path
import struct
from spock_sprite_oracle import SpockSpriteOracle,TABLES,HASHES

class SpockFigureDrawOracle(SpockSpriteOracle):
 def hook(self,u,address,size,extra):
  name=self.traps.get(address)
  if name=='internal:3:0a96':
   a=self.args(5);self.lastBank=a[0]-1000;self.lastFrame=a[4];super().hook(u,address,size,extra)
  elif name in['internal:3:0a6e','internal:3:0a82']:
   a=self.args(2);p=(0xb0000 if name.endswith('a6e')else 0xc0000)+(a[0]-1000)*0x100;self.ret(p//16<<16)
  elif name and 'CopyPixelsMask' in name:
   a=self.args(12);rect=lambda i:self.rectangle(a[i]+16*a[i+1]);self.commands.append(dict(slot=u.reg_read(self.reg.UC_X86_REG_DI),bank=self.lastBank,frame=self.lastFrame,source=rect(6),mask=rect(8),rect=rect(10)));self.ret()
  else:super().hook(u,address,size,extra)
 def draw(self,state,suppress=0):
  self.prepare(state);self.commands=[];self.word(0x900da,suppress);self.call(4,0x12e,[0,0x9000,0,0xd000]);return copy.deepcopy(self.commands)

def fixture(source):
 o=SpockFigureDrawOracle(source);rows=[];base=dict(x=320,y=120,direction=0,banks=[-1]*10,images=[0]*10,rects=[[0,0,0,0]for _ in range(10)])
 def record(state,suppress=0):rows.append(dict(input=copy.deepcopy(state),suppress=suppress,commands=o.draw(state,suppress)))
 for direction in[-1,0,1]:
  for selector in range(13):
   for mirror in[0,1]:
    o.prepare(copy.deepcopy(base)|dict(direction=direction));pose=o.step(dict(kind='pose',selector=selector,mirror=mirror));record(copy.deepcopy(base)|pose|dict(direction=direction));record(copy.deepcopy(base)|pose|dict(direction=direction),1)
 for name,(_,_,_,parts,frames)in TABLES.items():
  for direction in[-1,0,1]:
   for resolve in[0,1]:
    for initialPose in[0,8]:
     o.prepare(copy.deepcopy(base)|dict(direction=direction));state=o.step(dict(kind='pose',selector=initialPose,mirror=0))
     for column in range(frames):
      # Rebuild from the previous state because draw() resets its memory.
      o.prepare(copy.deepcopy(base)|state|dict(direction=direction))
      for slot in range(parts):state=o.step(dict(kind='table',table=name,column=column,slot=slot,resolve=resolve))
      record(copy.deepcopy(base)|state|dict(direction=direction))
 for direction in[-1,1]:
  for body in range(7):
   for bend in[-1,0,1,2,3]:
    for x in[100,32760]:
     state=copy.deepcopy(base)|dict(direction=direction);state['banks'][1]=3;state['images'][1]=body;state['banks'][9]=7;state['images'][9]=0;state['rects'][1]=[10,20,30,40];state['rects'][9]=[x,200,x+5,210]
     if bend>=0:state['banks'][0]=2;state['images'][0]=bend;state['rects'][0]=[20,30,40,50]
     record(state)
 return dict(sourceHashes=HASHES,routine='SPOCK4:012e, all10 part slots, suppressDA, facing1 bank7/frame0 body-dependent draw-only corrections',contracts=['Original source Draw executes; bank GetRect supplies originalintrinsic bounds; maskedcopies recorded','Stored figure geometry is input, not altered by draw-only offset/skip rules','No native palette/composite/resampling or complete scene pixel claim'],rows=rows)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
