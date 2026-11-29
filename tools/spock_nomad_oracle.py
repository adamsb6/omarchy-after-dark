#!/usr/bin/env python3
"""Original Spock Nomad path/spin/drawing clocks and growing-prop geometry.

Only bounded original arithmetic runs. Sprite positioning and graphics state
are explicit recorded contracts; palette realization and GDI pixels are not
qualified. Original code/media is read-only, no host or guest APIs execute.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_path_oracle import SpockPathOracle,HASHES

class SpockNomadOracle(SpockPathOracle):
 def __init__(self,source,segments=(1,4,5,13,15)):
  super().__init__(source,segments)
  self.u.mem_write(0x93004,struct.pack('<HH',*self.trap('move-sprite')))
  for slot,name in [(0x18,'set-pen-color'),(0x20,'set-pen-mode'),(0x60,'fill-rect')]:self.u.mem_write(0xb1000+slot,struct.pack('<HH',*self.trap(name)))
  self.u.mem_write(0xb0000,struct.pack('<HH',0,0xb100));self.u.mem_write(0xb2000,bytes(6))
 def rect(self,p):return list(struct.unpack('<4h',self.u.mem_read(p,8)))
 def put_rect(self,p,r):self.u.mem_write(p,struct.pack('<4h',*r))
 def hook(self,u,address,size,extra):
  name=self.traps.get(address);args=self.args;p=lambda a:a[0]+a[1]*16;word=lambda n:(n+32768)%65536-32768
  if name=='_ZeroBaseXRect':
   q=p(args(2));l,t,r,b=self.rect(q);self.put_rect(q,[0,0,word(r-l),word(b-t)]);self.ret()
  elif name=='_OffsetXRect':
   a=args(4);q=p(a);x,y=map(word,a[2:4]);self.put_rect(q,[word(v+(x if i%2==0 else y))for i,v in enumerate(self.rect(q))]);self.ret()
  elif name=='_SetXRect':
   a=args(6);self.put_rect(p(a),list(map(word,a[2:6])));self.ret()
  elif name=='move-sprite':
   a=args(4);r=self.rect(p(a[2:4]));self.put_rect(p(a)+0x28,r);self.events.append(['move',r]);self.ret()
  elif name and 'CopyPixelsMask' in name:self.events.append(['copy-body']);self.ret()
  elif name and 'GetDepth' in name:self.ret(self.input['depth'])
  elif name and 'GetPenColor' in name:self.ret(0xb2000000)
  elif name and 'GetPenMode' in name:self.ret(0)
  elif name=='set-pen-color':self.pen=list(struct.unpack('<3H',self.u.mem_read(p(args(4)[2:4]),6)));self.ret()
  elif name=='set-pen-mode':self.events.append(['pen-mode',args(3)[2]]);self.ret()
  elif name=='fill-rect':self.events.append(['fill',self.rect(p(args(4)[2:4])),self.pen]);self.ret()
  else:super().hook(u,address,size,extra)
 def run(self,state):
  self.input=state;self.events=[];self.pen=[0,0,0]
  for s,data in self.initial.items():self.u.mem_write(self.bases[s],data)
  self.u.mem_write(0xe0000,bytes(65536));self.u.mem_write(0xa0000,bytes(1024));obj=0xa0000;ds=self.bases[15]
  self.u.mem_write(obj,struct.pack('<HH',0,0x9300));self.u.mem_write(obj+0x6c,struct.pack('<HH',0,0x9400));self.put_rect(obj+0x28,state['rect']);self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
  self.u.mem_write(ds+0x16fa,struct.pack('<4h',0,0,640,480));self.u.mem_write(0x91000,struct.pack('<2h',*state['start']));self.u.mem_write(0x91010,struct.pack('<2h',*state['end']))
  if state['operation']in ['start','step']:
   self.call(0x323e,[0,0xa000,0,0x9100,0,0x9101])
  for off,key in [(0x62,'x'),(0x64,'y'),(0x66,'index'),(0x72,'dx'),(0x74,'dy'),(0x76,'offsetX'),(0x78,'offsetY'),(0x7a,'anchorX'),(0x7c,'anchorY')]:self.word(obj+off,state[key])
  self.u.mem_write(obj+0x7e,struct.pack('<I',state['colorDeadline']));self.u.mem_write(obj+0x82,struct.pack('<15H',*[v for color in state['colors']for v in color]))
  op=state['operation']
  if op=='start':result=self.call(0x323e,[0,0xa000,0,0x9100,0,0x9101])
  elif op=='step':result=self.call(0x3276,[0,0xa000,state['mode']])
  elif op=='spin':result=self.call(0x3343,[0,0xa000])
  elif op=='draw':result=self.call(0x344c,[0,0xa000,0,0xb000])
  elif op=='flower':
   self.word(obj+0x66,state['frame']);self.u.mem_write(obj+0x68,struct.pack('<I',state['deadline']));self.put_rect(obj+0x6c,state['bounds']);self.word(obj+0x76,state['growing']);result=self.call(0x1801,[0,0xa000])
  else:raise ValueError(op)
  s=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0];d=lambda a:struct.unpack('<I',self.u.mem_read(a,4))[0]
  if op=='flower':return dict(result=result,frame=s(obj+0x66),deadline=d(obj+0x68),rect=self.rect(obj+0x28),seed=d(ds+0x14f2),events=self.events)
  out=dict(index=s(obj+0x66),x=s(obj+0x62),y=s(obj+0x64),dx=s(obj+0x72),dy=s(obj+0x74),offsetX=s(obj+0x76),offsetY=s(obj+0x78),anchorX=s(obj+0x7a),anchorY=s(obj+0x7c),colorDeadline=d(obj+0x7e),colors=[list(struct.unpack('<3H',self.u.mem_read(obj+0x82+i*6,6)))for i in range(5)],rect=self.rect(obj+0x28),seed=d(ds+0x14f2),events=self.events)
  if op=='step':out['result']=result
  if op=='start':out['steps']=struct.unpack('<i',self.u.mem_read(0x94014,4))[0]
  return out

def fixture(source):
 o=SpockNomadOracle(source);rows=[]
 base=dict(seed=1992,now=10000,depth=8,operation='step',start=[-50,0],end=[380,170],x=0,y=0,index=0,dx=0,dy=0,offsetX=0,offsetY=0,anchorX=300,anchorY=200,colorDeadline=0,colors=[[0,0,0]for _ in range(5)],rect=[100,100,113,152],mode=1,frame=0,deadline=0,bounds=[100,100,130,150],growing=1)
 for start,end in [([-50,0],[380,170]),([690,480],[260,170]),([300,200],[-50,100]),([300,200],[690,400]),([100,100],[100,400])]:
  state=base|dict(operation='start',start=start,end=end);out=o.run(state);rows.append(dict(input=state,output=out))
  for mode in [-1,0,1]:
   for index in range(out['steps']+3):
    state=base|dict(start=start,end=end,index=index,mode=mode);rows.append(dict(input=state,output=o.run(state)))
 for seed in [0,1,42,1992,65535,0x12345678]:
  for anchor in [[300,200],[-32768,32767],[0,0]]:
   for dx,dy in [(-1,-1),(0,0),(1,1)]:
    state=base|dict(operation='spin',seed=seed,anchorX=anchor[0],anchorY=anchor[1],dx=dx,dy=dy,offsetX=32767,offsetY=-32768);rows.append(dict(input=state,output=o.run(state)))
  for depth in [1,4,8]:
   for now in [9999,10000,10001,0xffffffff]:
    state=base|dict(operation='draw',seed=seed,depth=depth,now=now,colorDeadline=10000);rows.append(dict(input=state,output=o.run(state)))
 for growing in [0,1]:
  for frame in range(18):
   for now in [9999,10000,10001,0xffffffff]:
    for bounds in [[100,100,130,150],[-50,-20,150,200],[0,0,3,5]]:
     state=base|dict(operation='flower',frame=frame,now=now,deadline=10000,growing=growing,bounds=bounds);rows.append(dict(input=state,output=o.run(state)))
 return dict(sourceHashes=HASHES,routines=['SPOCK4:323e/3276/3343/344c','SPOCK4:1801'],contracts=['Original4:29d9/2ac2 and shared integer sine execute for all motion','Sprite MoveTo immediately updates its declared rectangle; native dirty ordering/pixels excluded','Draw records CopyPixelsMask plus five FillRect requests, with declared previous pen black/mode0','Depth is supplied, including lowcolor alternate random consumption; no GDI palette realization'],rows=rows)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
