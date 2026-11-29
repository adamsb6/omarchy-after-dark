#!/usr/bin/env python3
"""Original Spock sprite construction/layering and shared saved-storage geometry.

Bounded original constructors expose ISprite/AddSprite arguments. Shared51/47/49
then qualify storage geometry and actual list/paint order, with canvas allocation
and virtual raster calls supplied as services. No native pixels are inferred.
"""
import argparse
import json
from pathlib import Path
import struct
from background_validate_oracle import BackgroundOracle
from ne16 import NE
from spock_remaining_ctor_oracle import HASHES
from spock_remaining_ctor_oracle import SpockRemainingCtorOracle
from spock_nomad_ctor_oracle import SpockNomadCtorOracle
from spock_lyre_ctor_oracle import SpockLyreCtorOracle
from spock_ctor_oracle import SpockCtorOracle
from spock_sprite_oracle import SpockSpriteOracle
class CaptureArguments:
 def hook(self,u,address,size,extra):
  if not self.bootstrap:
   self.bootstrap=True;self.u.mem_write(self.bases[13]+0x54,struct.pack('<HH',0,0x9900))
  for seg,off,name in[(4,0x38b,'horta'),(4,0xd49,'lyre'),(4,0x140a,'flower'),(4,0x1a16,'poof'),(4,0x2d5b,'nomad')]:
   if address==self.bases[seg]+off:self.active='nomad-low'if name=='nomad'and self.input['depth']<4 else name
  n=self.traps.get(address)
  if n and ('Sprite@0ISprite' in n or 'Background@0AddSprite' in n):
   a=self.args(14 if 'ISprite'in n else 8);ptr=lambda i:a[i]+16*a[i+1];rect=getattr(self,'rect',self.rectangle if hasattr(self,'rectangle')else None)
   if 'ISprite'in n:record=dict(kind='sprite-init',sprite=self.active,image=bool(ptr(2)),mask=bool(ptr(6)),imageRect=rect(ptr(4)),maskRect=rect(ptr(8)),capacity=rect(ptr(10))if ptr(10)else None,background=bool(ptr(12)))
   else:record=dict(kind='add',sprite=self.active,previous=ptr(4),rect=rect(ptr(6)))
   self.captured.append(record)
  return super().hook(u,address,size,extra)

class SavedStorageOracle(BackgroundOracle):
 def __init__(self,source):
  super().__init__(source);self.obj=self.alloc(128);self.saved=self.alloc(4);self.temps=self.alloc(32);self.putptr(self.saved,self.canvas_table)
 def value(self,n):
  self.ret();self.u.reg_write(self.reg.UC_X86_REG_AX,n&65535);self.u.reg_write(self.reg.UC_X86_REG_DX,n>>16)
 def hook(self,u,address,size,extra):
  n=self.traps.get(address)
  if n=="('internal', 29, 0)":self.value((self.region>>4)<<16|(self.region&15))
  elif n=="('internal', 25, 0)":self.value((self.saved>>4)<<16|(self.saved&15))
  elif n=="('internal', 25, 153)":self.capacity=self.rect(self.linear(self.args(7),2));self.ret()
  else:super().hook(u,address,size,extra)
 def output(self):
  return dict(rect=self.rect(self.obj+0x28),savedRect=self.rect(self.obj+0x3c),capacity=self.capacity,flags=list(struct.unpack('<6H',self.u.mem_read(self.obj+0x44,12))))
 def run(self,case):
  self.events=[];self.capacity=None;self.u.mem_write(self.obj,bytes(128));self.putptr(self.lst+4,0);self.putptr(self.lst+8,0);self.word(self.bg+0x32,case['restore']);self.putrect(self.temps,case['imageRect']);self.putrect(self.temps+8,case['capacity']);self.putrect(self.temps+16,case['add'])
  words=[]
  for p in[self.obj,self.canvas if case['image']else 0,self.temps,self.canvas if case['mask']else 0,self.temps,self.temps+8,self.bg]:words.extend(self.pointer(p))
  self.call(51,0x1a0,words);self.putptr(self.obj,self.sprite_table);self.ids[self.obj]=0
  initial=self.output();self.call(47,0x373,[*self.pointer(self.bg),*self.pointer(self.obj),0,0,*self.pointer(self.temps+16)]);added=self.output()
  self.putrect(self.temps+16,case['move']);self.call(51,0x79c,[*self.pointer(self.obj),*self.pointer(self.temps+16)]);moved=self.output();self.call(51,0x910,list(self.pointer(self.obj)));return dict(initial=initial,added=added,moved=moved,committed=self.output())
 def order(self,names):
  self.events=[];self.putptr(self.lst+4,0);self.putptr(self.lst+8,0);self.word(self.bg+0x32,1);self.word(self.bg+0x1c,300);self.word(self.bg+0x1e,300);ptrs=[]
  self.putrect(self.temps,[10,10,20,20])
  for i,name in enumerate(names):
   p=self.alloc(128);ptrs.append(p);self.ids[p]=i;self.putptr(p,self.sprite_table);self.putptr(p+0xc,self.bg);self.word(p+0x46,1)
   self.call(47,0x373,[*self.pointer(self.bg),*self.pointer(p),0,0,*self.pointer(self.temps)])
  forward=[];p=self.linear(struct.unpack('<2H',self.u.mem_read(self.lst+4,4)))
  while p:
   if len(forward)>=len(names):raise RuntimeError('Original sprite list cycle')
   forward.append(names[self.ids[p]]);p=self.linear(struct.unpack('<2H',self.u.mem_read(p+4,4)))
  self.events=[];self.call(47,0xb23,list(self.pointer(self.bg)))
  paint=[names[e['id']]for e in self.events if e.get('kind')=='sprite'and e.get('slot')in[8,12]]
  return dict(forward=forward,paint=paint)

