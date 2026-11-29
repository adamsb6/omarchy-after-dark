#!/usr/bin/env python3
"""Bounded original SPACE15 sky oracle; optional Unicorn, original media read-only.

Original cloud geometry/RNG and star controller execute unmodified. Heap,
art loading, palette and canvas services are explicit in-memory contracts.
No Windows/host API runs. The forced-layout mode substitutes only rand()'s
returned selector/placement values to exercise all2048 original layout paths.
Default component seed is applied before sky preparation, not claimed to be
an original whole-module startup seed. Timer requests advance50ms for one star
per call; original100ms machine-dependent overdraw is qualified separately.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from adextract import extract
from adstartrek import animation_groups,bitmap_data,resource_classes
from adspace import SPACE_SHA256
from ne16 import NE
from unicorn import Uc,UC_ARCH_X86,UC_MODE_16,UC_HOOK_CODE,UC_HOOK_INTR
from unicorn.x86_const import *

HASHES={'SPACE.AD':SPACE_SHA256,'AD_MOD.DLL':'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'}


class SpaceSky:
 def __init__(self,source,seed=1992,width=640,height=480,nebulae=3):
  for name,digest in HASHES.items():
   if hashlib.sha256((source/name).read_bytes()).hexdigest()!=digest:raise ValueError('Unqualified original '+name)
  if not(0<=seed<=65535 and 320<=width<=4096 and 320<=height<=4096 and 0<=nebulae<=10):raise ValueError('Bounded original viewport/controls required')
  self.m=NE(source/'SPACE.AD');self.a=NE(source/'AD_MOD.DLL');_,resources=extract(source/'SPACE.AD')
  self.art=bitmap_data(resources);self.classes=resource_classes(resources);self.groups=animation_groups(resources,self.classes,{str(k):{}for k in self.art})
  self.bitmaps={str(rid):next((im for r,im,d in variants if self.classes.get(r.type)=='SICT'),variants[0][1])for rid,variants in self.art.items()}
  self.bounds={};self.palettes={};self.images={};self.events=[];self.surfaces={};self.clock=0;self.nebulae=nebulae;self.width=width;self.height=height;self.forced=None;self.draws=[]
  self.rawpal={}
  for r in resources:
   if self.classes.get(r.type)=='PAL':
    _,count=struct.unpack_from('<2H',r.data);self.rawpal[r.id]=[[v*257 for v in r.data[4+i*4:7+i*4]]for i in range(count)]
  self.u=Uc(UC_ARCH_X86,UC_MODE_16);self.u.mem_map(0,0x100000);self.u.reg_write(UC_X86_REG_FPCW,0x037f);self.u.reg_write(UC_X86_REG_FPTAG,0xffff)
  self.bases={};position=0x10000
  for sg,record in enumerate(self.m.segs,1):self.bases[sg]=position;self.u.mem_write(position,record['data']);position+=(len(record['data'])+4095)//4096*4096
  self.traps={};self.external={};self.variables={};self.heap=0x80000
  for sg,record in enumerate(self.m.segs,1):
   if not record['flags']&0x100:continue
   at=record['offset']+record['size']
   for k in range(self.m.u16(at)):
    width_,flags,offset,_,_=struct.unpack_from('<BB3H',self.m.b,at+2+8*k);target=self.m.relocs[sg-1][offset]
    if target[0]=='internal':resolved=(target[2],self.bases[target[1]]//16)
    elif target[0]=='entry':seg,off=self.m.entries[target[1]];resolved=(off,self.bases[seg]//16)
    elif target[0]=='ordinal':
     name=self.a.names.get(target[2],str(target))if target[1]=='AD_MOD'else str(target)
     if 'their'in name:
      if name not in self.variables:self.variables[name]=0x70000+len(self.variables)*16
      resolved=self.ptr(self.variables[name])
     else:resolved=self.trap(name)
    elif target[0]=='osfixup':continue
    else:raise ValueError(target)
    seen=set()
    while offset!=65535:
     if offset in seen:raise RuntimeError('Relocation cycle')
     seen.add(offset);address=self.bases[sg]+offset
     if width_==2:self.word(address,resolved[1])
     elif width_==3:self.u.mem_write(address,struct.pack('<2H',*resolved))
     elif width_==5:self.word(address,resolved[0])
     else:raise ValueError(width_)
     if flags&4:break
     offset=struct.unpack_from('<H',record['data'],offset)[0]
  for sg,offset,name in[(1,3094,'setjmp'),(27,0,'catchptr'),(27,57,'catchpop')]:self.traps[self.bases[sg]+offset]=name
  self.canvas=self.alloc(4);self.vtable=self.alloc(192);self.u.mem_write(self.canvas,struct.pack('<2H',*self.ptr(self.vtable)))
  for slot in range(0,192,4):self.u.mem_write(self.vtable+slot,struct.pack('<2H',*self.trap('canvas-'+str(slot))))
  self.u.hook_add(UC_HOOK_CODE,self.hook);self.u.hook_add(UC_HOOK_INTR,lambda *args:(_ for _ in()).throw(RuntimeError('Forbidden interrupt')))
  self.u.reg_write(UC_X86_REG_DS,self.bases[30]//16);self.u.reg_write(UC_X86_REG_SS,0xe000)
  self.obj=self.call(15,0,[0,0]);r=self.alloc(8);self.putrect(r,[0,0,width,height]);self.call(15,0x364,[*self.ptr(self.obj),*self.ptr(self.canvas),*self.ptr(r)]);self.call(1,0x408,[seed])
  for _ in range(22):self.call(15,0x6b5,self.ptr(self.obj));self.call(15,0x7dc,self.ptr(self.obj))
  if self.read(self.obj+4)!=2:raise RuntimeError('Original preparation did not finish')
  self.surfaces={self.read(self.obj+0x38+4*i)+16*self.read(self.obj+0x3a+4*i):50+i for i in range(10)}
 def ptr(self,p):return p&15,p>>4
 def far(self,p):return(p&15)|((p>>4)<<16)
 def linear(self,args,i=0):return args[i]+16*args[i+1]
 def read(self,p):return struct.unpack('<H',self.u.mem_read(p,2))[0]
 def word(self,p,v):self.u.mem_write(p,struct.pack('<H',v&65535))
 def rect(self,p):return list(struct.unpack('<4h',self.u.mem_read(p,8)))
 def putrect(self,p,r):self.u.mem_write(p,struct.pack('<4H',*(v&65535 for v in r)))
 def alloc(self,count=16):
  p=self.heap;self.heap+=(count+15)//16*16
  if self.heap>=0xd0000:raise RuntimeError('Private heap budget exhausted')
  return p
 def trap(self,name):
  if name not in self.external:
   offset=0x100+8*len(self.external);self.external[name]=offset;self.traps[0xf0000+offset]=name
  return self.external[name],0xf000
 def ret(self,value=0,cleanup=0):
  u=self.u;sp=u.reg_read(UC_X86_REG_SP);at=16*u.reg_read(UC_X86_REG_SS)+sp;off,seg=struct.unpack('<2H',u.mem_read(at,4));u.reg_write(UC_X86_REG_SP,sp+4+cleanup)
  for reg,v in[(UC_X86_REG_AX,value&65535),(UC_X86_REG_DX,(value>>16)&65535),(UC_X86_REG_CS,seg),(UC_X86_REG_IP,off)]:u.reg_write(reg,v)
 def hook(self,u,address,size,_):
  if address==0xf0000:u.emu_stop();return
  if address==self.bases[1]+0x440 and self.forced is not None:
   at=16*u.reg_read(UC_X86_REG_SS)+u.reg_read(UC_X86_REG_SP);ip=self.read(at);value={0xf22:self.forced[0],0x1087:0,0x10bc:0,0x14d5:self.forced[1]}.get(ip)
   if value is None:raise RuntimeError('Unexpected forced rand caller')
   self.draws.append(ip);u.reg_write(UC_X86_REG_AX,value);u.reg_write(UC_X86_REG_DX,0)
  name=self.traps.get(address)
  if name is None:
   if not any(self.bases[s]<=address<self.bases[s]+len(self.m.segs[s-1]['data'])for s in[1,15]):raise RuntimeError(('Unqualified code',hex(address)))
   return
  at=16*u.reg_read(UC_X86_REG_SS)+u.reg_read(UC_X86_REG_SP)+4;args=list(struct.unpack('<16H',u.mem_read(at,32)));p=self.linear(args)
  if name=='@XObject@0$bnew$qui':self.ret(self.far(self.alloc(args[0])))
  elif name=='@XObject@0$bctr$qv':self.ret(self.far(p or self.alloc()))
  elif name=='@PortableModule@0GetControlValue$qs':self.ret(self.nebulae*10 if args[0]==2 else 0)
  elif name=='@XCanvas@0GetDepth$qv':self.ret(8)
  elif name=='@XArtDatabase@0GetBounds$qssn5XRect':self.putrect(self.linear(args,4),self.groups[str(args[2])]['frameRects'][str(args[2]+args[3])]);self.ret(1)
  elif name=='_ZeroBaseXRect':r=self.rect(p);self.putrect(p,[0,0,r[2]-r[0],r[3]-r[1]]);self.ret()
  elif name=='_EmptyXRect':r=self.rect(p);self.ret(int(r[2]<=r[0]or r[3]<=r[1]))
  elif name=='_SetXRect':self.putrect(p,args[2:6]);self.ret()
  elif name=='_OffsetXRect':
   r=self.rect(p);dx,dy=[v if v<32768 else v-65536 for v in args[2:4]];self.putrect(p,[r[0]+dx,r[1]+dy,r[2]+dx,r[3]+dy]);self.ret()
  elif name=='_SectXRect':
   a,b=self.rect(p),self.rect(self.linear(args,2));r=[max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])];valid=r[0]<r[2]and r[1]<r[3];self.putrect(self.linear(args,4),r if valid else[0]*4);self.ret(int(valid))
  elif name in['@XImage@0$bctr$qv','@WinOffScreenCanvas@0$bctr$qv','@XPalette@0$bctr$qv']:
   p=p or self.alloc(1600 if'Palette'in name else 16);self.u.mem_write(p,struct.pack('<2H',*self.ptr(self.vtable)));self.ret(self.far(p))
  elif name=='@WinOffScreenCanvas@0IOffScreenCanvas$qnx5XRectnx7XCanvass':self.bounds[p]=self.rect(self.linear(args,2));self.ret()
  elif name=='canvas-76':self.putrect(self.linear(args,2),self.bounds.get(p,[0,0,self.width,self.height]));self.ret()
  elif name in['@XImage@0LoadImage$qss','@XImage@0LoadMask$qss']:self.images[p]=str(args[2]+args[3]);self.ret(1)
  elif name=='@XImage@0GetBounds$qn5XRect':im=self.bitmaps[self.images[p]];self.putrect(self.linear(args,2),[0,0,im.width,im.height]);self.ret()
  elif name=='@XPalette@0LoadById$qs':self.palettes[p]=[rgb[:]for rgb in self.rawpal[args[2]]];self.ret(1)
  elif name=='@XPalette@0SetPaletteSize$qus':self.palettes[p]=(self.palettes[p]+[[0]*3]*args[2])[:args[2]];self.ret()
  elif name=='@XPalette@0SetPaletteEntry$qsnx9XRGBColor':self.palettes[p][args[2]]=list(struct.unpack('<3H',u.mem_read(self.linear(args,3),6)));self.ret()
  elif name=='@XPalette@0RotatePalette$qsss':
   start,count,shift=args[2:5];shift=shift if shift<32768 else shift-65536;old=self.palettes[p][:]
   for i in range(count):self.palettes[p][(start+(i+shift)%count)%len(old)]=old[(start+i)%len(old)]
   self.ret()
  elif name=='canvas-148':self.events.append(dict(kind='imagePalette',bitmap=self.images[self.linear(args,2)],rect=self.rect(self.linear(args,4)),colours=self.palettes[self.linear(args,6)][:]));self.ret()
  elif name=='@XCanvas@0CopyPixels$qn7XCanvasnx5XRectt2':self.events.append(dict(kind='copy',fromCanvas=self.linear(args,2),source=self.rect(self.linear(args,4)),rect=self.rect(self.linear(args,6))));self.ret()
  elif name=='@XCanvas@0CopyPixelsMask$qn7XCanvast1nx5XRectt3t3':self.events.append(dict(kind='copyMask',source=self.rect(self.linear(args,6)),maskRect=self.rect(self.linear(args,8)),rect=self.rect(self.linear(args,10))));self.ret()
  elif name=='@XCanvas@0FlipCanvas$qnx5XRectss':self.events.append(dict(kind='flip',canvas=p,xy=args[4:6]));self.ret()
  elif name=='@XTimer@0GetMilliseconds$qv':self.clock+=50;self.ret(self.clock)
  elif name in['canvas-0','canvas-68','canvas-72','canvas-36','canvas-96','canvas-144','catchptr','catchpop','@POPFARCATCH$QV']:self.ret()
  elif name in['setjmp','@PUSHFARCATCH$QNQL$V']:self.ret(cleanup=4)
  else:raise RuntimeError(('Unqualified service',name))
 def call(self,sg,offset,args):
  u=self.u;u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(args)),0,0xf000,*args))
  for reg,value in[(UC_X86_REG_SP,0xff00),(UC_X86_REG_BP,0),(UC_X86_REG_CS,self.bases[sg]//16),(UC_X86_REG_IP,offset)]:u.reg_write(reg,value)
  u.emu_start(self.bases[sg]+offset,0xfffff,count=1000000,timeout=1000000)
  if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Instruction/time budget exhausted')
  return u.reg_read(UC_X86_REG_AX)+16*u.reg_read(UC_X86_REG_DX)
 def state(self,stars=False):
  p=self.obj;result=dict(seed=struct.unpack('<I',self.u.mem_read(self.bases[30]+0x544,4))[0],phase=self.read(p+4))
  if stars:result.update(starCount=self.read(p+0x29a),target=self.read(p+0x29c),colour=self.read(p+0x29e),offset=struct.unpack('<h',self.u.mem_read(p+0x298,2))[0])
  else:result['count']=self.read(p+0x8c)
  result['regions']=[self.rect(p+0x90+8*i)for i in range(self.read(p+0x8e))];return result
 def cloud(self):
  p=self.obj;flips={canvas:([self.read(p+8),self.read(p+10)]if rid!=59 else[self.read(p+12)^1,int(bool(self.read(p+14)))])for canvas,rid in self.surfaces.items()}
  self.events.clear();self.call(15,0xf14,self.ptr(p));copies=[]
  for e in self.events:
   if e['kind']=='flip':flips[e['canvas']]=[a^b for a,b in zip(flips[e['canvas']],e['xy'])]
   elif e['kind']=='copy':copies.append(dict(bitmap=self.surfaces[e['fromCanvas']],source=e['source'],rect=e['rect'],flip=flips[e['fromCanvas']][:]))
  return dict(state=self.state(),copies=copies)
 def star(self):
  self.events.clear();self.call(15,0x16b8,self.ptr(self.obj));events=[{k:v for k,v in e.items()if k!='fromCanvas'}for e in self.events if e['kind']!='flip'];return dict(state=self.state(True),events=events)


if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True);options=parser.parse_args()
 oracle=SpaceSky(options.source);initial=oracle.state();rows=[]
 while oracle.read(oracle.obj+4)==2:rows.append(oracle.cloud())
 star_initial=oracle.state(True);stars=[oracle.star()for _ in range(260)]
 options.output.write_text(json.dumps(dict(sourceHashes=HASHES,initial=initial,rows=rows,starInitial=star_initial,stars=stars),separators=(',',':'))+'\n');print(len(rows),'cloud calls;260 individual star calls')
