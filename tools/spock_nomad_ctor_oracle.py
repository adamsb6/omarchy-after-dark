#!/usr/bin/env python3
"""Actual Nomad encounter and prop construction, including nested Scan/path.

Original7/4/5 instructions execute with original intrinsic DIB bounds supplied.
Bitmap preparation, Sprite/Background initialization and sound loading remain
services; this does not infer native pixels or allocator/dirty callback order.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_remaining_ctor_oracle import HASHES
from spock_remaining_ctor_oracle import SpockRemainingCtorOracle
from spock_nomad_graph_oracle import SCAN_WORDS,SCAN_DWORDS,PROP_WORDS
class SpockNomadCtorOracle(SpockRemainingCtorOracle):
 def hook(self,u,address,size,extra):
  if address==self.bases[4]+0x2d5b:self.events.append(['construct-nomad'])
  if address==self.bases[4]+0x323e:
   a=self.args(6);point=lambda a:list(struct.unpack('<2h',u.mem_read(a[0]+16*a[1],4)));self.events.append(['nomad-path',point(a[2:4]),point(a[4:6])])
  n=self.traps.get(address)
  if n=='internal:3:0166':
   a=self.args(11);self.put_rect(self.pointer(a[9:11]),[0,0,*self.originalSize]);self.ret()
  elif n=='internal:3:0372':
   a=self.args(11);self.bankSize=[self.originalSize[0]-2*a[9],self.originalSize[1]-2*a[10]];self.ret()
  elif n=='internal:3:0a96':self.put_rect(self.pointer(self.args(5)[2:4]),[0,0,*self.bankSize]);self.ret()
  elif n and 'Background@0AddSprite' in n:
   a=self.args(8);r=self.rect(self.pointer(a[6:8]));self.put_rect(self.pointer(a[2:4])+0x28,r);self.events.append(['add-nomad',r]);self.ret()
  else:super().hook(u,address,size,extra)
 def run(self,state):
  self.reset(state);self.next_object=0xa8000;self.originalSize=[27,115]if state['depth']<4 else[54,208];self.bankSize=self.originalSize[:];p=self.bases[13];ds=self.bases[15];obj=0xa0000
  for off,key in [(0x7a,'current'),(0x84,'present'),(0x88,'asyncCapable'),(0x70,'marginX'),(0x72,'marginY')]:self.word(p+off,state[key])
  self.u.mem_write(p+0x58,struct.pack('<HH',0,0x9000));self.u.mem_write(ds+0x16fa,struct.pack('<4h',*state['viewport4']))
  for i in range(7):self.word(p+i*4,1000+i)
  self.call(0x2f44,[0,0xa000],7)
  s=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0];d=lambda a:struct.unpack('<I',self.u.mem_read(a,4))[0]
  out=dict(seed=d(ds+0x14f2),x=s(p+0x80),y=s(p+0x82),facing=s(p+0x86),present=s(p+0x84),deadline=d(p+0x7c),current=s(p+0x7a),scanSound=self.read(p+0x28),quoteSound=self.read(p+0x2c),nomadSound=self.read(p+0x3c),events=self.events)
  child=self.read(obj+6)+16*self.read(obj+8);prop=self.read(obj+10)+16*self.read(obj+12);path=self.read(prop+0x6c)+16*self.read(prop+0x6e)
  out.update(phase=s(obj+4),arrive=s(obj+0x12),plays=s(obj+0x18),spinDeadline=d(obj+0xe),quoteDeadline=d(obj+0x14))
  out['scan']={key:s(child+off)for off,key in SCAN_WORDS.items()}|{key:d(child+off)for off,key in SCAN_DWORDS.items()}
  out['prop']={key:s(prop+off)for off,key in PROP_WORDS.items()}|dict(colorDeadline=d(prop+0x7e),colors=[list(struct.unpack('<3H',self.u.mem_read(prop+0x82+i*6,6)))for i in range(5)],rect=self.rect(prop+0x28),start=list(struct.unpack('<2h',self.u.mem_read(path+4,4))),end=list(struct.unpack('<2h',self.u.mem_read(path+8,4))),path=dict(start=list(struct.unpack('<2h',self.u.mem_read(path+4,4))),end=list(struct.unpack('<2h',self.u.mem_read(path+8,4))),waves=s(path+0x1c)//128,steps=d(path+0x14)))
  return out

def fixture(source):
 o=SpockNomadCtorOracle(source);rows=[]
 for seed in [0,1,42,1992,65535]:
  for present in[0,1]:
   for facing in[-1,0,1]:
    for asyncCapable in[0,1]:
     for soundAvailable in[False,True]:
      for depth in[1,4,8]:
       state=dict(current=12,seed=seed,now=10000,x=320,y=120,facing=facing,present=present,asyncCapable=asyncCapable,soundAvailable=soundAvailable,marginX=88,marginY=123,depth=depth,viewport=[640,480],viewport4=[0,0,640,480],canvasBounds=[0,0,40,40],size=[44,60]);rows.append(dict(input=state,output=o.run(state)))
 return dict(sourceHashes=HASHES,contracts=['Original7:2f44 +7:0000 Scan +4:2d5b Nomad +4:323e/29d9 path run inline','Depth>=4 intrinsic3006 bounds54x208 with quarter-insets ->28x104; depth<4 intrinsic3310 is27x115, no insets','Zeroed heap and source random stream; bitmap/Sprite/Background/sound are explicit services','No native pixels, allocator addresses or complete scene scheduling claim'],rows=rows)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
