#!/usr/bin/env python3
"""Original flying-lyre path/timer/pass state, with explicit legacy stack input.

The original Start compares two uninitialized caller stack words before it
copies endpoint locals. Those are declared inputs here; native heap/stack
selector ordering is NOT inferred from private emulator addresses. Original4
and integer sine execute with declared Sprite movement, no host/Windows API.
"""
import argparse
import copy
import json
from pathlib import Path
import struct
from spock_nomad_oracle import SpockNomadOracle,HASHES
class SpockLyrePropOracle(SpockNomadOracle):
 def run(self,state):
  self.input=state;self.events=[];self.pen=[0,0,0]
  for s,data in self.initial.items():self.u.mem_write(self.bases[s],data)
  self.u.mem_write(0xe0000,bytes(65536));self.u.mem_write(0xa0000,bytes(1024));obj=0xa0000;ds=self.bases[15]
  self.u.mem_write(obj,struct.pack('<HH',0,0x9300));self.u.mem_write(obj+0x8a,struct.pack('<HH',0,0x9400));self.put_rect(obj+0x28,state['rect']);self.u.mem_write(ds+0x16fa,struct.pack('<4h',*state['viewport']))
  for p,v in[(0x91000,state['path']['start']),(0x91010,state['path']['end']),(0x91030,state['start']),(0x91040,state['target'])]:self.u.mem_write(p,struct.pack('<2h',*v))
  self.u.mem_write(0x91020,struct.pack('<4h',*state['viewport']));self.call(0x29d9,[0,0x9400,0,0x9100,0,0x9101,10,75,state['path']['waves'],0,0x9102])
  for off,key in [(0x62,'x'),(0x64,'y'),(0x88,'remaining'),(0x8e,'direction')]:self.word(obj+off,state[key])
  for off,key in[(0x66,'deadline'),(0x84,'index')]:self.u.mem_write(obj+off,struct.pack('<I',state[key]))
  self.u.mem_write(obj+0x90,struct.pack('<2h',*state['start']));self.u.mem_write(obj+0x94,struct.pack('<2h',*state['target']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
  if state['operation']=='start':
   self.word(0xeff00-6,state['stackWords'][0]);self.word(0xeff00-10,state['stackWords'][1]);self.call(0x10c2,[0,0xa000,0x30,0x9100,0x40,0x9100,state['passes']]);result=None
  elif state['operation']=='step':result=self.call(0x11c0,[0,0xa000])
  else:self.call(0x13af,[0,0xa000]);result=None
  s=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0];d=lambda a:struct.unpack('<I',self.u.mem_read(a,4))[0]
  out=dict(x=s(obj+0x62),y=s(obj+0x64),remaining=s(obj+0x88),direction=s(obj+0x8e),deadline=d(obj+0x66),index=d(obj+0x84),start=list(struct.unpack('<2h',self.u.mem_read(obj+0x90,4))),target=list(struct.unpack('<2h',self.u.mem_read(obj+0x94,4))),rect=self.rect(obj+0x28),seed=d(ds+0x14f2),path=dict(start=list(struct.unpack('<2h',self.u.mem_read(0x94004,4))),end=list(struct.unpack('<2h',self.u.mem_read(0x94008,4))),waves=s(0x9401c)//128,steps=d(0x94014)),events=self.events)
  if result is not None:out['result']=result
  return out

def fixture(source):
 o=SpockLyrePropOracle(source);rows=[];base=dict(seed=1992,now=10000,operation='start',path=dict(start=[-50,120],end=[690,200],waves=1),start=[-50,120],target=[314,205],x=0,y=0,remaining=1,direction=1,deadline=10000,index=0,rect=[0,0,26,55],viewport=[0,0,640,480],passes=3,stackWords=[-1,0])
 for seed in[0,1,42,1992,65535]:
  for passes in[1,2,3]:
   for words in[[-1,0],[1,0],[0,0],[-32768,32767],[32767,-32768]]:
    state=copy.deepcopy(base)|dict(seed=seed,passes=passes,stackWords=words);rows.append(dict(input=state,output=o.run(state)))
  for remaining in[0,1,2,3]:
   for direction in[-1,1]:
    for index in[0,74,75,76]:
     for now in[9999,10000,10001]:
      state=copy.deepcopy(base)|dict(operation='step',seed=seed,remaining=remaining,direction=direction,index=index,now=now);rows.append(dict(input=state,output=o.run(state)))
 for rect in[[0,0,26,55],[-25,-50,1,5],[100,200,127,256]]:
  state=copy.deepcopy(base)|dict(operation='hide',rect=rect);rows.append(dict(input=state,output=o.run(state)))
 trajectories=[]
 for seed in[0,42,1992]:
  for passes in[1,2,3]:
   for words in[[-1,0],[1,0]]:
    state=copy.deepcopy(base)|dict(seed=seed,passes=passes,stackWords=words,now=0,deadline=0);start=o.run(state);state=state|{k:v for k,v in start.items()if k!='events'}|dict(operation='step');initial=copy.deepcopy(state);callbacks=[]
    for i in range(2000):
     out=o.run(state);callbacks.append(out)
     if out['result']==1:break
     state=state|{k:v for k,v in out.items()if k not in ['result','events']}|dict(now=state['now']+20)
    else:raise RuntimeError('Original flying prop did not finish in callback budget')
    trajectories.append(dict(initial=initial,callbacks=callbacks))
 return dict(sourceHashes=HASHES,routines=['SPOCK4:10c2/11c0/13af','SPOCK4:29d9/2ac2,AD_MOD43 integer sine'],contracts=['Uninitialized caller comparison words are explicit Start inputs, not native allocator identity','Original path/arithmetic/timer/pass/RNG run inline; Sprite MoveTo is declared geometry','Source45ms timer sampled at supplied20ms callbacks; native idle cadence/raster excluded'],rows=rows,trajectories=trajectories)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