class FigureLayoutCapture(CaptureArguments,SpockRemainingCtorOracle):
 def hook(self,u,address,size,extra):
  if address==self.bases[5]+0xa4b:self.u.emu_stop();return
  name=self.traps.get(address)
  if name=='internal:9:0057':self.ret();return # Progress-dialog service only.
  if name and 'IOffScreenCanvas' in name:
   a=self.args(7);p=a[0]+16*a[1];globals=self.bases[13]
   role=next((label for off,label in[(0x5c,'scratch'),(0x60,'white'),(0x64,'snapshot')]if p==self.read(globals+off)+16*self.read(globals+off+2)),None)
   self.captured.append(dict(kind='canvas-init',canvas=role,rect=self.rect(a[2]+16*a[3]),depth=a[6]))
  super().hook(u,address,size,extra)
 def run(self,state):
  self.reset(state);self.bootstrap=False;self.active='figure';self.captured=[];p=self.bases[13]
  self.u.mem_write(p+0x58,struct.pack('<HH',0,0xa000));self.put_rect(p+0x6c,state['capacity']);self.word(p,1000)
  self.u.mem_write(0xeeff4,self.ne.segs[14]['data'][0x1b8:0x1c0])
  for r,v in[(self.reg.UC_X86_REG_CS,self.bases[5]//16),(self.reg.UC_X86_REG_IP,0x8b1),(self.reg.UC_X86_REG_DS,self.bases[15]//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xe000),(self.reg.UC_X86_REG_BP,0xf000),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678)]:self.u.reg_write(r,v)
  self.u.emu_start(self.bases[5]+0x8b1,0xfffff,count=100000,timeout=1000000)
  if self.u.reg_read(self.reg.UC_X86_REG_CS)!=self.bases[5]//16 or self.u.reg_read(self.reg.UC_X86_REG_IP)!=0xa4b or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xe000 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Figure/canvas region instruction/ABI limit')
  return self.captured

def fixture(source):
 source=Path(source);constructors=[]
 base=dict(kind='meld',current=8,seed=1992,now=10000,x=320,y=120,facing=-1,direction=-1,present=1,asyncCapable=1,soundAvailable=True,marginX=88,marginY=123,depth=8,viewport=[640,480],viewport4=[0,0,640,480],canvasBounds=[0,0,40,40],size=[44,60],legacyDirection='toward-target')
 for cls,state in[(SpockRemainingCtorOracle,base),(SpockNomadCtorOracle,base|dict(current=12)),(SpockNomadCtorOracle,base|dict(current=12,depth=1)),(SpockLyreCtorOracle,base|dict(kind='lyre',current=4,viewport=[0,0,640,480])),(SpockCtorOracle,base|dict(kind='meld',current=3,viewport=[0,0,640,480]))]:
  o=type('Capture',(CaptureArguments,cls),{})(source);o.captured=[];o.active='unknown';o.bootstrap=False;o.run(state);constructors.extend(o.captured)
 dimensions=SpockSpriteOracle(source).dimensions
 capacity=[0,0,max(dimensions[3215+i][0]for i in range(4))+5,max(dimensions[3215+i][1]for i in range(4))+20]
 figure=FigureLayoutCapture(source);constructors=figure.run(base|dict(capacity=capacity))+constructors
 module=figure.ne;shared=NE(source/'AD_MOD.DLL')
 dispatch={}
 for segment,vt,name in[(5,0x2d2c,'figure'),(4,0x37c3,'horta'),(4,0x379f,'lyre'),(4,0x3739,'flower'),(4,0x3715,'poof'),(4,0x36f1,'nomad')]:
  slots={}
  for slot in[8,12,16,24,32]:
   target=module.relocs[segment-1][vt+slot]
   slots[str(slot)]=dict(module='SPOCK',segment=target[1],offset=target[2])if target[0]=='internal'else dict(module='AD_MOD',segment=shared.entries[target[2]][0],offset=shared.entries[target[2]][1])
  dispatch[name]=slots
 oracle=SavedStorageOracle(source/'AD_MOD.DLL');rows=[]
 for name,image,capacity,added in[('figure',[0,0,10,10],[0,0,88,123],[0,0,10,10]),('horta',[0,0,100,48],[0,0,100,48],[-150,208,-50,256]),('lyre',[0,0,26,55],[0,0,26,55],[640,480,666,535]),('flower',[0,0,44,60],[0,0,44,60],[234,160,278,220]),('poof',[0,0,80,70],[0,0,80,70],[0,0,10,10]),('nomad',[0,0,28,104],[0,0,54,208],[640,480,668,584]),('nomad-low',[0,0,27,115],[0,0,27,115],[640,480,667,595])]:
  for restore in[0,1]:
   for move in[[100,200,150,280],[-30,-40,20,40],[0,0,0,0],added]:
    case=dict(sprite=name,imageRect=image,capacity=capacity,add=added,move=move,image=int(name!='poof'),mask=int(name!='poof'),restore=restore);rows.append(dict(input=case,output=oracle.run(case)))
 orders=[dict(added=names,output=oracle.order(names))for names in[['figure','horta'],['figure','lyre'],['figure','flower'],['figure','nomad'],['figure','flower','poof']]]
 return dict(sourceHashes=HASHES,contracts=['ActualSpock ctor arguments with explicit nonzero Background service; source6 callsites allpreviousNULL','Actual5:08b1–0a4b figure/canvas caller region, originalintrinsic torso3215..18 bounds +5/+20; progress service only','ActualAD_MOD51:01a0,47:0373,51:079c/0910 savedgeometry and49 list +47 validation/paint dispatch','Canvas allocation/raster/region services supplied; no native GDI pixel or fullscene qualification','Vtable slots resolved from originalNE relocation records; baseDrawPart51:0d0f invokesvirtual8 withclip, slot16base51:0e01 no-op'],constructors=constructors,dispatch=dispatch,storage=rows,orders=orders)

def metadata(proof):
 return dict(source='Original SPOCK constructor ISprite/AddSprite arguments,5:08b1–0a4b,AD_MOD51 storage and47/49 list/paint probes',backgroundMaximum=[300,300],
  sprites={r['sprite']:r for r in proof['constructors']if r['kind']=='sprite-init'},
  canvases={r['canvas']:r['rect']for r in proof['constructors']if r['kind']=='canvas-init'},dispatch=proof['dispatch'],orders=proof['orders'])

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--metadata',type=Path);a=p.parse_args();proof=fixture(a.source);a.output.write_text(json.dumps(proof,separators=(',',':'))+'\n')
 if a.metadata:a.metadata.write_text(json.dumps(metadata(proof),indent=2)+'\n')
