#!/usr/bin/env python3
"""Original Spock Flower/Poof constructors, controls and drawing requests.

Original1/4/5 arithmetic runs in bounded private memory. Art-bank bounds,
Sprite lifecycle, XDissolve and graphics calls are explicit contracts. The
actual irregular cloud generator executes, including x87 and shared RNG.
No Windows/host API or original executable is loaded or run by the host.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_cloud_oracle import SpockCloudOracle,HASHES

class SpockEffectsOracle(SpockCloudOracle):
 def __init__(self,source,segments=(1,4,5,13,15)):
  super().__init__(source,segments)
  for slot,name in [(0x54,'effect-point'),(0x64,'effect-oval')]:self.u.mem_write(0xb1000+slot,struct.pack('<HH',*self.trap(name)))
  self.u.mem_write(0x95000,struct.pack('<HH',0,0x9510))
  for slot,name in [(4,'effect-dissolve-init'),(8,'effect-dissolve-step')]:self.u.mem_write(0x95100+slot,struct.pack('<HH',*self.trap(name)))
  self.u.mem_write(0xb305c,struct.pack('<HH',*self.trap('effect-hdc')))
 def pointer(self,a):return a[0]+a[1]*16
 def hook(self,u,address,size,extra):
  name=self.traps.get(address);args=self.args;p=self.pointer
  if name and ('Sprite@0$bctr' in name or 'XObject@0$bctr' in name):self.ret()
  elif name=='internal:3:0000':self.ret(0x97000000)
  elif name=='internal:3:0372':
   a=args(11);self.events.append(['bank',a[2],a[3],a[4],a[7],a[8],a[9],a[10]]);self.ret()
  elif name=='internal:3:0a96':self.put_rect(p(args(5)[2:4]),[0,0,*self.input['size']]);self.ret()
  elif name in ['internal:3:0a82','internal:3:0a6e']:self.ret(0x98000000)
  elif name and 'WinOffScreenCanvas@0$bctr' in name:
   address=self.allocate;self.allocate+=0x100;self.u.mem_write(address,struct.pack('<HH',0,0xb100));self.ret(address//16<<16)
  elif name and 'XDissolve@0$bctr' in name:self.ret(0x95000000)
  elif name and 'IOffScreenCanvas' in name:
   a=args(7);self.events.append(['canvas-init',self.rect(p(a[2:4])),a[-1]]);self.ret()
  elif name=='_MoveData':
   a=args(6);self.u.mem_write(p(a[2:4]),bytes(self.u.mem_read(p(a[:2]),a[4]+65536*a[5])));self.ret()
  elif name and 'Sprite@0ISprite' in name:self.events.append(['sprite-init']);self.ret()
  elif name and 'Background@0AddSprite' in name:self.events.append(['add',self.rect(p(args(8)[6:8]))]);self.ret()
  elif name and ('Sprite@0MoveTo' in name or 'Sprite@0MoveSpriteTo' in name):
   a=args(4);r=self.rect(p(a[2:4]));self.put_rect(p(a)+0x28,r);self.events.append(['move',r]);self.ret()
  elif name=='effect-dissolve-init':self.events.append(['dissolve-init',40,40,args(16)[14],args(16)[15]]);self.ret()
  elif name=='effect-dissolve-step':self.events.append(['dissolve-step']);self.ret(1)
  elif name=='effect-point':self.events.append(['point',list(struct.unpack('<2h',self.u.mem_read(p(args(4)[2:4]),4)))]);self.ret()
  elif name=='effect-oval':self.events.append(['oval',self.rect(p(args(4)[2:4]))]);self.ret()
  elif name and 'GetPixels' in name:
   q=p(args(2))+0x80;self.u.mem_write(q,struct.pack('<HH',0,0xb300));self.ret((q//16)<<16)
  elif name=='effect-hdc':self.ret({0xb0080:1,0xc0080:2,0xc0180:3}[p(args(2))])
  elif name=="('ordinal', 'GDI', 34)":
   a=args(10);word=lambda v:v if v<32768 else v-65536
   self.events.append(['bitblt',a[0]|a[1]<<16,a[9],*[word(v)for v in [a[8],a[7],a[6],a[5]]],a[4],word(a[3]),word(a[2])]);self.ret(1,20)
  elif name=="('ordinal', 'GDI', 87)":self.ret(4,2)
  elif name=="('ordinal', 'GDI', 45)":self.ret(7,4)
  else:super().hook(u,address,size,extra)
 def reset(self,state):
  self.input=state;self.events=[];self.pen=[0,0,0];self.allocate=0xc0000
  for s,data in self.initial.items():self.u.mem_write(self.bases[s],data)
  self.u.mem_write(0xe0000,bytes(65536));self.u.mem_write(0xa0000,bytes(1024));p=self.bases[13];ds=self.bases[15]
  for off,key in [(0x80,'x'),(0x82,'y'),(0x86,'facing')]:self.word(p+off,state[key])
  self.u.mem_write(p+0x60,struct.pack('<HH',0,0xb000));self.u.mem_write(ds+0x170a,struct.pack('<HH',0,0xb000));self.u.mem_write(ds+0x16fa,struct.pack('<4h',0,0,*state['viewport']))
  self.u.reg_write(self.reg.UC_X86_REG_FPCW,0x037f);self.u.reg_write(self.reg.UC_X86_REG_FPTAG,0xffff);self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
 def run(self,state):
  self.reset(state);op=state['operation'];obj=0xa0000;ds=self.bases[15];result=None
  if op.startswith('flower'):
   if op=='flower-create':self.call(0x140a,[0,0xa000])
   else:
    self.word(obj+0x66,state['frame']);self.word(obj+0x76,state['growing']);self.u.mem_write(obj+0x68,struct.pack('<I',state['deadline']));self.put_rect(obj+0x6c,state['bounds']);self.call(0x19fd,[0,0xa000])
   return dict(bounds=self.rect(obj+0x6c),frame=self.read(obj+0x66),growing=self.read(obj+0x76),deadline=struct.unpack('<I',self.u.mem_read(obj+0x68,4))[0],seed=struct.unpack('<I',self.u.mem_read(ds+0x14f2,4))[0],events=self.events)
  self.call(0x1a16,[0,0xa000])
  if op!='poof-create':
   self.word(obj+0x9e,state['frame']);self.word(obj+0xa0,state['symbols']);self.put_rect(obj+0x28,state['rect']);self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']));self.events=[]
   if op=='poof-step':result=self.call(0x21a5,[0,0xa000])
   elif op=='poof-next-symbols':self.call(0x275f,[0,0xa000])
   elif op=='poof-hide':self.call(0x281f,[0,0xa000])
   elif op=='poof-draw':self.call(0x22db,[0,0xa000,0,0xb000])
   elif op=='poof-symbol':
    self.u.mem_write(0x91000,struct.pack('<2h',*state['offset']));self.call(0x248b,[0,0xa000,0,0x9100,state['type'],0,0xb000])
   else:raise ValueError(op)
  signed=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0]
  out=dict(frame=signed(obj+0x9e),symbols=signed(obj+0xa0),rect=self.rect(obj+0x28),seed=struct.unpack('<I',self.u.mem_read(ds+0x14f2,4))[0],events=self.events)
  if result is not None:out['result']=result
  if op=='poof-create':out.update(rects=[self.rect(obj+0xb4+i*8)for i in range(15)],imageRect=self.rect(obj+0xaa),symbolBounds=self.rect(obj+0x12c),types=list(struct.unpack('<24h',self.u.mem_read(obj+0x62,48))),positions=list(struct.unpack('<6h',self.u.mem_read(obj+0x92,12))))
  return out

def fixture(source):
 o=SpockEffectsOracle(source);rows=[];base=dict(seed=1992,now=10000,depth=8,x=320,y=120,facing=0,viewport=[640,480],size=[44,60],canvasBounds=[0,0,40,40],frame=-1,symbols=-1,rect=[100,100,120,120],growing=1,deadline=9999,bounds=[0,0,44,60],offset=[0,0],type=0)
 for x,y in [(320,120),(0,0),(-100,500),(32767,-32768)]:
  for facing in [-1,0,1]:
   for size in [[44,60],[43,59]]:
    s=base|dict(operation='flower-create',x=x,y=y,facing=facing,size=size);rows.append(dict(input=s,output=o.run(s)))
 for seed in [0,1,42,1992,65535]:
  for facing in [-1,0,1]:
   for op in ['flower-release','poof-create']:
    s=base|dict(operation=op,seed=seed,facing=facing,frame=13,growing=1);rows.append(dict(input=s,output=o.run(s)))
 for facing in [-1,0,1]:
  for frame in range(-1,17):
   s=base|dict(operation='poof-step',facing=facing,frame=frame);rows.append(dict(input=s,output=o.run(s)))
  for symbols in range(-1,9):
   for op in ['poof-next-symbols','poof-hide']:
    s=base|dict(operation=op,facing=facing,symbols=symbols);rows.append(dict(input=s,output=o.run(s)))
  for frame in [-1,0,1,14,15]:
   for symbols in [-1,0,1,2,7]:
    for depth in [1,8]:
     s=base|dict(operation='poof-draw',facing=facing,frame=frame,symbols=symbols,depth=depth);rows.append(dict(input=s,output=o.run(s)))
  for type in [-1,0,1,2]:
   for offset in [[0,0],[-6,-21],[13,-32],[21,-11]]:
    s=base|dict(operation='poof-symbol',facing=facing,type=type,offset=offset);rows.append(dict(input=s,output=o.run(s)))
 return dict(sourceHashes=HASHES,routines=['SPOCK4:140a/19fd Flower','SPOCK4:1a16/21a5/22db/248b/275f/281f Poof','SPOCK5:29d2 irregular cloud'],contracts=['Declared3302 art bounds; Sprite initialization/AddSprite/MoveTo are geometry requests','Original5 irregular cloud+x87 and all80constructor RNGdraws execute','XDissolve Init/Do requests recorded; LFSR raster independently qualified by shared dissolve tool','GDI BitBlt/shape/point/line requests recorded; native palette/brush/endpoint pixels excluded'],rows=rows)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
