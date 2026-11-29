#!/usr/bin/env python3
"""Original Spock Drop+Scan+Flower+Poof controlled post-constructor graph.

All actual7/4 readiness and update instructions execute inline. Cloud source5
constructor arithmetic is separately qualified; here its constructed geometry
is cached and the explicit post-constructor RNG is supplied. Sprite geometry,
XDissolve calls and GDI requests are contracts, not native pixel emulation.
"""
import argparse
import copy
import json
from pathlib import Path
import struct
from spock_effects_oracle import SpockEffectsOracle,HASHES
from spock_nomad_graph_oracle import SCAN_WORDS,SCAN_DWORDS

class SpockDropGraphOracle(SpockEffectsOracle):
 def __init__(self,source):
  super().__init__(source,(1,4,5,7,13,15));self.execute_segments=[1,4,5,7];self.record=False;self.cache={}
  for seg,off,name in [(4,0,'clear-actor'),(5,0x24a4,'pose-table'),(5,0x232b,'part-center'),(5,0x1d79,'transport-out')]:self.traps[self.bases[seg]+off]=name
  from unicorn import UC_HOOK_MEM_WRITE
  self.u.hook_add(UC_HOOK_MEM_WRITE,self.write_hook)
 def write_hook(self,u,access,address,size,value,extra):
  if self.record and size==2 and address in [0x90074,0x900d8]:self.events.append(['image'if address==0x90074 else'bank',9,value if value<32768 else value-65536])
 def hook(self,u,address,size,extra):
  if self.record:
   for off,label in [(0x1801,'prop-step'),(0x19fd,'prop-release'),(0x21a5,'poof-step'),(0x275f,'poof-next-symbols'),(0x281f,'poof-hide')]:
    if address==self.bases[4]+off:self.events.append([label])
  name=self.traps.get(address)
  if name=='pose':self.events.append(['pose',*self.args(2)]);self.ret()
  elif name=='pose-table':
   a=self.args(9);pointer=self.pointer(a[:2]);sequence='drop-tricorder'if 0xa0008<=pointer<0xa00a2 else'scan'if 0xa1006<=pointer<0xa1068 else None
   if sequence is None:raise RuntimeError('Unqualified pose table pointer')
   self.events.append(['table',sequence,*a[6:9]]);self.ret()
  elif name=='part-center':self.events.append(['part-center',*self.args(3)]);self.ret()
  elif name in ['transport','transport-out']:
   self.events.append([name]);self.word(self.bases[13]+0x84,int(name=='transport'));self.ret()
  elif name=='clear-actor':self.events.append(['clear']);self.ret()
  elif name and 'GetSoundLength' in name:self.ret(self.input['soundLength'])
  elif name and 'Play$' in name:self.events.append(['play',self.args(4)[2]]);self.ret()
  elif name and 'Stop$qv' in name:self.events.append(['stop']);self.ret()
  else:super().hook(u,address,size,extra)
 def run(self,state):
  self.record=False;self.reset(state);obj=0xa0000;scan=0xa1000;flower=0xa3000;poof=0xa4000;p=self.bases[13];ds=self.bases[15]
  self.u.mem_write(0xa1000,bytes(0x4000));self.u.mem_write(0x90000,bytes(1024))
  key=(state['x'],state['y'],state['facing'],state['depth'])
  if key not in self.cache:
   self.call(0x140a,[0,0xa300]);self.call(0x1a16,[0,0xa400]);self.cache[key]=(bytes(self.u.mem_read(flower,0x78)),bytes(self.u.mem_read(poof,0x138)))
  self.u.mem_write(flower,self.cache[key][0]);self.u.mem_write(poof,self.cache[key][1]);self.events=[]
  self.word(flower+0x66,state['flower']['frame']);self.word(flower+0x76,state['flower']['growing']);self.u.mem_write(flower+0x68,struct.pack('<I',state['flower']['deadline']));self.put_rect(flower+0x6c,state['flower']['bounds']);self.put_rect(flower+0x28,state['flower']['rect'])
  self.word(poof+0x9e,state['poof']['frame']);self.word(poof+0xa0,state['poof']['symbols']);self.put_rect(poof+0x28,state['poof']['rect'])
  for destination,source,n in [(8,0x76a,154),(0xa2,0x804,154),(0x13c,0x89e,308),(0x270,0x9d2,48),(0x2a0,0xa02,14)]:self.u.mem_write(obj+destination,self.ne.segs[14]['data'][source:source+n])
  self.u.mem_write(obj+0x2ae,struct.pack('<6H',0,0xa100,0,0xa300,0,0xa400))
  for off,key in [(4,'frame'),(6,'phase'),(0x2be,'scanActive')]:self.word(obj+off,state[key])
  for off,key in [(0x2ba,'replyDeadline'),(0x2c0,'scanDeadline')]:self.u.mem_write(obj+off,struct.pack('<I',state[key]))
  for destination,source,n in [(6,0x2d8,98),(0x68,0x33a,98),(0xca,0x39c,196)]:self.u.mem_write(scan+destination,self.ne.segs[14]['data'][source:source+n])
  for off,key in SCAN_WORDS.items():self.word(scan+off,state['scan'][key])
  for off,key in SCAN_DWORDS.items():self.u.mem_write(scan+off,struct.pack('<I',state['scan'][key]))
  for off,v in {0x7a:state['current'],0x84:state['present'],0x88:state['asyncCapable'],0x8c:int(state['blocked']),0x8e:int(state['drawingBlocked']),0x28:state['scanSound'],0x2c:state['quoteSound'],0x34:state['dropSound'],0x38:state['replySound'],0x58:0,0x5a:0x9000}.items():self.word(p+off,v)
  for off,key in [(0xd8,'heldBank'),(0x74,'heldFrame')]:self.word(0x90000+off,state[key])
  self.u.mem_write(p+0x7c,struct.pack('<I',state['deadline']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']));self.record=True;result=self.call(0x2a11,[0,0xa000],7);self.record=False
  s=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0];d=lambda a:struct.unpack('<I',self.u.mem_read(a,4))[0]
  out=dict(result=result,seed=d(ds+0x14f2),current=self.read(p+0x7a),present=self.read(p+0x84),deadline=d(p+0x7c),events=self.events,heldBank=s(0x900d8),heldFrame=s(0x90074))
  for off,key in [(4,'frame'),(6,'phase'),(0x2be,'scanActive')]:out[key]=s(obj+off)
  for off,key in [(0x2ba,'replyDeadline'),(0x2c0,'scanDeadline')]:out[key]=d(obj+off)
  out['scan']={key:s(scan+off)for off,key in SCAN_WORDS.items()}|{key:d(scan+off)for off,key in SCAN_DWORDS.items()}
  out['flower']=dict(frame=s(flower+0x66),growing=s(flower+0x76),deadline=d(flower+0x68),rect=self.rect(flower+0x28),bounds=self.rect(flower+0x6c))
  out['poof']=dict(frame=s(poof+0x9e),symbols=s(poof+0xa0),rect=self.rect(poof+0x28))
  return out

def fixture(source):
 o=SpockDropGraphOracle(source);base=dict(seed=1992,now=10000,depth=8,x=320,y=120,facing=0,viewport=[640,480],size=[44,60],canvasBounds=[0,0,40,40],deadline=0,blocked=False,drawingBlocked=False,current=8,present=1,asyncCapable=1,scanSound=1907,quoteSound=1500,dropSound=1909,replySound=1510,soundLength=1500,phase=0,frame=0,scanActive=1,scanDeadline=0,replyDeadline=0,heldBank=-1,heldFrame=0,
 scan=dict(pose=0,phase=0,frame=0,pulse=0,remaining=2,scanDeadline=0,quote=0,propReturning=0,propActive=0,propDeadline=0),flower=dict(frame=0,growing=1,deadline=0,rect=[0,0,0,0],bounds=[298,160,342,220]),poof=dict(frame=-1,symbols=-1,rect=[0,0,0,0]))
 trajectories=[]
 for seed in [0,42,1992]:
  for asyncCapable in [0,1]:
   state=copy.deepcopy(base)|dict(seed=seed,asyncCapable=asyncCapable);initial=copy.deepcopy(state);callbacks=[]
   for index in range(2000):
    out=o.run(state);callbacks.append(out)
    if out['current']==13:break
    state=state|{k:v for k,v in out.items()if k not in ['result','events']}|dict(now=state['now']+25)
   else:raise RuntimeError('Original Drop+Flower+Poof graph did not complete in callback budget')
   trajectories.append(dict(initial=initial,callbacks=callbacks))
 return dict(sourceHashes=HASHES,contracts=['Controlled post-constructor actors/RNG, cached originaleffectgeometry; cloud constructor separately sourcequalified','Original7Drop+Scan and4Flower+Poof helperinstructions executeinline','Spritegeometry/Dissolve/GDIrequests are explicit contracts; no native dirty/raster or idle cadence claim'],trajectories=trajectories)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
