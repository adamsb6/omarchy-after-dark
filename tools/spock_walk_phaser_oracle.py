#!/usr/bin/env python3
"""Original Spock action11 walking with phaser, including actual sprite geometry.

Original8 walk and original1/4/5 pose/table/centering instructions execute with
original resource frame dimensions. Transport/audio are declared boundaries;
no native raster, idle-loop cadence or transport RNG identity is claimed.
"""
import argparse
import copy
import json
from pathlib import Path
import struct
from adextract import extract
from adstartrek import bitmap_data
from spock_sprite_oracle import SpockSpriteOracle,HASHES
from spock_horta_oracle import SpockHortaOracle

class SpockWalkPhaserOracle(SpockSpriteOracle):
 def __init__(self,source):
  SpockHortaOracle.__init__(self,source,(1,4,5,8,13,15));self.execute_segments=[1,4,5,8]
  del self.traps[self.bases[5]+0x267d];del self.traps[self.bases[5]+0x2ba9]
  _,resources=extract(Path(source)/'SPOCK.AD');images=bitmap_data(resources);self.dimensions={rid:list(max(items,key=lambda item:(item[2],item[0].type))[1].size)for rid,items in images.items()}
  self.traps[self.bases[5]+0x1d79]='transport-out';self.record=False
  from unicorn import UC_HOOK_MEM_WRITE
  self.u.hook_add(UC_HOOK_MEM_WRITE,self.write_hook)
 def write_hook(self,u,access,address,size,value,extra):
  if not self.record or size!=2 or u.reg_read(self.reg.UC_X86_REG_CS)!=self.bases[8]//16:return
  for start,label in [(0x90062,'image'),(0x900c6,'bank')]:
   if start<=address<start+20 and(address-start)%2==0:self.events.append([label,(address-start)//2,value if value<32768 else value-65536])
 def hook(self,u,address,size,extra):
  if self.record:
   if address==self.bases[5]+0x267d:self.events.append(['pose',*self.args(2)])
   elif address==self.bases[5]+0x24a4:self.events.append(['table','walk',*self.args(9)[6:9]])
  name=self.traps.get(address)
  if name in ['transport','transport-out']:
   self.events.append([name]);self.word(self.bases[13]+0x84,int(name=='transport'));self.ret()
  elif name and 'GetSoundLength' in name:self.ret(self.input['soundLength'])
  elif name and 'Play$' in name:self.events.append(['play']);self.ret()
  elif name=='_OffsetXRect':
   a=self.args(4);destination=a[0]+a[1]*16;sp=u.reg_read(self.reg.UC_X86_REG_SP);caller=struct.unpack('<H',u.mem_read(0xe0000+sp+2,2))[0]
   super().hook(u,address,size,extra)
   if self.record and caller==self.bases[8]//16 and destination in [0x9009e,0x900be]:self.events.append(['rect',5 if destination==0x9009e else 9,self.rectangle(destination)])
  else:super().hook(u,address,size,extra)
 def run(self,state):
  self.record=False;self.prepare(state['figure']|dict(x=state['x'],y=state['y'],direction=state['direction']));self.input=state;self.u.mem_write(0xa0000,bytes(2048));obj=0xa0000;p=self.bases[13];ds=self.bases[15]
  for off,value in {0x7a:state['current'],0x84:state['present'],0x88:state['asyncCapable'],0x8c:int(state['blocked']),0x8e:int(state['drawingBlocked']),0x28:state['walkSound']}.items():self.word(p+off,value)
  self.u.mem_write(p+0x7c,struct.pack('<I',state['deadline']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']));self.u.mem_write(ds+0x16fa,struct.pack('<4h',0,0,state['width'],480))
  for destination,source,n in [(0xc,0xa12,240),(0xfc,0xb02,240),(0x1ec,0xbf2,480),(0x3cc,0xdd2,160)]:self.u.mem_write(obj+destination,self.ne.segs[14]['data'][source:source+n])
  for off,key in [(8,'frame'),(10,'phase'),(0x46c,'pattern'),(0x470,'remaining'),(0x472,'carryQuoted'),(0x478,'quote')]:self.word(obj+off,state[key])
  self.u.mem_write(obj+0x474,struct.pack('<I',state['soundDeadline']));self.record=True;self.call(8,0x643,[0,0xa000]);result=self.u.reg_read(self.reg.UC_X86_REG_AX);self.record=False
  s=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0];d=lambda a:struct.unpack('<I',self.u.mem_read(a,4))[0]
  out=dict(result=result,frame=s(obj+8),phase=s(obj+10),remaining=s(obj+0x470),carryQuoted=s(obj+0x472),soundDeadline=d(obj+0x474),x=s(p+0x80),present=self.read(p+0x84),current=self.read(p+0x7a),deadline=d(p+0x7c),seed=d(ds+0x14f2),events=self.events.copy())
  out['figure']=self.output();return out

def fixture(source):
 o=SpockWalkPhaserOracle(source);rows=[];base=dict(seed=1992,now=10000,deadline=0,current=11,present=1,blocked=False,drawingBlocked=False,asyncCapable=1,walkSound=1004,soundLength=1500,direction=1,x=320,y=120,width=640,phase=0,frame=0,pattern=0,remaining=2,quote=0,soundDeadline=0,carryQuoted=0)
 figure=dict(x=320,y=120,direction=1,banks=[-1]*10,images=[0]*10,rects=[[0,0,0,0]for _ in range(10)]);o.prepare(figure);figure=o.step(dict(kind='pose',selector=0,mirror=0));base['figure']=figure
 for direction in [-1,0,1]:
  for phase,frames in [(0,[0,1,6]),(1,[0,5,6]),(2,range(7)),(3,range(7)),(4,[0])]:
   for frame in frames:
    for asyncCapable in [0,1]:
     state=copy.deepcopy(base)|dict(direction=direction,phase=phase,frame=frame,asyncCapable=asyncCapable);rows.append(dict(input=state,output=o.run(state)))
 for x in [212,213,214,425,426,427,-32768,32767]:
  for direction in [-1,1]:
   for carryQuoted in [0,1]:
    for walkSound in [0,1004]:
     state=copy.deepcopy(base)|dict(x=x,direction=direction,carryQuoted=carryQuoted,walkSound=walkSound);rows.append(dict(input=state,output=o.run(state)))
 for blocked,drawingBlocked in [(True,False),(False,True)]:
  for now in [9999,10000,10001]:
   state=copy.deepcopy(base)|dict(blocked=blocked,drawingBlocked=drawingBlocked,now=now,deadline=10000);rows.append(dict(input=state,output=o.run(state)))
 trajectories=[]
 for seed in [0,42,1992]:
  for direction in [-1,1]:
   state=copy.deepcopy(base)|dict(seed=seed,direction=direction,x=100 if direction==1 else 540,width=640);initial=copy.deepcopy(state);callbacks=[]
   for i in range(1500):
    out=o.run(state);callbacks.append(out)
    if out['current']==13:break
    state=state|{k:v for k,v in out.items()if k not in ['result','events']}|dict(now=state['now']+25)
   else:raise RuntimeError('Original phaser walk did not finish in callback budget')
   trajectories.append(dict(initial=initial,callbacks=callbacks))
 return dict(sourceHashes=HASHES,routine='SPOCK8:0643 action11 plus original5 pose/table/center and4bounds',contracts=['Actual original resource-size service, ten-part figure state and directCPUwrite/rectangle order','Transport/audio are recorded requests; native pixels/cadence/transport RNG excluded'],rows=rows,trajectories=trajectories)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
