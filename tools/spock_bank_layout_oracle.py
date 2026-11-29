#!/usr/bin/env python3
"""Original Spock bank sizing, padding, draws and mirroring; raster is a sink."""
from pathlib import Path
import argparse,hashlib,struct,json
from spock_effects_oracle import SpockEffectsOracle,HASHES
from adextract import extract
from adstartrek import bitmap_data,resource_classes
class SpockBankLayoutOracle(SpockEffectsOracle):
 def __init__(self,source):
  super().__init__(source,(1,3,4,5,12,13,15));self.execute_segments=[1,3,4,5];self.ainfo={};self.images={};self.hashes=dict(HASHES)
  for name in['ST_RESDB.DLL','SPOCK.AD']:
   path=Path(source)/name;self.hashes[name]=hashlib.sha256(path.read_bytes()).hexdigest();_,rs=extract(path);cl=resource_classes(rs)
   for r in rs:
    if cl.get(r.type)=='AINF':
     n=struct.unpack_from('<H',r.data,10)[0]
     for i in range(n):self.ainfo[r.id+i]=list(struct.unpack_from('<4h',r.data,14+i*8))
  for name in['ST_SVGA.DLL','ST_MASKS.DLL','SPOCK.AD']:
   path=Path(source)/name;self.hashes[name]=hashlib.sha256(path.read_bytes()).hexdigest();_,rs=extract(path);cl=resource_classes(rs)
   for rid,rows in bitmap_data(rs).items():
    for r,im,d in rows:
     k='mask'if cl.get(r.type)=='MICT'or name=='ST_MASKS.DLL'else'color'
     if k=='color'and cl.get(r.type)=='QICT'and(rid,k)in self.images:continue
     self.images[rid,k]=list(im.size)
  self.u.mem_write(0x98000,struct.pack('<HH',0,0x9810))
  for slot,n in[(0,'noop'),(4,'handle-allocate'),(12,'handle-data'),(20,'noop')]:self.u.mem_write(0x98100+slot,struct.pack('<HH',*self.trap(n)))
  for slot in[0,0x44,0x48,0x90]:self.u.mem_write(0xb1000+slot,struct.pack('<HH',*self.trap('bank-canvas:'+str(slot))))
  self.u.mem_write(0x97000,struct.pack('<HH',0,0xb100))
 def hook(self,u,address,size,extra):
  n=self.traps.get(address);a=self.args;p=self.pointer
  if address==self.bases[5]+0x357 and getattr(self,'sizing',False):self.u.emu_stop();return
  if address==0:raise RuntimeError('Forbidden null bank virtual call')
  if n and 'XImage@0$bctr' in n:self.ret(0x97000000)
  elif n and 'XHandle@0$bctr' in n:self.ret(0x98000000)
  elif n=='handle-data':self.ret(0x99000000)
  elif n in['handle-allocate','noop']:self.ret()
  elif n and 'XArtDatabase@0GetBounds' in n:
   ar=a(6);self.put_rect(p(ar[4:6]),self.ainfo[ar[2]+ar[3]]);self.ret()
  elif n and ('XImage@0LoadImage' in n or 'XImage@0LoadMask' in n):
   ar=a(4);self.active=(ar[2]+ar[3],'mask'if'LoadMask'in n else'color');self.ret()
  elif n and 'XImage@0GetBounds' in n:self.put_rect(p(a(4)[2:4]),[0,0,*self.images[self.active]]);self.ret()
  elif n=='_InsetXRect':
   ar=a(4);q=p(ar[:2]);x,y=[v if v<32768 else v-65536 for v in ar[2:4]];l,t,r,b=self.rect(q);self.put_rect(q,[l+x,t+y,r-x,b-y]);self.ret()
  elif n and 'CalcMemoryNeeded' in n:self.ret(0)
  elif n and 'XObject@0$bnew$qui' in n:
   length=a(1)[0];q=self.objectHeap;self.objectHeap+=(length+15)//16*16
   if self.objectHeap>=0xe0000:raise RuntimeError('Bounded bank object heap exhausted')
   self.u.mem_write(q,bytes(length));self.ret(q//16<<16)
  elif n and 'Sprite@0ISprite' in n:
   ar=a(14);self.events.append(['sprite-init',self.rect(p(ar[4:6])),self.rect(p(ar[8:10])),self.rect(p(ar[10:12]))]);self.ret()
  elif n and 'FlipCanvas' in n:
   ar=a(6);self.events.append(['flip',p(ar[:2]),self.rect(p(ar[2:4])),*ar[4:6]]);self.ret()
  elif n and n.startswith('bank-canvas:'):
   if n=='bank-canvas:144':
    ar=a(6);self.events.append(['draw',p(ar[:2]),*self.active,self.images[self.active],self.rect(p(ar[4:6]))])
   self.ret()
  else:super().hook(u,address,size,extra)
 def run(self,c):
  self.reset(dict(seed=1,now=0,depth=8,x=0,y=0,facing=0,viewport=[640,480],size=[0,0]));self.word(self.bases[12],c['align']);self.u.mem_write(0xa0000,bytes(512));self.u.mem_write(0x99000,bytes(4096));self.events=[]
  args=[c['base'],c['first'],c['last'],0,0xb000,c['pad'],c['mirror'],0,0,0,0x9100]
  self.call(0x166,args,3);maximum=self.rect(0x91000)
  insets=[maximum[2]//4,maximum[3]//4]if c.get('quarter')else c['insets']
  args=[c['base'],c['first'],c['last'],0,0xb000,c['pad'],c['mirror'],*insets,0,0x9100]
  self.call(0x166,args,3);bounds=self.rect(0x91000)
  args=[0,0xa000,c['base'],c['first'],c['last'],0,0xb000,c['pad'],c['mirror'],*insets]
  self.call(0x372,args,3)
  return dict(maximum=maximum,insets=insets,bounds=bounds,rects=[self.rect(0x99000+i*8)for i in range(c['last']-c['first']+1)],events=self.events)
 def sizing_profile(self):
  self.reset(dict(seed=1,now=0,depth=8,x=0,y=0,facing=0,viewport=[640,480],size=[0,0]));self.sizing=True
  for r,v in[(self.reg.UC_X86_REG_CS,self.bases[5]//16),(self.reg.UC_X86_REG_IP,0x1a1),(self.reg.UC_X86_REG_DS,self.bases[15]//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678)]:self.u.reg_write(r,v)
  self.u.emu_start(self.bases[5]+0x1a1,0xfffff,count=500000,timeout=1000000);self.sizing=False
  if self.u.reg_read(self.reg.UC_X86_REG_CS)!=self.bases[5]//16 or self.u.reg_read(self.reg.UC_X86_REG_IP)!=0x357 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xfef0 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original memory sizing region/ABI bound')
  return dict(align=self.read(self.bases[12]),capacity=self.rect(self.bases[13]+0x6c),maximum=[self.read(self.bases[13]+0x74),self.read(self.bases[13]+0x76)])
 def constructor(self,c):
  self.reset(dict(seed=1,now=0,depth=c.get('depth',8),x=320,y=120,facing=-1,viewport=[640,480],size=[0,0]));self.word(self.bases[12],c['align']);self.objectHeap=0xd0000;self.events=[];self.u.mem_write(self.bases[13]+0x54,struct.pack('<HH',0,0xb000))
  if c['kind']=='lyre':
   self.call(0x372,[0,0xd200,3300,0,1,0,0xb000,0,0,0,0],3);self.u.mem_write(self.bases[13]+0x1c,struct.pack('<HH',0,0xd200));self.events=[]
  self.call({'flower':0x140a,'lyre':0xd49,'horta':0x38b,'nomad':0x2d5b}[c['kind']],[0,0xa000],4)
  return dict(events=self.events)

def fixture(source):
 b=SpockBankLayoutOracle(source);rows=[]
 for align in[0,1]:
  for pad in[0,1]:
   for base,first,last,mirror,insets,quarter in[(3200,0,9,0,[0,0],False),(3200,0,9,1,[0,0],False),(3215,0,3,0,[0,0],False),(3220,0,6,0,[0,0],False),(3230,0,7,0,[0,0],False),(3245,0,21,0,[0,0],False),(3270,0,11,0,[0,0],False),(3300,0,1,0,[0,0],False),(3302,0,0,0,[0,0],False),(3000,6,6,0,[0,0],True),(3310,0,0,0,[0,0],False),(1640,0,2,0,[-28 if align else -25,-12],False)]:
    c=dict(base=base,first=first,last=last,align=align,pad=pad,mirror=mirror,insets=insets,quarter=quarter);rows.append(dict(input=c,output=b.run(c)))
 return dict(sourceHashes=b.hashes,routines=['SPOCK3:0166 max/estimated storage,3:0372 bank construction,original1 copy helpers'],
  contracts=['Actual original AINF frame bounds supplied to GetBounds; selected SICT/MICT DIB sizes supplied to XImage service','Original frame stacking/padding/insets/FlipCanvas requests execute; canvas allocation and image drawing are recorded sinks','Quarter Nomad insets derive from original padded maximum, not intrinsic bitmap width','Source5:01a1–0357 sizing caller executes inline3:0166 for all eight banks; both flag states remain explicit fixture inputs'],rows=rows,sizing=b.sizing_profile(),constructors=[dict(input=c,output=b.constructor(c))for align in[0,1]for kind,depth in[('flower',8),('lyre',8),('horta',8),('nomad',8),('nomad',1)]for c in[dict(align=align,kind=kind,depth=depth)]])

def metadata(proof):
 def bank(base,first,last,mirror=0):
  return json.loads(json.dumps(next(r['output']for r in proof['rows']if r['input']==dict(base=base,first=first,last=last,align=1,pad=0,mirror=mirror,insets=[0,0],quarter=False))))
 banks={str(i):bank(*args)for i,args in enumerate([(3200,0,9),(3200,0,9,1),(3215,0,3),(3220,0,6),(3230,0,7),(3245,0,21),(3270,0,11),(3300,0,1)])}
 for record in banks.values():
  record['canvas']=next(e[1]for e in record['events']if e[0]=='canvas-init');del record['events']
 sprites={}
 for record in proof['constructors']:
  if record['input']['align']!=1:continue
  kind=record['input']['kind'];kind='nomad-low'if kind=='nomad'and record['input']['depth']<4 else kind;events=record['output']['events'];entry=next(e for e in events if e[0]=='sprite-init')
  sprites[kind]=dict(kind='sprite-init',sprite=kind,image=True,mask=True,imageRect=entry[1],maskRect=entry[2],capacity=entry[3],background=True)
 sprites['figure']=dict(kind='sprite-init',sprite='figure',image=True,mask=True,imageRect=[0,0,10,10],maskRect=[0,0,10,10],capacity=proof['sizing']['capacity'],background=True)
 horta=next(r['output']for r in proof['rows']if r['input']['base']==1640 and r['input']['align']==1 and r['input']['pad']==0)
 return dict(source='Actual5:01a1–0357 sizing and4 constructors with inline3 GetBounds/bank construction; canvas/raster services explicit',
             initializedPaddingFlag=1,bankAlignment=8,figureCapacity=proof['sizing']['capacity'][2:],maximum=proof['sizing']['maximum'],sprites=sprites,banks=banks,
             hortaFrames=[dict(w=r[2]-r[0],h=r[3]-r[1])for r in horta['rects']],hortaInsets=horta['insets'],nomadDimensions=[26,104],nomadCanvas=[32,104])

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--metadata',type=Path);a=p.parse_args();proof=fixture(a.source);a.output.write_text(json.dumps(proof,separators=(',',':'))+'\n')
 if a.metadata:a.metadata.write_text(json.dumps(metadata(proof),indent=2)+'\n')
