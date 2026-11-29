#!/usr/bin/env python3
"""Execute original Spock transport setup/completion with named canvas services.

Original1/4/5 code runs in bounded private memory. Canvas operations, supplied
figure bounds and XDissolve Cue are recorded contracts; original pixels and
native API execution are not claimed. Departure's500ms busy wait is advanced
by an explicit monotonic clock service, without blocking the host.
"""
import sys,json,struct
from pathlib import Path
from spock_sprite_oracle import SpockSpriteOracle,HASHES
class SpockTransportOracle(SpockSpriteOracle):
 def __init__(self,source):
  super().__init__(source)
  from unicorn import UC_HOOK_MEM_WRITE
  self.u.hook_add(UC_HOOK_MEM_WRITE,self.record_write);self.recording=False
  for off in [0x18bd,0x1d79]:self.traps.pop(self.bases[5]+off,None)
 def record_write(self,u,access,address,size,value,extra):
  if self.recording and address==0x900da and size==2:self.events.append(['suppress',value])
 def lin(self,a):return a[0]+16*a[1]
 def label(self,p):
  return {0x90000:'figure',0x91000:'screen',0x94000:'scratch',0x95000:'saved',0x96000:'snapshot',0x97000:'dissolve'}.get(p,None if not p else'?'+hex(p))
 def hook(self,u,address,size,extra):
  name=self.traps.get(address);a=self.args(16);lin=self.lin
  if address==self.bases[4]:self.events.append(['clear'])
  if name=='transport-bounds':self.set_rectangle(lin(a[2:4]),self.input['bounds']);self.ret()
  elif name and 'GetMilliseconds' in name:
   if self.input['operation']=='out' and self.timerReads>=2 and self.read(0xe0000+self.u.reg_read(self.reg.UC_X86_REG_SP))==0x1e0e:self.clock=(self.input['now']+500)&0xffffffff
   self.timerReads+=1;self.ret(self.clock)
  elif name=='transport-get-origin':self.u.mem_write(0x98000,struct.pack('<2h',*self.origins[lin(a)]));self.ret(0x98000000)
  elif name=='transport-origin':
   p=lin(a);xy=list(struct.unpack('<2h',self.u.mem_read(lin(a[2:4]),4)));self.origins[p]=xy;self.events.append(['origin',self.label(p),xy]);self.ret()
  elif name and name.startswith('transport-') and name!='transport-cue':
   op=name[len('transport-'):];p=lin(a);label=self.label(p)
   if op=='move':self.set_rectangle(p+0x28,self.rectangle(lin(a[2:4])));self.events.append(['move',label,self.rectangle(p+0x28)])
   elif op=='draw':self.events.append(['draw',label,self.label(lin(a[2:4]))])
   elif op=='mode':self.events.append(['mode',label,a[2]])
   else:self.events.append([op,label])
   self.ret()
  elif name and 'CopyPixels$' in name:
   self.events.append(['copy',self.label(lin(a)),self.label(lin(a[2:4])),self.rectangle(lin(a[4:6])),self.rectangle(lin(a[6:8]))]);self.ret()
  elif name and 'Validate$qv' in name:self.events.append(['validate']);self.ret()
  elif name and 'Play$' in name:self.events.append(['play',a[2]]);self.ret()
  elif name=='transport-cue':
   self.events.append(['dissolve',self.label(lin(a[2:4])),self.label(lin(a[4:6])),self.label(lin(a[6:8])),self.rectangle(lin(a[8:10])),self.rectangle(lin(a[10:12])),a[12],a[13],a[14],a[15]]);self.ret()
  else:super().hook(u,address,size,extra)
 def run(self,state):
  figure=dict(x=320,y=120,direction=0,banks=state.get('banks',[-1]*10),images=[0]*10,rects=[[0,0,0,0]for _ in range(10)])
  self.prepare(figure);self.input=state;self.events=[];self.timerReads=0;self.clock=state['now'];self.origins={0x94000:state['origin'][:],0x91000:[0,0],0x95000:[0,0],0x96000:[0,0]}
  p=self.bases[13];ds=self.bases[15]
  for base in [0x91000,0x94000,0x95000,0x96000,0x97000]:
   self.u.mem_write(base,struct.pack('<HH',0,base//16+0x10))
   for slot,name in [(4,'move'),(8,'draw'),(0x20,'mode'),(0x24,'origin'),(0x40,'get-origin'),(0x44,'begin'),(0x48,'end')]:self.u.mem_write(base+0x100+slot,struct.pack('<HH',*self.trap('transport-'+name)))
  # Figure bounds/draw and saved background are explicit services for transport.
  self.traps[self.bases[4]+0x21]='transport-bounds'
  self.u.mem_write(0x90000,struct.pack('<HH',0,0x9300))
  self.u.mem_write(0x93004,struct.pack('<HH',*self.trap('transport-move')));self.u.mem_write(0x93008,struct.pack('<HH',*self.trap('transport-draw')))
  self.u.mem_write(0x90038,struct.pack('<HH',0,0x9500));self.u.mem_write(0x9000c,struct.pack('<HH',0,0x9900));self.set_rectangle(0x9003c,state['savedRect'])
  for off,ptr in [(0x5c,0x94000),(0x64,0x96000),(0x68,0x97000)]:self.u.mem_write(p+off,struct.pack('<HH',0,ptr//16))
  self.u.mem_write(0x97104,struct.pack('<HH',*self.trap('transport-cue')))
  self.u.mem_write(ds+0x170a,struct.pack('<HH',0,0x9100))
  for off,key in [(0x84,'present'),(0x88,'asyncCapable'),(0x8a,'soundEnabled'),(0x8c,'blocked'),(0x8e,'drawingBlocked'),(0x22,'transportSound'),(0x26,'soundPending')]:self.word(p+off,state[key])
  for off,key in [(0x7c,'deadline'),(0x90,'drawingDeadline')]:self.u.mem_write(p+off,struct.pack('<I',state[key]))
  self.set_rectangle(p+0x94,state['transportRect']);self.word(0x900da,state['suppress']);self.set_rectangle(0x90028,state['spriteRect'])
  if hasattr(self,'prepare_extra'):self.prepare_extra(state)
  self.recording=True
  self.call(5,getattr(self,'entry',{'in':0x18bd,'in-finish':0x1c69,'out':0x1d79,'out-finish':0x1eac}.get(state['operation'])),[])
  self.recording=False
  signed=lambda q:struct.unpack('<h',self.u.mem_read(q,2))[0];dword=lambda q:struct.unpack('<I',self.u.mem_read(q,4))[0]
  return dict(banks=[signed(0x900c6+i*2)for i in range(10)],present=signed(p+0x84),blocked=signed(p+0x8c),drawingBlocked=signed(p+0x8e),soundPending=signed(p+0x26),deadline=dword(p+0x7c),drawingDeadline=dword(p+0x90),transportRect=self.rectangle(p+0x94),suppress=signed(0x900da),spriteRect=self.rectangle(0x90028),origin=self.origins[0x94000],clock=self.clock,events=self.events)

def fixture(source):
 o=SpockTransportOracle(source);rows=[]
 base=dict(operation='in',now=10000,bounds=[280,108,363,251],origin=[3,7],savedRect=[0,0,128,160],present=0,asyncCapable=1,soundEnabled=1,blocked=0,drawingBlocked=0,transportSound=1002,soundPending=1,deadline=123,drawingDeadline=456,transportRect=[1,2,3,4],suppress=0,spriteRect=[0,0,1,1],banks=[0,2,0,3,4,5,6,-1,-1,7])
 for operation in ['in','in-finish','out','out-finish']:
  for bounds in [[280,108,363,251],[-40,-20,43,123],[0,0,0,0],[10,20,11,21]]:
   for asyncCapable in [0,1]:
    for soundEnabled in [0,1]:
     for transportSound in [0,1002]:
      for present in [0,1]:
       state=base|dict(operation=operation,bounds=bounds,asyncCapable=asyncCapable,soundEnabled=soundEnabled,transportSound=transportSound,present=present);rows.append(dict(input=state,output=o.run(state)))
 for operation in ['in','in-finish','out','out-finish']:
  for now in [0,65535,0xfffffff0]:
   for blocked,drawingBlocked,suppress in [(0,0,0),(1,0,1),(0,1,1),(1,1,0)]:
    state=base|dict(operation=operation,now=now,blocked=blocked,drawingBlocked=drawingBlocked,suppress=suppress,origin=[-9,15],savedRect=[2,3,111,170]);rows.append(dict(input=state,output=o.run(state)))
 return dict(sourceHashes=HASHES,routines=['SPOCK5:18bd/1c69/1d79/1eac','SPOCK4:0000'],contracts=['Figure bounds, sprite Move/Draw, canvases and background validation are supplied/recorded services','XDissolve Cue retains destination/source/mask and both rectangles; raster traversal qualified separately','Departure busy wait advances clock from now to now+500 on its second loop read; unsigned wrap can skip the wait; no host blocking','Native dirty-region pixels and audio/host cadence excluded'],rows=rows)

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
