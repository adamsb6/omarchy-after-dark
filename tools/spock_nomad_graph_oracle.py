#!/usr/bin/env python3
"""Original Spock7 Nomad encounter + actual scan/path/spin/Draw RNG graph.

Controlled post-constructor actor state and explicit drawing invocation are
inputs. All original7/4 controller arithmetic executes; Sprite MoveTo, body
composition and GDI fill requests are recorded contracts. This is not a claim
about Windows idle-loop cadence or Background dirty-region invocation count.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_nomad_oracle import SpockNomadOracle,HASHES

SCAN_WORDS={4:'pose',0x18e:'phase',0x190:'frame',0x192:'pulse',0x194:'remaining',0x19e:'quote',0x1a8:'propReturning',0x1aa:'propActive'}
SCAN_DWORDS={0x196:'scanDeadline',0x1a4:'propDeadline'}
PROP_WORDS={0x62:'x',0x64:'y',0x66:'index',0x72:'dx',0x74:'dy',0x76:'offsetX',0x78:'offsetY',0x7a:'anchorX',0x7c:'anchorY'}

class SpockNomadGraphOracle(SpockNomadOracle):
 def __init__(self,source):
  super().__init__(source,(1,4,5,7,13,15));self.execute_segments=[1,4,7]
  for off,name in [(0x24a4,'pose-table'),(0x2ba9,'look'),(0x1d79,'transport-out')]:self.traps[self.bases[5]+off]=name
 def hook(self,u,address,size,extra):
  if self.record:
   if address==self.bases[7]+0x454:self.events.append(['nested-scan'])
   elif address==self.bases[4]+0x3276:self.events.append(['nomad-step',self.args(3)[2]if self.args(3)[2]<32768 else self.args(3)[2]-65536])
   elif address==self.bases[4]+0x3343:self.events.append(['nomad-spin'])
   elif address==self.bases[4]+0x323e:
    a=self.args(6);point=lambda x:list(struct.unpack('<2h',self.u.mem_read(x[0]+x[1]*16,4)));self.events.append(['nomad-path',point(a[2:4]),point(a[4:6])])
  name=self.traps.get(address)
  if name=='pose':self.events.append(['pose',*self.args(2)]);self.ret()
  elif name=='pose-table':self.events.append(['table','scan',*self.args(9)[6:9]]);self.ret()
  elif name in ['transport','transport-out']:
   self.events.append([name]);self.word(self.bases[13]+0x84,int(name=='transport'));self.ret()
  elif name=='look':
   a=self.args(2);self.events.append(['look',*struct.unpack('<2h',self.u.mem_read(a[0]+a[1]*16,4))]);self.ret()
  elif name=='internal:4:0000':self.events.append(['clear']);self.ret()
  elif name and 'GetSoundLength' in name:self.ret(self.input['scanSoundLength']if self.args(2)[0]==self.input['quoteSound']else self.input['soundLength'])
  elif name and 'Play$' in name:self.events.append(['play',self.args(4)[2]]);self.ret()
  elif name and 'Stop$qv' in name:self.events.append(['stop']);self.ret()
  else:super().hook(u,address,size,extra)
 def run(self,state):
  self.input=state;self.events=[];self.pen=[0,0,0];self.record=False
  for s,data in self.initial.items():self.u.mem_write(self.bases[s],data)
  self.u.mem_write(0xe0000,bytes(65536));self.u.mem_write(0xa0000,bytes(0x3000));p=self.bases[13];ds=self.bases[15];scan=0xa1000;prop=0xa2000;obj=0xa0000
  self.u.mem_write(prop,struct.pack('<HH',0,0x9300));self.u.mem_write(prop+0x6c,struct.pack('<HH',0,0x9400));self.u.mem_write(ds+0x16fa,struct.pack('<4h',state['left'],0,state['width'],state['height']))
  self.u.mem_write(0x91000,struct.pack('<2h',*state['prop']['start']));self.u.mem_write(0x91010,struct.pack('<2h',*state['prop']['end']));self.call(0x323e,[0,0xa200,0,0x9100,0,0x9101])
  for off,key in PROP_WORDS.items():self.word(prop+off,state['prop'][key])
  self.put_rect(prop+0x28,state['prop']['rect']);self.u.mem_write(prop+0x7e,struct.pack('<I',state['prop']['colorDeadline']));self.u.mem_write(prop+0x82,struct.pack('<15H',*[v for color in state['prop']['colors']for v in color]))
  for off,key in SCAN_WORDS.items():self.word(scan+off,state['scan'][key])
  for off,key in SCAN_DWORDS.items():self.u.mem_write(scan+off,struct.pack('<I',state['scan'][key]))
  for destination,source,n in [(6,0x2d8,98),(0x68,0x33a,98),(0xca,0x39c,196)]:self.u.mem_write(scan+destination,self.ne.segs[14]['data'][source:source+n])
  for off,v in {0x7a:state['current'],0x84:state['present'],0x88:state['asyncCapable'],0x8c:int(state['blocked']),0x8e:int(state['drawingBlocked']),0x28:state['scanSound'],0x2c:state['quoteSound'],0x3c:state['nomadSound'],0x58:0,0x5a:0x9000}.items():self.word(p+off,v)
  self.u.mem_write(p+0x7c,struct.pack('<I',state['deadline']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
  self.u.mem_write(obj+6,struct.pack('<4H',0,0xa100,0,0xa200))
  for off,key in [(4,'phase'),(0x12,'arrive'),(0x18,'plays')]:self.word(obj+off,state[key])
  for off,key in [(0xe,'spinDeadline'),(0x14,'quoteDeadline')]:self.u.mem_write(obj+off,struct.pack('<I',state[key]))
  self.record=True;result=self.call(0x32f5,[0,0xa000],7)
  if state['draw']:self.call(0x344c,[0,0xa200,0,0xb000])
  s=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0];d=lambda a:struct.unpack('<I',self.u.mem_read(a,4))[0]
  out=dict(result=result,current=self.read(p+0x7a),present=self.read(p+0x84),deadline=d(p+0x7c),seed=d(ds+0x14f2),phase=s(obj+4),arrive=s(obj+0x12),plays=s(obj+0x18),spinDeadline=d(obj+0xe),quoteDeadline=d(obj+0x14),events=self.events)
  out['scan']={key:s(scan+off)for off,key in SCAN_WORDS.items()}|{key:d(scan+off)for off,key in SCAN_DWORDS.items()}
  out['prop']={key:s(prop+off)for off,key in PROP_WORDS.items()}|dict(rect=self.rect(prop+0x28),colorDeadline=d(prop+0x7e),colors=[list(struct.unpack('<3H',self.u.mem_read(prop+0x82+i*6,6)))for i in range(5)])
  if state['phase']==1 and out['phase']==2:
   raw=self.u.mem_read(0x94004,8);out['prop']['start']=list(struct.unpack_from('<2h',raw));out['prop']['end']=list(struct.unpack_from('<2h',raw,4))
  else:out['prop']['start']=state['prop']['start'];out['prop']['end']=state['prop']['end']
  return out

def fixture(source):
 o=SpockNomadGraphOracle(source);base=dict(seed=1992,now=10000,depth=8,left=0,width=640,height=480,current=12,present=1,deadline=0,blocked=False,drawingBlocked=False,asyncCapable=1,scanSound=1501,quoteSound=1304,nomadSound=1912,soundLength=2300,scanSoundLength=1200,phase=0,arrive=0,plays=0,spinDeadline=0,quoteDeadline=0,draw=True,
 scan=dict(pose=0,phase=0,frame=0,pulse=0,remaining=2,quote=1,propReturning=0,propActive=0,scanDeadline=0,propDeadline=0),
 prop=dict(start=[-50,0],end=[380,170],x=-50,y=0,index=0,dx=0,dy=0,offsetX=0,offsetY=0,anchorX=-50,anchorY=0,colorDeadline=0,colors=[[0,0,0]for _ in range(5)],rect=[-64,-52,-36,52]))
 trajectories=[]
 for seed in [0,42,1992]:
  for asyncCapable in [0,1]:
   for depth in [1,8]:
    state=json.loads(json.dumps(base));state.update(seed=seed,asyncCapable=asyncCapable,depth=depth,plays=0 if asyncCapable else 2);trajectory=[]
    for i in range(1800):
     state['draw']=i%2==0 # caller-supplied ordered draw contract, not a native dirty-loop claim
     out=o.run(state);trajectory.append(dict(input=state.copy(),output=out))
     if out['current']==13:break
     state=state|{k:v for k,v in out.items()if k not in ['result','events']}|dict(now=state['now']+50)
    else:raise RuntimeError('Original Nomad graph did not finish in declared callback budget')
    trajectories.append(dict(initial=trajectory[0]['input'],callbacks=[dict(draw=r['input']['draw'],output=r['output'])for r in trajectory]))
 return dict(sourceHashes=HASHES,contracts=['Controlled post-constructor nested scan; no separate growing prop','Original7:32f5→4:3276/3343/323e and7:0454 execute inline sharing one RNG','One explicit Draw4:344c every other50ms callback; native dirty invocation cadence is excluded','Sprite/pose/GDI requests are declared contracts, no Windows or host API'],trajectories=trajectories)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
