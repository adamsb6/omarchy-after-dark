#!/usr/bin/env python3
"""Execute original Spock phaser construction, aiming and firing controllers.

Hash-qualified original1/4/5/8 instructions run in bounded private memory.
Offscreen canvases, polygon bounds and palette roundtrips are explicit services.
No original Windows API or host API executes. Graphics requests and RNG are
qualified; native raster endpoints, ternary-ROP pixels, palette realization,
allocation failures and whole-scene transport/dirty-region behavior are not.
"""
import sys,struct,json
from pathlib import Path
from spock_cloud_oracle import SpockCloudOracle,HASHES
class SpockPhaserOracle(SpockCloudOracle):
 def __init__(self,source):
  super().__init__(source,(1,4,5,8,13,14,15));self.execute_segments=[1,4,5,8]
  self.traps[self.bases[8]]='phaser-composite'
  self.traps[self.bases[5]+0x24a4]='phaser-table'
  self.traps[self.bases[5]+0x1d79]='phaser-depart'
  self.traps.pop(self.bases[5]+0x2286,None)
  self.u.mem_write(0x9a000,struct.pack('<HH',0,0x9b00));self.u.mem_write(0x9b000,struct.pack('<HH',0,0x9c00))
  for slot in [8,16]:self.u.mem_write(0x9c000+slot,struct.pack('<HH',*self.trap('phaser-load-sound')))
 def lin(self,a):return a[0]+16*a[1]
 def newcanvas(self,depth=8,bounds=None):
  p=self.nextHeap;self.nextHeap+=512
  self.u.mem_write(p,bytes(512));self.u.mem_write(p,struct.pack('<HH',0,p//16+16));self.canvases[p]=dict(id=len(self.canvases),depth=depth,bounds=bounds or[0,0,640,480],origin=[0,0],pen=[0,0,0],mode=0)
  for slot,name in [(0x18,'color'),(0x20,'mode'),(0x24,'origin'),(0x44,'begin'),(0x48,'end'),(0x4c,'bounds'),(0x58,'line'),(0x60,'fill'),(0x70,'polygon'),(0xa8,'color-index'),(0xac,'index-color'),(0xb0,'gray')]:self.u.mem_write(p+0x100+slot,struct.pack('<HH',*self.trap('phaser-canvas-'+name)))
  return p
 def far(self,p):return (p//16)<<16
 def hook(self,u,address,size,extra):
  if address==self.bases[4]:self.events.append(['clear'])
  name=self.traps.get(address);a=self.args(16);lin=self.lin
  if name and name.startswith('phaser-canvas-'):
   op=name[len('phaser-canvas-'):];canvas=self.canvases[lin(a)];event=[op,canvas['id']]
   if op=='color':canvas['pen']=list(struct.unpack('<3H',self.u.mem_read(lin(a[2:4]),6)));event.append(canvas['pen'][:])
   elif op=='mode':canvas['mode']=a[2];event.append(a[2])
   elif op=='origin':canvas['origin']=list(struct.unpack('<2h',self.u.mem_read(lin(a[2:4]),4)));event.append(canvas['origin'][:])
   elif op=='bounds':self.put_rect(lin(a[2:4]),canvas['bounds']);self.ret();return
   elif op=='color-index':self.u.mem_write(lin(a[4:6]),bytes(4));self.ret();return
   elif op=='index-color':
    self.u.mem_write(lin(a[4:6]),struct.pack('<3H',*self.input['quantizedColor']));self.ret();return
   elif op in ['line','polygon','fill']:
    if op=='line':event.extend([list(struct.unpack('<2h',self.u.mem_read(lin(a[i:i+2]),4)))for i in [2,4]])
    elif op=='polygon':event.append(self.polygons[lin(a[2:4])])
    else:event.append(self.rect(lin(a[2:4])))
   elif op=='gray':event.append(a[2])
   self.events.append(event);self.ret()
  elif name and name.startswith('@XPolygon@0'):
   if '$bctr' in name:
    p=self.nextHeap;self.nextHeap+=256;self.polygons[p]=[];self.ret(self.far(p))
   elif 'Open$' in name:self.polygons[lin(a)]=[];self.ret()
   elif 'AddPoint$' in name:self.polygons[lin(a)].append(list(struct.unpack('<2h',self.u.mem_read(lin(a[2:4]),4))));self.ret()
   elif 'Close$' in name:self.ret()
   elif 'GetBounds$' in name:
    pts=self.polygons[lin(a)];self.put_rect(lin(a[2:4]),[min(p[0]for p in pts),min(p[1]for p in pts),max(p[0]for p in pts),max(p[1]for p in pts)]);self.ret()
   else:raise RuntimeError(('Unknown polygon',name,a))
  elif name and '@WinOffScreenCanvas@0$bctr' in name:self.ret(self.far(self.newcanvas()))
  elif name and 'IOffScreenCanvas$' in name:
   c=self.canvases[lin(a)];c['bounds']=self.rect(lin(a[2:4]));c['depth']=a[6];self.ret()
  elif name and 'GetDepth$qv' in name:self.ret(self.canvases[lin(a)]['depth'])
  elif name and 'GetPenColor$qv' in name:
   self.u.mem_write(0x9d000,struct.pack('<3H',*self.canvases[lin(a)]['pen']));self.ret(0x9d000000)
  elif name and 'GetPenMode$qv' in name:self.ret(self.canvases[lin(a)]['mode'])
  elif name and ('CopyPixels$' in name or 'CopyPixelsMask$' in name):
   masked='Mask$'in name;count=3 if masked else 2;self.events.append(['copy-mask'if masked else'copy',*[self.canvases.get(lin(a[i*2:i*2+2]),{}).get('id')for i in range(count)],*[self.rect(lin(a[count*2+i*2:count*2+i*2+2]))for i in range(count)]]);self.ret()
  elif name=='phaser-load-sound':cue=a[2]+a[3];self.events.append(['load-sound',cue]);self.ret(cue if self.input['soundAvailable']else 0)
  elif name=='_MoveData':self.u.mem_write(lin(a[2:4]),bytes(self.u.mem_read(lin(a),a[4]+65536*a[5])));self.ret()
  elif name and '@XObject@0$bctr' in name:self.ret((a[1]<<16)|a[0])
  elif name=='phaser-composite':self.events.append(['composite',*[self.canvases[lin(a[i:i+2])]['id']for i in [2,4]],self.rect(lin(a[6:8])),self.rect(lin(a[8:10]))]);self.ret()
  elif name=='phaser-table':self.events.append(['table','phaser',*a[6:9]]);self.ret()
  elif name=='pose':self.events.append(['pose',*a[:2]]);self.ret()
  elif name=='phaser-depart':self.events.append(['transport-out']);self.word(self.bases[13]+0x84,0);self.ret()
  elif name=='transport':self.events.append(['transport']);self.word(self.bases[13]+0x84,1);self.ret()
  elif name and 'Play$'in name:self.events.append(['play',a[2]]);self.ret()
  else:super().hook(u,address,size,extra)
 def prepare(self,state):
  self.input=state;self.events=[];self.nextHeap=0xb3000;self.canvases={};self.polygons={}
  for s,raw in self.initial.items():self.u.mem_write(self.bases[s],raw)
  for p in [0x90000,0xa0000,0xb0000,0xe0000]:self.u.mem_write(p,bytes(65536))
  self.u.mem_write(0x9a000,struct.pack('<HH',0,0x9b00));self.u.mem_write(0x9b000,struct.pack('<HH',0,0x9c00))
  for slot in [8,16]:self.u.mem_write(0x9c000+slot,struct.pack('<HH',*self.trap('phaser-load-sound')))
  self.u.reg_write(self.reg.UC_X86_REG_FPCW,0x037f);self.u.reg_write(self.reg.UC_X86_REG_FPTAG,0xffff)
  main=self.newcanvas(state['depth'],state['viewport']);self.u.mem_write(self.bases[15]+0x170a,struct.pack('<HH',0,main//16))
  p=self.bases[13];ds=self.bases[15]
  for off,value in {0x58:0,0x5a:0x9000,0x7a:7,0x80:state['x'],0x82:state['y'],0x84:state['present'],0x86:state['direction'],0x88:state['asyncCapable'],0x70:88,0x72:123}.items():self.word(p+off,value)
  self.u.mem_write(ds+0x16fa,struct.pack('<4h',*state['viewport']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
  self.word(0x9002e,state.get('figureBottom',360))
  self.call(0x16cd,[0,0xa000],8)
 def output(self):
  p=self.bases[13];ds=self.bases[15];obj=0xa0000;s=lambda q:struct.unpack('<h',self.u.mem_read(q,2))[0];d=lambda q:struct.unpack('<I',self.u.mem_read(q,4))[0]
  out={k:s(obj+off)for k,off in dict(frame=4,phase=6,aim=0x1f2,bursts=0x1f4,remaining=0x1f8,shade=0x1fa,primed=0x1fc).items()};out.update(seed=d(ds+0x14f2),deadline=d(p+0x7c),shotDeadline=d(obj+0x1fe),current=s(p+0x7a),present=s(p+0x84),x=s(p+0x80),y=s(p+0x82),burnRect=self.rect(obj+0x212),maskRect=self.rect(obj+0x232),color=list(struct.unpack('<3H',self.u.mem_read(obj+0x228,6))),phaserSound=self.read(p+0x28),lastPhaserPoint=list(struct.unpack('<2h',self.u.mem_read(self.bases[14],4))),polygons=list(self.polygons.values()),beamColor=list(struct.unpack('<3H',self.u.mem_read(obj+0x222,6))),line=[list(struct.unpack('<2h',self.u.mem_read(obj+off,4)))for off in [0x23a,0x23e]],events=self.events)
  return out

def fixture(source):
 o=SpockPhaserOracle(source);profiles=[];constructors=[]
 for seed in [0,1,42,1992]:
  for direction in [-1,1]:
   for depth in [1,3,8]:
    state=dict(current=7,seed=seed,now=10000,x=320,y=120,present=seed%2,direction=direction,asyncCapable=seed%2,depth=depth,soundAvailable=seed!=1,viewport=[0,0,640,480],quantizedColor=[8000,9000,10000],figureBottom=360,marginY=123,blocked=0,drawingBlocked=0)
    o.prepare(state);profile=dict(input=state.copy(),constructor=o.output(),steps=[])
    for i in range(1000):
     o.events=[];o.input['now']=10000+i*100;o.call(0x2146,[0,0xa000],8);output=o.output();profile['steps'].append(dict(now=o.input['now'],output=output))
     if output['current']==13:break
    else:raise RuntimeError('Bounded phaser trajectory did not complete')
    profiles.append(profile)
 for viewport in [[0,0,640,480],[10,20,650,500],[-100,-20,540,460]]:
  for direction in [-1,1]:
   for present in [0,1]:
    for soundAvailable in [False,True]:
     for depth in [1,3,4,8]:
      state=dict(current=7,seed=0x12345678,now=10000,x=320,y=120,present=present,direction=direction,asyncCapable=0,depth=depth,soundAvailable=soundAvailable,viewport=viewport,quantizedColor=[8000,9000,10000],figureBottom=360,marginY=123,blocked=0,drawingBlocked=0)
      o.prepare(state);constructors.append(dict(input=state.copy(),output=o.output()))
 for asyncCapable in [0,1]:
  for present in [0,1]:
   for soundAvailable in [False,True]:
    state=dict(current=7,seed=42,now=10000,x=320,y=120,present=present,direction=-1,asyncCapable=asyncCapable,depth=8,soundAvailable=soundAvailable,viewport=[10,20,650,500],quantizedColor=[500,15000,25000],figureBottom=500,marginY=123,blocked=0,drawingBlocked=0)
    o.prepare(state);profile=dict(input=state.copy(),constructor=o.output(),steps=[])
    for i in range(1000):
     o.events=[];o.input['now']=10000+i*50;o.call(0x2146,[0,0xa000],8);output=o.output();profile['steps'].append(dict(now=o.input['now'],output=output))
     if output['current']==13:break
    else:raise RuntimeError('Bounded secondary phaser trajectory did not complete')
    profiles.append(profile)
 return dict(sourceHashes=HASHES,routines=['SPOCK8:16cd/1a13/2146/2311/2e06','SPOCK5:29d2 cloud geometry'],contracts=['Successful canvas allocation; original placement, constructor RNG, polygon points and all controller arithmetic execute','Polygon bounds use min/max without endpoint expansion, a declared XPolygon geometry service','Canvas commands are recorded, not rasterized; native GDI endpoints, clipping and ternary ROP excluded','Palette ColorToIndex/IndexToColor roundtrip returns the supplied quantizedColor; arbitrary native palette matching is unqualified','Transport is a recorded helper contract; whole-scene shared clocks/RNG and dirty-region graphics remain separate'],constructors=constructors,profiles=profiles)

if __name__=='__main__':
 import argparse,gzip
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raw=(json.dumps(fixture(a.source),separators=(',',':'))+'\n').encode();a.output.write_bytes(gzip.compress(raw,mtime=0)if a.output.suffix=='.gz'else raw)
