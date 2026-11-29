#!/usr/bin/env python3
"""Original plain Scan and nested growing flower, constructed and run inline.

Original7/4/5 controllers and their shared RNG execute. Sprite, transport,
sound and drawing services are explicit; this is not native pixel/cadence proof.
"""
import argparse
import copy
import json
from pathlib import Path
import struct
from admission import sound_lengths
from spock_remaining_ctor_oracle import SpockRemainingCtorOracle,HASHES
from spock_nomad_graph_oracle import SCAN_WORDS,SCAN_DWORDS

class SpockScanFlowerOracle(SpockRemainingCtorOracle):
 def __init__(self,source):
  super().__init__(source);self.lengths=sound_lengths(Path(source)/'ST_SND.DLL')['milliseconds'];self.running=False
  self.traps[self.bases[5]+0x24a4]='scan-table'
 def hook(self,u,address,size,extra):
  if address==self.bases[7]:return # Top-level constructor, not a nested request.
  if self.running and address==self.bases[4]+0x1801:self.events.append(['prop-step'])
  if self.running and address==self.bases[4]+0x19fd:self.events.append(['prop-release'])
  name=self.traps.get(address)
  if name=='scan-table':self.events.append(['table','scan',*self.args(9)[6:9]]);self.ret()
  elif name=='transport':self.events.append(['transport']);self.word(self.bases[13]+0x84,1);self.ret()
  elif name and 'GetSoundLength' in name:self.ret(self.lengths.get(str(self.args(2)[0]),0))
  elif name and 'Play$' in name:self.events.append(['play',self.args(4)[2]]);self.ret()
  elif name and 'Stop$qv' in name:self.events.append(['stop']);self.ret()
  else:super().hook(u,address,size,extra)
 def create(self,state):
  self.running=False;self.reset(state);self.next_object=0xa8000;p=self.bases[13];ds=self.bases[15]
  for off,key in[(0x7a,'current'),(0x84,'present'),(0x88,'asyncCapable'),(0x70,'marginX'),(0x72,'marginY')]:self.word(p+off,state[key])
  self.u.mem_write(p+0x58,struct.pack('<HH',0,0x9000));self.u.mem_write(ds+0x16fa,struct.pack('<4h',*state['viewport4']))
  for i in range(7):self.word(p+i*4,1000+i)
  self.call(0,[0,0xa000],7);self.running=True;return self.output()
 def output(self,result=None):
  p=self.bases[13];ds=self.bases[15];obj=0xa0000;s=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0];d=lambda a:struct.unpack('<I',self.u.mem_read(a,4))[0]
  out={key:s(obj+off)for off,key in SCAN_WORDS.items()}|{key:d(obj+off)for off,key in SCAN_DWORDS.items()}
  out.update(seed=d(ds+0x14f2),x=s(p+0x80),y=s(p+0x82),facing=s(p+0x86),present=s(p+0x84),current=s(p+0x7a),deadline=d(p+0x7c),scanSound=self.read(p+0x28),quoteSound=self.read(p+0x2c),events=copy.deepcopy(self.events))
  ptr=self.read(obj+0x1a0)+16*self.read(obj+0x1a2)
  if ptr:out['flower']=dict(frame=s(ptr+0x66),growing=s(ptr+0x76),deadline=d(ptr+0x68),bounds=self.rect(ptr+0x6c))
  if result is not None:out['result']=result
  return out
 def step(self,now):
  self.input=self.input|dict(now=now);self.events=[];return self.output(self.call(0x454,[0,0xa000],7))

def fixture(source):
 o=SpockScanFlowerOracle(source);constructors=[];profiles=[]
 base=dict(current=2,now=0,x=320,y=120,facing=-1,present=1,asyncCapable=1,soundAvailable=True,marginX=88,marginY=123,depth=8,viewport=[640,480],viewport4=[0,0,640,480],canvasBounds=[0,0,40,40],size=[44,60])
 seeds=[]
 for seed in range(32):
  state=base|dict(seed=seed);out=o.create(state);constructors.append(dict(input=state,output=out))
  if out['propActive']:seeds.append(seed)
 for seed in seeds[:3]:
  for asyncCapable in[0,1]:
   state=base|dict(seed=seed,asyncCapable=asyncCapable);created=o.create(state);steps=[]
   for i in range(8000):
    now=i*25;out=o.step(now);steps.append(dict(now=now,output=out))
    if out['current']==13:break
   else:raise RuntimeError('Original Scan+Flower did not finish in declared callback budget')
   profiles.append(dict(input=state,constructor=created,steps=steps))
 if len(profiles)!=6:raise RuntimeError('Expected three source-selected flower seeds')
 return dict(sourceHashes=HASHES,contracts=['OriginalScan7:0000/0454 +Flower4:140a/1801/19fd run inline, sharing RNG and real readiness','OriginalPCM integer lengths, declared sound/transport/Sprite/drawing contracts','Supplied25ms callbacks; no native host cadence, fullscene dirty/raster/audio proof'],constructors=constructors,profiles=profiles)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
