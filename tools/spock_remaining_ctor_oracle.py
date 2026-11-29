#!/usr/bin/env python3
"""Original communicator/drop constructors, including nested Scan/Flower/Poof.

Original placement, mirrors, table copies, sounds, RNG and cloud arithmetic run.
Sprite/background/bitmap and XDissolve are declared construction services, with
no native GDI/palette or fullscene scheduling claim.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_effects_oracle import SpockEffectsOracle,HASHES
from spock_nomad_graph_oracle import SCAN_WORDS,SCAN_DWORDS

class SpockRemainingCtorOracle(SpockEffectsOracle):
 def __init__(self,source):
  super().__init__(source,(1,4,5,7,13,15));self.execute_segments=[1,4,5,7]
  for off in [0x2286,0x2985]:self.traps.pop(self.bases[5]+off,None)
  self.traps[self.bases[4]]='clear-figure'
  self.u.mem_write(0x9a000,struct.pack('<HH',0,0x9b00));self.u.mem_write(0x9b000,struct.pack('<HH',0,0x9c00))
  for off in [8,16]:self.u.mem_write(0x9c000+off,struct.pack('<HH',*self.trap('constructor-load-sound')))
 def hook(self,u,address,size,extra):
  for seg,off,name in [(7,0,'construct-scan'),(4,0x140a,'construct-flower'),(4,0x1a16,'construct-poof')]:
   if address==self.bases[seg]+off:self.events.append([name])
  name=self.traps.get(address)
  if name and '@XObject@0$bnew$qui' in name:
   size=self.args(1)[0];p=self.next_object;self.next_object+=(size+15)//16*16;self.u.mem_write(p,bytes(size));self.ret(p//16<<16)
  elif name=='constructor-load-sound':
   a=self.args(4);cue=a[2]+a[3];self.events.append(['load-sound',cue]);self.ret(cue if self.input['soundAvailable']else 0)
  elif name=='internal:3:0b0b':self.events.append(['mirror-bank',self.args(2)[0]-1000]);self.ret()
  elif name=='clear-figure':self.events.append(['clear']);self.ret()
  elif name=='pose':self.events.append(['pose',*self.args(2)]);self.ret()
  else:super().hook(u,address,size,extra)
 def run(self,state):
  self.reset(state);self.next_object=0xa8000;p=self.bases[13];ds=self.bases[15];obj=0xa0000
  for off,key in [(0x7a,'current'),(0x84,'present'),(0x88,'asyncCapable'),(0x70,'marginX'),(0x72,'marginY')]:self.word(p+off,state[key])
  self.u.mem_write(p+0x58,struct.pack('<HH',0,0x9000));self.u.mem_write(ds+0x16fa,struct.pack('<4h',*state['viewport4']))
  for i in range(7):self.word(p+i*4,1000+i)
  self.word(p+0x34,0);self.word(p+0x38,0)
  offset=0xa29 if state['current']==5 else 0x24fc;self.call(offset,[0,0xa000],7)
  s=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0];d=lambda a:struct.unpack('<I',self.u.mem_read(a,4))[0]
  out=dict(x=s(p+0x80),y=s(p+0x82),facing=s(p+0x86),present=s(p+0x84),deadline=d(p+0x7c),seed=d(ds+0x14f2),phase=s(obj+6),frame=s(obj+4),scanSound=self.read(p+0x28),quoteSound=self.read(p+0x2c),events=self.events)
  if state['current']==8:
   child=self.read(obj+0x2ae)+16*self.read(obj+0x2b0);flower=self.read(obj+0x2b2)+16*self.read(obj+0x2b4);poof=self.read(obj+0x2b6)+16*self.read(obj+0x2b8)
   out.update(dropSound=self.read(p+0x34),replySound=self.read(p+0x38),scanActive=s(obj+0x2be),scanDeadline=d(obj+0x2c0),replyDeadline=d(obj+0x2ba))
   out['scan']={key:s(child+off)for off,key in SCAN_WORDS.items()}|{key:d(child+off)for off,key in SCAN_DWORDS.items()}
   out['flower']=dict(frame=s(flower+0x66),growing=s(flower+0x76),deadline=d(flower+0x68),bounds=self.rect(flower+0x6c))
   out['poof']=dict(frame=s(poof+0x9e),symbols=s(poof+0xa0),rect=self.rect(poof+0x28),rects=[self.rect(poof+0xb4+i*8)for i in range(15)])
  return out

def fixture(source):
 o=SpockRemainingCtorOracle(source);rows=[]
 for current in [5,8]:
  for seed in [0,1,42,1992,65535]:
   for present in [0,1]:
    for facing in [-1,0,1]:
     for asyncCapable in [0,1]:
      for soundAvailable in [False,True]:
       state=dict(current=current,seed=seed,now=10000,x=320,y=120,facing=facing,present=present,asyncCapable=asyncCapable,soundAvailable=soundAvailable,marginX=88,marginY=123,depth=8,viewport=[640,480],viewport4=[0,0,640,480],canvasBounds=[0,0,40,40],size=[44,60]);rows.append(dict(input=state,output=o.run(state)))
 return dict(sourceHashes=HASHES,contracts=['Original7:0a29/24fc plus nested7:0000/0a18,4:140a/1a16 and5:29d2 execute inline','Original5 placement/mirror, source tables/sounds/shared RNG; zeroed object heap','Bitmap bounds44x60; Sprite/Background/XDissolve/GDI requests are services, not native pixels or cadence'],rows=rows)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
