#!/usr/bin/env python3
"""Execute original Tholian controller branches, ship geometry or a declared timeline.

Hash-qualified originals remain read-only. Original THOLIAN2/3/5/6 arithmetic
executes in bounded private memory; Windows graphics are declared canvas/list
contracts. Branch mode supplies5 helper return values, independently qualifying
module2 sequencing. Geometry mode executes actual5 helpers. Timeline dispatches
actual5 drawing at every declared Validate, with exact list ordering; original
Windows dirty-region selection can execute through --dirty. XDissolve records its blocking
request without advancing the declared clock. These prove source state and
commands, not whole Windows timing, raster or audiovisual synchronization.
Unknown calls, interrupts, code escapes and instruction/time/heap limits fail.
Requires optional Unicorn and the user's original1992 media. No audio plays.
"""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import struct

REPO=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--duration-ms',type=int,default=1200000)
parser.add_argument('--step-ms',type=int,default=50)
parser.add_argument('--seed',type=int,default=0)
parser.add_argument('--mode',choices=['branches','geometry','art','timing','initialize','timeline'],default='branches')
parser.add_argument('--width',type=int,default=640)
parser.add_argument('--height',type=int,default=480)
parser.add_argument('--reset-ms',type=int)
parser.add_argument('--dirty',action='store_true',help='Execute literal original47 dirty dispatch in a bounded sidecar')
parser.add_argument('--summary',action='store_true',help='Store compact full-state digests and samples instead of raw frames')
options=parser.parse_args()
if not 0<=options.seed<=65535 or not 0<=options.duration_ms<=1200000 or not 1<=options.step_ms<=1000:parser.error('Bounded seed/time/step required')
if not 1<=options.width<=4096 or not 1<=options.height<=2160:parser.error('Bounded positive viewport required')
viewport=[0,0,options.width,options.height]
if (options.dirty or options.summary) and options.mode!='timeline':parser.error('--dirty/--summary require timeline mode')
if options.summary and not options.dirty:parser.error('--summary requires qualified --dirty mode')
if options.mode=='timeline' and options.duration_ms//options.step_ms+1>24001:parser.error('At most24,001 bounded timeline callbacks')
SOURCE_HASHES={'THOLIAN.AD': '68ec713409db4250092cce22e08d9afb2f4d71fc36044f5c1f33a8df116fa0f2', 'AD_MOD.DLL': 'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306', 'ST_SND.DLL': '127044f4e7c86ed7b6a024061f80bbd7b153235ded34465ba6b46b095908cd17', 'ST_RESDB.DLL': '6d877ba1d72b901e1f97ad1d3c95bfb42a4edb7653f0b26539fa4b20a5907656'}
for name,expected in SOURCE_HASHES.items():
 if hashlib.sha256((options.source/name).read_bytes()).hexdigest()!=expected:raise ValueError('Unqualified original '+name)
controller_mode=False;timing_mode=False;control_value=50;helper_result=0;controller_calls=[];ship_ptrs=[]
history=deque(maxlen=20);seen_services=set();pending=[];random_calls=[]
from ne16 import NE
from admission import sound_lengths
sound_lengths_ms=sound_lengths(options.source/'ST_SND.DLL')['milliseconds'];sound_ids={}

from unicorn import *
from unicorn.x86_const import *
m=NE(options.source/'THOLIAN.AD');a=NE(options.source/'AD_MOD.DLL');manifest=json.loads((REPO/'all/art/startrek/tholian-web/index.json').read_text())
from adextract import extract
from adstartrek import resource_classes,animation_groups
_,sharedResources=extract(options.source/'ST_RESDB.DLL');sharedGroups=animation_groups(sharedResources,resource_classes(sharedResources),manifest['bitmaps'])
groups=sharedGroups|manifest['groups']
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000)
# Unicorn does not supply the initialized x87 environment of the Windows host.
# An empty tag stack and extended precision make repeated callbacks independent.
u.reg_write(UC_X86_REG_FPCW,0x037f);u.reg_write(UC_X86_REG_FPTAG,0xffff)
base=lambda s:0x10000+(s-1)*0x4000
sel=lambda s:base(s)//16
ww=lambda p,n:u.mem_write(p,struct.pack('<H',n&65535))
rw=lambda p:struct.unpack('<H',u.mem_read(p,2))[0]
ptr=lambda p:(p&15,p>>4)
lin=lambda ar,i=0:ar[i]+16*ar[i+1]
traps={};ext={};vars={};newptr=0x80000;events=[];clock=0;images={};image_masks=set();origin=(0,0);fontCurrent=None;colour=None;gstates=[];threads={}
def alloc(n=1024):
 global newptr
 p=newptr;newptr+=(n+15)//16*16
 if newptr>=0xd0000:raise RuntimeError('Private heap exhausted')
 return p
def trap(name):
 if name not in ext:
  off=0x100+len(ext)*8;ext[name]=off;traps[0xf0000+off]=name
 return ext[name],0xf000
for i,s in enumerate(m.segs,1):u.mem_write(base(i),s['data'])
for i,s in enumerate(m.segs,1):
 if not s['flags']&0x100:continue
 p=s['offset']+s['size']
 for k in range(m.u16(p)):
  width,kind,off,x,y=struct.unpack_from('<BB3H',m.b,p+2+8*k);t=m.relocs[i-1][off]
  if t[0]=='internal':target=(t[2],sel(t[1]))
  elif t[0]=='ordinal':
   name=a.names.get(t[2],str(t)) if t[1]=='AD_MOD' else str(t)
   if name.startswith('@') and 'their' in name:
    if name not in vars:vars[name]=0x70000+len(vars)*32
    target=ptr(vars[name])
   else:target=trap(name)
  elif t[0]=='entry':target=(m.entries[t[1]][1],sel(m.entries[t[1]][0]))
  elif t[0]=='osfixup':continue
  else:raise ValueError(t)
  at=off;seen=set()
  while at!=65535:
   if at in seen:raise RuntimeError('Relocation cycle')
   seen.add(at)
   if width==2:u.mem_write(base(i)+at,struct.pack('<H',target[1]))
   elif width==3:u.mem_write(base(i)+at,struct.pack('<HH',*target))
   elif width==5:u.mem_write(base(i)+at,struct.pack('<H',target[0]))
   else:raise ValueError(width)
   if kind&4:break
   at=struct.unpack_from('<H',s['data'],at)[0]
for s,o,name in [(1,5758,'setjmp'),(8,0,'catchptr'),(8,57,'catchpop')]:traps[base(s)+o]=name
from background_validate_oracle import BackgroundOracle
dirty_oracle=BackgroundOracle(options.source/'AD_MOD.DLL') if options.dirty else None;raw_sprites={};raw_bgs={}
fontmap={};metrics={};sprites={};polygons={};palettes={};rgbIndices={};activePalette=[];regions={};clips={};bounds={};backgrounds={};ds=base(10)
canvas=alloc(4);vt=alloc(512);u.mem_write(canvas,struct.pack('<HH',*ptr(vt)))
for slot in range(0,512,4):u.mem_write(vt+slot,struct.pack('<HH',*trap('canvas-'+str(slot))))
canvasVtable=vt;point=alloc(4);penOrigin=alloc(4);palette=alloc(2048)
def args(n=16):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 return list(struct.unpack('<'+'H'*n,u.mem_read(ss+sp+4,n*2)))
def ret(value=0):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 off,seg=struct.unpack('<HH',u.mem_read(ss+sp,4));u.reg_write(UC_X86_REG_SP,sp+4);u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,value>>16);u.reg_write(UC_X86_REG_CS,seg);u.reg_write(UC_X86_REG_IP,off)
def farvalue(p):return (p&15)|((p>>4)<<16)
def raw_result(raw,result):
 raw.update(rect=result['rect'],next=result['next'],size=result['size'])
 raw.update(zip(['resize','image','move','selected','hidden','restore'],result['flags']))
def raw_setter(p,kind,value=None):
 if not options.dirty:return
 if p not in raw_sprites:return
 raw=raw_sprites[p];bg=raw_bgs[raw['background']]
 assert not raw.get('selected',0)
 op=dict(id=0,kind=kind)
 if value is not None:op['value']=value
 case=dict(maximum=bg['maximum'],restore=bg['restore'],pending=bg['pending'],sprites=[raw],operations=[op],request=dict(rect=[0,0,0,0]))
 result=dirty_oracle.run(case);raw_result(raw,result['sprites'][0]);bg['pending']=result['pending']
def raw_validate(bgptr,request=None):
 bg=raw_bgs[bgptr];order=backgrounds[bgptr]['sprites'];case=dict(maximum=bg['maximum'],restore=bg['restore'],pending=bg['pending'],sprites=[raw_sprites[p] for p in order])
 if request is not None:case['request']=request
 result=dirty_oracle.run(case);bg['pending']=result['pending']
 for p,row in zip(order,result['sprites']):raw_result(raw_sprites[p],row)
 callbacks=[];clip=None
 for event in result['events']:
  if event['kind']=='background':clip=event['rect']
  if event['kind']=='sprite' and event['slot']==16:
   p=order[event['id']]
   if p in [rw(obj+0xa)+16*rw(obj+0xc),rw(obj+0xe)+16*rw(obj+0x10)]:callbacks.append((5,0xe65,[*ptr(p),*ptr(bg['canvas'])]))
 events.append(dict(kind='original-dirty',events=result['events']))
 return callbacks
def hook(_u,address,size,_):
 global fontCurrent,colour,activePalette,clock
 if address==0xf0000:u.emu_stop();return
 if options.mode=='initialize' and address==base(1)+3351:
  sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
  random_calls.append(dict(caller=list(struct.unpack('<2H',u.mem_read(ss+sp,4))),seed=struct.unpack('<I',u.mem_read(ds+0x51e,4))[0]))
 # no text-init hooks
 name=traps.get(address)
 if timing_mode and name and name.startswith('master-'):
  ar=args();kind=name[7:]
  if kind=='reset':controller_calls.append(dict(kind=kind));u.reg_write(UC_X86_REG_CS,sel(2));u.reg_write(UC_X86_REG_IP,0x2aee);return
  event=dict(kind=kind)
  if kind=='speed':event.update(ship=ship_ptrs.index(lin(ar)),value=ar[2])
  if kind=='enterpriseMove':event.update(large=ar[2],due=bool(ar[3]))
  controller_calls.append(event)
  if kind=='palette':u.mem_write(obj+0x36,struct.pack('<I',(clock+200)&0xffffffff))
  ret((clock+150)&0xffffffff if kind=='enterpriseDeadline' else 0);return
 if controller_mode and name and name.startswith('controller-helper-'):
  ar=args();ship=ship_ptrs.index(lin(ar));controller_calls.append(dict(helper=int(name.split('-')[-1]),ship=ship,args=ar[2:3] if int(name.split('-')[-1]) in [0xc64,0x1e57,0x1f73] else [],state=list(struct.unpack('<8H',u.mem_read(lin(ar)+0x62,16)))));ret(helper_result);return
 if controller_mode and name=='controller-enterprise':ret();return
 if controller_mode and name=='@Background@0Validate$qv':controller_calls.append(dict(kind='validate'));ret();return


 if name:seen_services.add(name)
 if name is None:
  if not any(base(s)<=address<base(s)+len(m.segs[s-1]['data']) for s in range(1,15)):raise RuntimeError(('Forbidden code',hex(address),list(history)))
  history.append((u.reg_read(UC_X86_REG_CS),u.reg_read(UC_X86_REG_IP)))
  return
 ar=args()
 if name=='canvas-44':fontCurrent=lin(ar,2);ret()
 elif name=='canvas-28':
  index=ar[2]+ar[3]*65536;colour=rgbIndices.get(index,activePalette[index] if index<len(activePalette) else [0,0,0]);ret()
 elif name=='canvas-40':ret()
 elif 'GetDepth' in name:ret(8)
 elif name=='lamp':events.append(dict(kind='lamp',rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8))),front=list(struct.unpack('<3H',u.mem_read(lin(ar,4),6))),edge=list(struct.unpack('<3H',u.mem_read(lin(ar,6),6)))));ret()
 elif name=='@XCanvas@0GetPixels$qv':ret(farvalue(canvas))
 elif name=='date':u.mem_write(lin(ar),struct.pack('<2H',1992,0x0301));ret()
 elif name=='time':u.mem_write(lin(ar),struct.pack('<2H',(hour<<8)|minute,second<<8));ret()
 elif name=="('ordinal', 'GDI', 34)":
  events.append(dict(canvas=lin(ar),kind='bitblt',rop=ar[0]+ar[1]*65536,rect=[ar[8],ar[7],ar[8]+ar[6],ar[7]+ar[5]]));ret(1);u.reg_write(UC_X86_REG_SP,u.reg_read(UC_X86_REG_SP)+20)
 elif name=="('ordinal', 'GDI', 23)":
  events.append(dict(canvas=lin(ar),kind='arc',rect=[ar[7],ar[6],ar[5],ar[4]],start=[ar[3],ar[2]],end=[ar[1],ar[0]],colour=colour));ret(1);u.reg_write(UC_X86_REG_SP,u.reg_read(UC_X86_REG_SP)+18)
 elif name=='@XPolygon@0$bctr$qv':
  p=lin(ar) or alloc();polygons[p]=[];table=alloc(4);u.mem_write(table,struct.pack('<HH',*trap('service-XPolygon-0')));u.mem_write(p,struct.pack('<HH',*ptr(table)));ret(farvalue(p))
 elif '@XPolygon@0Open' in name:polygons[lin(ar)]=[];ret()
 elif '@XPolygon@0Close' in name or '@XPolygon@0$bdtr' in name:ret()
 elif '@XPolygon@0AddPoint$' in name:polygons[lin(ar)].append(list(struct.unpack('<2h',u.mem_read(lin(ar,2),4))));ret()
 elif '@XPolygon@0AddPoints$' in name:
  polygons[lin(ar)].extend([list(struct.unpack('<2h',u.mem_read(lin(ar,3)+4*i,4))) for i in range(ar[2])]);ret()
 elif name in ['canvas-108','canvas-112']:events.append(dict(canvas=lin(ar),kind='framePolygon' if name=='canvas-108' else 'fillPolygon',points=polygons[lin(ar,2)][:],colour=colour));ret()
 elif name=='@WinOffScreenCanvas@0$bctr$qv':
  p=lin(ar) or alloc();u.mem_write(p,struct.pack('<HH',*ptr(canvasVtable)));ret(farvalue(p))
 elif 'IOffScreenCanvas' in name:bounds[lin(ar)]=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));events.append(dict(canvas=lin(ar),kind='offscreen',depth=ar[6],rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)))));ret()
 elif name in ['canvas-0','canvas-68','canvas-72']:ret()
 elif name=='canvas-84':events.append(dict(canvas=lin(ar),kind='point',xy=list(struct.unpack('<2h',u.mem_read(lin(ar,2),4))),colour=colour));ret()
 elif name in ['canvas-20','canvas-32','canvas-48','canvas-52','canvas-56','canvas-60','canvas-176']:events.append(dict(canvas=lin(ar),kind=name,value=ar[2]));ret()
 elif name in ['canvas-92','canvas-96','canvas-100','canvas-104']:
  events.append(dict(canvas=lin(ar),kind={'canvas-92':'frameRect','canvas-96':'fillRect','canvas-100':'frameEllipse','canvas-104':'fillEllipse'}[name],rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8))),colour=colour));ret()
 elif 'ISprite' in name:
  raw_sprites[lin(ar)]=dict(background=lin(ar,12),rect=list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),next=[0,0,0,0],size=[0,0],image=1,move=0,resize=0,hidden=1,restore=1,saved=1,selected=0)
  sprites[lin(ar)]={'image':lin(ar,2),'imageRect':list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),'mask':lin(ar,6),'maskRect':list(struct.unpack('<4h',u.mem_read(lin(ar,8),8))),'rect':list(struct.unpack('<4h',u.mem_read(lin(ar,10),8)))};events.append(dict(canvas=lin(ar),kind='sprite-init',object=lin(ar),**sprites[lin(ar)]));ret()
 elif name=='service-Sprite-4':
  value=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));raw_setter(lin(ar),'moveTo',value);sprites[lin(ar)]['rect']=value;ret()
 elif name=='service-Sprite-8':events.append(dict(canvas=lin(ar),kind='sprite',**sprites[lin(ar)]));ret()
 elif '@XRegion@0RectRegion' in name or '@XRegion@0EllipseRegion' in name:regions[lin(ar)]=[dict(kind='ellipse' if 'Ellipse' in name else 'rect',rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8))))];ret()
 elif '@XRegion@0UnionRegion' in name:regions[lin(ar,4)]=regions.get(lin(ar),[])[:]+regions.get(lin(ar,2),[])[:];ret()
 elif name=='canvas-12':clips[lin(ar)]=regions.get(lin(ar,2));events.append(dict(canvas=lin(ar),kind='clip',shapes=clips[lin(ar)]));ret()
 elif name=='canvas-80':regions[lin(ar,2)]=clips.get(lin(ar));ret()
 elif '@Sprite@0GetSpriteRect' in name:u.mem_write(lin(ar,2),struct.pack('<4h',*sprites[lin(ar)]['rect']));ret()
 elif '@Sprite@0GetImageRect' in name:u.mem_write(lin(ar,2),struct.pack('<4h',*sprites[lin(ar)]['imageRect']));ret()
 elif '@Sprite@0MoveSprite$' in name:
  if timing_mode:controller_calls.append(dict(kind='invalidate',ship=ship_ptrs.index(lin(ar))))
  raw_setter(lin(ar),'move',[v if v<32768 else v-65536 for v in ar[2:4]]);r=sprites[lin(ar)]['rect'];dx,dy=[v if v<32768 else v-65536 for v in ar[2:4]];sprites[lin(ar)]['rect']=[r[0]+dx,r[1]+dy,r[2]+dx,r[3]+dy];ret()
 elif '@Sprite@0MoveSpriteTo' in name:
  value=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));raw_setter(lin(ar),'moveTo',value);sprites[lin(ar)]['rect']=value;ret()
 elif '@Sprite@0SetImage$' in name:raw_setter(lin(ar),'image');sprites.setdefault(lin(ar),{})['image']=lin(ar,2);ret()
 elif '@Sprite@0SetMask$' in name:raw_setter(lin(ar),'mask');sprites.setdefault(lin(ar),{})['mask']=lin(ar,2);ret()
 elif '@Sprite@0SetMaskRect' in name:raw_setter(lin(ar),'maskRect',list(struct.unpack('<4h',u.mem_read(lin(ar,2),8))));sprites.setdefault(lin(ar),{})['maskRect']=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));ret()
 elif '@Sprite@0SetImageRect' in name:raw_setter(lin(ar),'imageRect',list(struct.unpack('<4h',u.mem_read(lin(ar,2),8))));sprites.setdefault(lin(ar),{})['imageRect']=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));ret()
 elif 'IBackground' in name:backgrounds[lin(ar)]={'canvas':lin(ar,2),'rect':list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),'sprites':[]};ret()
 elif '@Background@0AddSprite' in name:
  sprites[lin(ar,2)]['rect']=list(struct.unpack('<4h',u.mem_read(lin(ar,6),8)));raw_sprites[lin(ar,2)].update(rect=sprites[lin(ar,2)]['rect'][:],hidden=1);raw_bgs[lin(ar)]['pending']=1;order=backgrounds[lin(ar)]['sprites'];target=lin(ar,4);order.insert(order.index(target)+1 if target else 0,lin(ar,2));ret()
 elif '@XDissolve@0Dissolve' in name:
  events.append(dict(kind='dissolve',arguments=ar[:13]));ret()
 elif '@Background@0RemoveSprite' in name:
  if not options.dirty:
   order=backgrounds[lin(ar)]['sprites'];item=lin(ar,2);order.remove(item);events.append(dict(kind='remove',object=item,invalidate=ar[4]));controller_calls.append(dict(kind='removeEnterprise')) if timing_mode else None;ret()
  else:
   order=backgrounds[lin(ar)]['sprites'];item=lin(ar,2);callbacks=raw_validate(lin(ar),dict(rect=raw_sprites[item]['rect'][:],exclude=order.index(item),drawExcluded=ar[4]));order.remove(item);raw_sprites[item]['restore']=int(bool(raw_sprites[item].get('saved')));events.append(dict(kind='remove',object=item,invalidate=ar[4]))
   if callbacks:pending.append((u.context_save(),callbacks));u.emu_stop()
   else:ret()
 elif '@Background@0ReorderSprite' in name:
  if not options.dirty:
   order=backgrounds[lin(ar)]['sprites'];item=lin(ar,2);target=lin(ar,4);order.remove(item);order.insert(order.index(target)+1 if target else 0,item);events.append(dict(kind='reorder',object=item,after=target));controller_calls.append(dict(kind='reorder')) if controller_mode else None;ret()
  else:
   order=backgrounds[lin(ar)]['sprites'];item=lin(ar,2);target=lin(ar,4);oldrect=raw_sprites[item]['rect'][:];callbacks=raw_validate(lin(ar),dict(rect=oldrect,exclude=order.index(item),drawExcluded=0));order.remove(item);order.insert(order.index(target)+1 if target else 0,item);raw_sprites[item].update(rect=oldrect,hidden=1,restore=int(bool(raw_sprites[item].get('saved'))));raw_bgs[lin(ar)]['pending']=1;events.append(dict(kind='reorder',object=item,after=target))
   if callbacks:pending.append((u.context_save(),callbacks));u.emu_stop()
   else:ret()
 elif '@Background@0Validate' in name:
  if not options.dirty:
   bg=backgrounds[lin(ar)];callbacks=[(5,0xe65,[*ptr(p),*ptr(bg['canvas'])]) for p in reversed(bg['sprites']) if p in [rw(obj+0xa)+16*rw(obj+0xc),rw(obj+0xe)+16*rw(obj+0x10)]]
   events.append(dict(canvas=bg['canvas'],kind='background-validate',rect=bg['rect'],sprites=[dict(sprites[p]) for p in bg['sprites']]))
   if callbacks:pending.append((u.context_save(),callbacks));u.emu_stop()
   else:ret()
  else:
   bg=backgrounds[lin(ar)];callbacks=raw_validate(lin(ar));events.append(dict(canvas=bg['canvas'],kind='background-validate',rect=bg['rect'],sprites=[dict(sprites[p]) for p in bg['sprites']]))
   if callbacks:pending.append((u.context_save(),callbacks));u.emu_stop()
   else:ret()
 elif '@XCanvas@0CopyPixelsMask$' in name:events.append(dict(canvas=lin(ar),kind='masked-copy',fromCanvas=lin(ar,2),maskCanvas=lin(ar,4),source=list(struct.unpack('<4h',u.mem_read(lin(ar,6),8))),mask=list(struct.unpack('<4h',u.mem_read(lin(ar,8),8))),rect=list(struct.unpack('<4h',u.mem_read(lin(ar,10),8)))));ret()
 elif '@XCanvas@0CopyPixels$' in name:events.append(dict(canvas=lin(ar),kind='copy',fromCanvas=lin(ar,2),source=list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),rect=list(struct.unpack('<4h',u.mem_read(lin(ar,6),8)))));ret()
 elif '@PortableModule@0$bctr' in name:p=lin(ar) or alloc();u.mem_write(p,struct.pack('<HH',*ptr(canvasVtable)));ret(farvalue(p))
 elif any(x in name for x in ['@PortableModule@0WantPalette','@PortableModule@0WantSound']):ret(1)
 elif '@PortableModule@0GetDeepestMonitor' in name:ret(0)
 elif '@PortableModule@0GetScreenCanvas' in name:ret(farvalue(canvas))
 elif '@PortableModule@0GetMonitorInfo' in name:u.mem_write(lin(ar,1),struct.pack('<4h',*viewport));ww(lin(ar,3),8);ret()
 elif '@XArtDatabase@0WantVGAArt' in name:ret(0)
 elif 'CalcMemoryNeeded' in name or 'CalcMaxMemNeeded' in name:ret(1000)
 elif '@XArtDatabase@0GetBounds$' in name:
  r=groups[str(ar[2])]['frameRects'][str(ar[2]+ar[3])];u.mem_write(lin(ar,4),struct.pack('<4h',*r));ret()
 elif '@XArtDatabase@0GetMaxBounds' in name:
  g=groups[str(ar[2])];u.mem_write(lin(ar,3),struct.pack('<4h',0,0,g['w'],g['h']));ret()
 elif '@XHeap@0$bctr' in name:p=lin(ar) or alloc();ret(farvalue(p))
 elif any(t in name for t in ['@XHeap@0IXHeap','@XHeap@0UseHeap','@XHeap@0RestoreHeap']):ret(1)
 elif '@XSoundDevice@0Open' in name:ret(1)
 elif name=='sound-database-load':
  sound=alloc(16);sound_ids[sound]=ar[2]+ar[3];ret(farvalue(sound))
 elif '@XPalette@0LoadByName' in name:
  palette_name=bytes(u.mem_read(lin(ar,2),32)).split(b'\0',1)[0].decode('ascii');key={'PALETTE':'2','PAL4':'1'}[palette_name];palettes[lin(ar)]=[[word*257 for word in rgb] for rgb in manifest['palettes'][key]];ret(1)
 elif '@ScreenBackground@0IScreenBackground' in name:raw_bgs[lin(ar)]=dict(maximum=ar[4:6],restore=1,pending=0,canvas=lin(ar,2));backgrounds[lin(ar)]={'canvas':lin(ar,2),'rect':viewport[:],'sprites':[]};ret()
 elif '@XEnterprise@0$bctr' in name:p=lin(ar) or alloc();ret(farvalue(p))
 elif '@XEnterprise@0DrawFront' in name:events.append(dict(kind='enterprise-front',canvas=lin(ar,2),point=ar[4:6],phase=ar[6]));ret()
 elif '@XEnterprise@0IXEnterprise' in name:ret(1)
 elif '@XEnterprise@0GetFrontCanvas' in name or '@XEnterprise@0GetFrontMask' in name:ret(farvalue(canvas))
 elif name=='_PtInXRect':
  x,y=struct.unpack('<2h',u.mem_read(lin(ar),4));l,t,r,b=struct.unpack('<4h',u.mem_read(lin(ar,2),8));ret(l<=x<r and t<=y<b)
 elif name=='_SectXRect':
  a0=struct.unpack('<4h',u.mem_read(lin(ar),8));b0=struct.unpack('<4h',u.mem_read(lin(ar,2),8));r=[max(a0[0],b0[0]),max(a0[1],b0[1]),min(a0[2],b0[2]),min(a0[3],b0[3])];events.append(dict(kind='sect-debug',a=list(a0),b=list(b0)));u.mem_write(lin(ar,4),struct.pack('<4h',*r));ret(r[0]<r[2] and r[1]<r[3])
 elif '@PortableModule@0DoBlankScreen' in name:ret()
 elif '@PortableModule@0GetControlValue' in name:ret(control_value if ar[0]==0 else 1)
 elif '@Background@0GetBounds' in name:u.mem_write(lin(ar,2),struct.pack('<4h',0,0,640,480));ret()
 elif '@Background@0GetCanvas' in name:ret(farvalue(canvas))
 elif '@XCanvas@0FlipCanvas' in name:events.append(dict(kind='flip',canvas=lin(ar),rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8))),flip=ar[4:6]));ret()
 elif '@XImage@0LoadMask' in name:images[lin(ar)]=str(ar[2]+ar[3]);image_masks.add(lin(ar));ret(1)
 elif '@XImage@0LoadImage' in name:
  images[lin(ar)]=str(ar[2]+ar[3]);ret(1)
 elif '@XImage@0GetBounds' in name:
  bm=manifest['bitmaps'][images[lin(ar)]];u.mem_write(lin(ar,2),struct.pack('<4h',0,0,bm['w'],bm['h']));ret()
 elif name=='canvas-144':events.append(dict(canvas=lin(ar),kind='image',bitmap=images[lin(ar,2)],monochrome=lin(ar,2) in image_masks,rect=list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),colour=colour));ret()
 elif '@XSound@0LoadSound' in name:
  sound_ids[lin(ar)]=ar[2]+ar[3];events.append(dict(canvas=lin(ar),kind='sound-load',group=ar[2],index=ar[3]));ret(1)
 elif '@XPalette@0SetPaletteEntry' in name:palettes[lin(ar)][ar[2]]=list(struct.unpack('<3H',u.mem_read(lin(ar,3),6)));ret()
 elif '@XPalette@0Copy' in name:palettes[lin(ar)]=palettes.get(lin(ar,2),[]);ret()
 elif '@XPalette@0LoadById' in name:
  from adextract import extract
  _,rs=extract(options.source/'THOLIAN.AD');raw=next(r.data for r in rs if r.type==32514 and r.id==ar[2]);version,count=struct.unpack_from('<2H',raw);palettes[lin(ar)]=[[c*257 for c in raw[4+4*i:7+4*i]] for i in range(count)];ret(1)
 elif name=='canvas-156':activePalette=palettes.get(lin(ar,2),[]);ret()
 elif '@XPalette@0GetNearestPaletteIndex' in name:
  colours=palettes[lin(ar)];target=struct.unpack('<3H',u.mem_read(lin(ar,2),6));ret(min(range(len(colours)),key=lambda i:sum(abs(colours[i][k]-target[k]) for k in range(3))))
 elif name=='@FSINI$QS':
  x=ar[0] if ar[0]<32768 else ar[0]-65536;negative=x<0;x=abs(x)&255
  if x>128:x-=128;negative=not negative
  value=65536 if x==64 else struct.unpack_from('<H',a.segs[62]['data'],0x30a+2*x)[0];ret(-value if negative else value);u.reg_write(UC_X86_REG_SP,u.reg_read(UC_X86_REG_SP)+2)
 elif '@XSound@0GetSoundLength' in name:ret(sound_lengths_ms[str(sound_ids[lin(ar)])])
 elif '@XSoundDevice@0Play' in name:events.append(dict(canvas=lin(ar),kind='play',sound=sound_ids[lin(ar,2)]));controller_calls.append(dict(kind='play',sound=sound_ids[lin(ar,2)])) if controller_mode else None;ret(1)
 elif 'IXFont' in name:ret()
 elif '@XFont@0Load$qs'==name:fontmap[lin(ar)]=str(100+ar[2]);ret(1)
 elif name=='canvas-152':ret(1)
 elif name=='canvas-160':ret(farvalue(palette))
 elif name=='canvas-64':ret(farvalue(penOrigin))
 elif name=='canvas-36':u.mem_write(penOrigin,bytes(u.mem_read(lin(ar,2),4)));ret()
 elif name=='canvas-76':u.mem_write(lin(ar,2),struct.pack('<4h',*bounds.get(lin(ar),[0,0,640,480])));ret()
 elif name=='canvas-168':
  rgb=list(struct.unpack('<3H',u.mem_read(lin(ar,2),6)));index=next((i for i,c in rgbIndices.items() if c==rgb),256+len(rgbIndices));rgbIndices[index]=rgb
  if lin(ar,4):u.mem_write(lin(ar,4),struct.pack('<I',index))
  ret(1)
 elif name=='canvas-24':colour=list(struct.unpack('<3H',u.mem_read(lin(ar,2),6)));ret()
 elif 'GSave' in name:gstates.append((fontCurrent,colour));ret()
 elif 'GRestore' in name:fontCurrent,colour=gstates.pop();ret()
 elif name=='canvas-88':
  events.append(dict(canvas=lin(ar),kind='line',a=list(struct.unpack('<2h',u.mem_read(lin(ar,2),4))),b=list(struct.unpack('<2h',u.mem_read(lin(ar,4),4))),colour=colour));ret()
 elif name=='canvas-132':
  f=manifest['fonts'][fontmap[fontCurrent]];text=bytes(u.mem_read(lin(ar,2),ar[4]+ar[5]*65536)).decode('cp1252');bm=manifest['bitmaps'][f['bitmap']];width=0
  for c in text:
   i=ord(c)-33;width+=((f['offsets'][i+1] if i+1<len(f['offsets']) else bm['w'])-f['offsets'][i]) if 0<=i<len(f['offsets']) else f['space']
  ret(width)
 elif name=='canvas-124':
  p=lin(ar,2);n=ar[4]+ar[5]*65536;text=bytes(u.mem_read(p,n)).decode('cp1252');xy=struct.unpack('<2h',u.mem_read(lin(ar,6),4));events.append(dict(canvas=lin(ar),kind='text',text=text,xy=xy,font=fontmap.get(fontCurrent),colour=colour));ret()
 elif name=='soundgate-init':
  p=alloc();u.mem_write(p,struct.pack('<HH',0x5e7,sel(8)));ret(farvalue(p))
 elif name=='@XObject@0$bnew$qui':ret(farvalue(alloc(ar[0])))
 elif name=='image-init':
  group,index=ar[6:8];rid=str(group+index);b=manifest['bitmaps'].get(rid)
  if not b:raise RuntimeError(('Absent original bitmap',group,index))
  target=lin(ar,8);u.mem_write(target,struct.pack('<4h',0,0,b['w'],b['h']))
  for q in [2,4]:
   p=alloc(16);u.mem_write(lin(ar,q),struct.pack('<HH',*ptr(p)));images[p]=rid
  events.append(dict(canvas=lin(ar),kind='image',object=lin(ar),group=group,index=index,rectAddress=target));ret()
 elif name=='string':
  index=ar[0] if ar[0]<32768 else ar[0]-65536;text=manifest['strings']['128'][index] if index>=0 else ''
  u.mem_write(lin(ar,1),text.encode('cp1252')[:49]+b'\0');ret(index>=0)
 elif name=='_SetXRGBColor':u.mem_write(lin(ar),struct.pack('<3H',*ar[2:5]));ret(ar[0]|ar[1]<<16)
 elif any(n in name for n in ['XSound','XRegion','XFont','Background','Sprite','XImage','XPalette']) and '$bctr' in name:
  p=lin(ar) or alloc();table=alloc(256);u.mem_write(p,struct.pack('<HH',*ptr(table)))
  for slot in range(0,256,4):u.mem_write(table+slot,struct.pack('<HH',*trap('service-'+name.split('@')[1]+'-'+str(slot))))
  ret(farvalue(p))
 elif name.startswith('service-') and name.endswith('-0'):ret()
 elif name=='_SetXRect':
  u.mem_write(lin(ar),struct.pack('<4H',*ar[2:6]));ret(ar[0]|ar[1]<<16)
 elif name=='_SetXPoint':
  u.mem_write(lin(ar),struct.pack('<2H',*ar[2:4]));ret(ar[0]|ar[1]<<16)
 elif name=='_ZeroBaseXRect':
  p=lin(ar);r=struct.unpack('<4h',u.mem_read(p,8));u.mem_write(p,struct.pack('<4h',0,0,r[2]-r[0],r[3]-r[1]));ret(ar[0]|ar[1]<<16)
 elif name=='_OffsetXRect':
  p=lin(ar);r=struct.unpack('<4h',u.mem_read(p,8));dx,dy=(n if n<32768 else n-65536 for n in ar[2:4]);u.mem_write(p,struct.pack('<4h',r[0]+dx,r[1]+dy,r[2]+dx,r[3]+dy));ret(ar[0]|ar[1]<<16)
 elif name=='_MoveData':u.mem_write(lin(ar,2),bytes(u.mem_read(lin(ar),ar[4]+ar[5]*65536)));ret()
 elif 'GetFontMetrics' in name:ret(farvalue(metrics[lin(ar)]))
 elif 'MeasureText' in name:
  f=manifest['fonts'][fontmap[lin(ar)]];p=lin(ar,2);n=ar[4]+65536*ar[5];text=bytes(u.mem_read(p,n)).decode('cp1252');total=0;bm=manifest['bitmaps'][f['bitmap']]
  for c in text:
   i=ord(c)-33;total+=((f['offsets'][i+1] if i+1<len(f['offsets']) else bm['w'])-f['offsets'][i]) if 0<=i<len(f['offsets']) else f['space']
  ret(total)
 elif 'GetMilliseconds' in name:
  if history and (history[-1][0],history[-1][1]) in [(sel(7),0x20d2),(sel(7),0x20d7)]:
   clock=max(clock,struct.unpack('<I',u.mem_read(obj+0x92,4))[0])
  ret(clock)
 elif name=='setjmp' or 'PUSHFARCATCH' in name:
  ret();u.reg_write(UC_X86_REG_SP,u.reg_read(UC_X86_REG_SP)+4)
 elif name in ['catchptr','catchpop'] or 'AsynchCapable' in name or 'POPFARCATCH' in name:ret()
 elif name=='@XSlowTextThread@0$bctr$qv':
  p=lin(ar) or alloc();vt=alloc(40);u.mem_write(p,struct.pack('<HH',*ptr(vt)))
  for slot in range(0,40,4):u.mem_write(vt+slot,struct.pack('<HH',*trap('thread-'+str(slot))))
  threads[p]={'justify':0};ret(farvalue(p))
 elif name=='@XObject@0$bctr$qv':p=lin(ar) or alloc();ret(farvalue(p))
 elif 'GetGState' in name:ret(ar[0]|ar[1]<<16)
 elif 'SetGraphicsState' in name:ret()
 elif name.startswith('thread-'):
  target=threads[lin(ar)];slot=int(name.split('-')[1])
  if slot==4:target['justify']=ar[2];ret()
  elif slot==8:
   point=list(struct.unpack('<2h',u.mem_read(lin(ar,4),4)));raw=bytes(u.mem_read(lin(ar,6),4096)).split(b'\0',1)[0];text=raw.decode('cp1252')
   target['point']=point;u.mem_write(lin(ar)+8,struct.pack('<2h',*point));events.append(dict(canvas=lin(ar),kind='cue-text',text=text,xy=point,font=fontmap[fontCurrent],colour=colour,justify=target['justify']));ret()
  elif slot==20:ret(1)
  elif slot==24:ret(farvalue(lin(ar)+8))
  elif slot in [12,16,32]:ret()
  else:raise RuntimeError(('Unqualified text-thread service',slot))
 else:
  raise RuntimeError((name,ar[:10],hex(address)))
u.hook_add(UC_HOOK_BLOCK,hook);u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError(('Forbidden interrupt',a[1],hex(u.reg_read(UC_X86_REG_CS)),hex(u.reg_read(UC_X86_REG_IP)),list(history)))))
u.reg_write(UC_X86_REG_DS,sel(10));u.reg_write(UC_X86_REG_SS,0xe000)
def call(s,o,ar):
 saved_si=u.reg_read(UC_X86_REG_SI);saved_di=u.reg_read(UC_X86_REG_DI)
 u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(ar)),0,0xf000,*ar));u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_CS,sel(s));u.reg_write(UC_X86_REG_IP,o)
 start=base(s)+o
 while True:
  u.emu_start(start,0xfffff,count=1000000,timeout=1000000)
  if pending:
   context,callbacks=pending.pop();stack=bytes(u.mem_read(0xe0000,0x10000))
   for callback in callbacks:call(*callback)
   u.mem_write(0xe0000,stack);u.context_restore(context);ret();start=u.reg_read(UC_X86_REG_CS)*16+u.reg_read(UC_X86_REG_IP)
  else:break
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Instruction/time limit exhausted')
 if u.reg_read(UC_X86_REG_SP)!=0xff04 or u.reg_read(UC_X86_REG_SI)!=saved_si or u.reg_read(UC_X86_REG_DI)!=saved_di:raise RuntimeError(('Original ABI/callee-save violation',s,hex(o)))
 return u.reg_read(UC_X86_REG_AX)+16*u.reg_read(UC_X86_REG_DX)




u.mem_write(base(10)+0x6be,struct.pack('<4h',*viewport));ww(base(10)+0x6ec,options.width);ww(base(10)+0x6ee,options.height)
clock=options.seed
soundDb=alloc(16);soundVtable=alloc(16);u.mem_write(soundDb,struct.pack('<HH',*ptr(soundVtable)));u.mem_write(soundVtable+8,struct.pack('<HH',*trap('sound-database-load')));u.mem_write(vars['@PortableModule@0theirSoundDatabase'],struct.pack('<HH',*ptr(soundDb)))
obj=call(2,0x24f,[0,0])
call(2,0xfde,list(ptr(obj)))
if options.mode=='initialize':
 def snapshot():
  ships=[rw(obj+off)+16*rw(obj+off+2)for off in [0xa,0xe]];enterprise=rw(obj+0x12)+16*rw(obj+0x14)
  bg=backgrounds[rw(obj+6)+16*rw(obj+8)];ids={p:i for i,p in enumerate(ships+[enterprise])}
  return dict(ships=[dict(zip(['phase','direction','counter','rowFill','diag','large','inactive','mode'],struct.unpack('<8H',u.mem_read(p+0x62,16))),rect=sprites[p]['rect'][:]) for p in ships],
   enterprise=dict(phase=rw(enterprise+0x62),directions=list(struct.unpack('<2h',u.mem_read(enterprise+0x76,4))),rect=sprites[enterprise]['rect'][:]),
   cache=list(struct.unpack('<4h',u.mem_read(ds+0x6dc,8))),protected=list(struct.unpack('<4h',u.mem_read(ds+0x6c6,8))),
   maximumRows=rw(obj+0x3e),rowCount=rw(ds+0x88),slider=rw(obj+0x40),refresh=rw(obj+0x3a),
   random=struct.unpack('<I',u.mem_read(ds+0x51e,4))[0],order=[ids[p]for p in bg['sprites']],
   **{name:struct.unpack('<I',u.mem_read(obj+off,4))[0]for name,off in [('nextShip',0x26),('nextBlink',0x2a),('nextEnterprise',0x2e),('nextPalette',0x36)]})
 initial=snapshot();constructor_calls=random_calls[:];random_calls.clear();ships=[rw(obj+off)+16*rw(obj+off+2)for off in [0xa,0xe]];enterprise=rw(obj+0x12)+16*rw(obj+0x14)
 for i,p in enumerate(ships):
  ww(p+0x62,100);ww(p+0x64,1-i);ww(p+0x66,43 if i==0 else 10);ww(p+0x68,i)
 backgrounds[rw(obj+6)+16*rw(obj+8)]['sprites'].remove(enterprise) # Native phase3 precondition: phase0 already removed Enterprise.
 clock=options.reset_ms if options.reset_ms is not None else options.seed+10000
 if not 0<=clock<=0xffffffff:raise ValueError('Bounded reset clock required')
 ww(enterprise+0x62,3);ww(obj+0x3a,0);ww(ds+0x88,7);u.mem_write(obj+0x2e,struct.pack('<I',clock));events.clear();call(2,0x18a9,[*ptr(obj)])
 options.output.write_text(json.dumps(dict(sourceHashes=SOURCE_HASHES,seed=options.seed,resetNow=clock,viewport=viewport,initial=initial,reset=snapshot(),randomCalls=dict(constructor=constructor_calls,reset=random_calls)),separators=(',',':'))+'\n')
 print(options.output)
elif options.mode=='branches':
 import itertools,copy
 ship_ptrs=[rw(obj+off)+16*rw(obj+off+2)for off in [0xa,0xe]];enterprise=rw(obj+0x12)+16*rw(obj+0x14)
 module0=bytes(u.mem_read(obj,0x44));ship0=[bytes(u.mem_read(p,0xbe))for p in ship_ptrs];enterprise0=bytes(u.mem_read(enterprise,0x80));sprite0=copy.deepcopy(sprites);background0=copy.deepcopy(backgrounds)
 for offset in [0xbd1,0xc64,0xd72,0x1446,0x15e9,0x16a6,0x176d,0x1818,0x18ca,0x1979,0x1a28,0x1c49,0x1e57,0x1f73]:traps[base(5)+offset]='controller-helper-'+str(offset)
 traps[base(3)+0x303]='controller-enterprise'
 controller_mode=True;cases=[];clock=100
 for ship_index in [0,1]:
  for phase,counter,rowFill,diag,otherInactive,helper_result,rowCount in itertools.product(list(range(16))+[100],[0,1,10,11,43,44],[0,1],[0,1],[0,1],[0,1],[0,7]):
   u.mem_write(obj,module0)
   for p,state in zip(ship_ptrs,ship0):u.mem_write(p,state)
   u.mem_write(enterprise,enterprise0);sprites=copy.deepcopy(sprite0);backgrounds=copy.deepcopy(background0)
   ww(obj+0x3a,0);ww(obj+0x40,50);u.mem_write(obj+0x36,struct.pack('<I',10000));u.mem_write(obj+0x2a,struct.pack('<I',10000));u.mem_write(obj+0x2e,struct.pack('<I',10000));u.mem_write(obj+0x26,struct.pack('<I',0));ww(obj+0x3e,6);ww(enterprise+0x62,3)
   for p in ship_ptrs:ww(p+0x62,100);ww(p+0x6e,otherInactive)
   active=ship_ptrs[ship_index];ww(active+0x62,phase);ww(active+0x66,counter);ww(active+0x68,rowFill);ww(active+0x6a,diag);ww(active+0x6e,1)
   ww(ds+0x88,rowCount);events.clear();controller_calls.clear();call(2,0x18a9,[*ptr(obj)])
   cases.append(dict(input=dict(ship=ship_index,phase=phase,counter=counter,rowFill=rowFill,diag=diag,otherInactive=otherInactive,helperResult=helper_result,rowCount=rowCount),
    ships=[list(struct.unpack('<8H',u.mem_read(p+0x62,16)))for p in ship_ptrs],rowCount=rw(ds+0x88),calls=controller_calls[:],events=[e for e in events if e['kind']in ['play','reorder','remove']]))
  if len(cases)%1000==0:print('cases',len(cases),flush=True)
 options.output.write_text(json.dumps(dict(cases=cases),separators=(',',':'))+'\n');print('recorded',len(cases))
elif options.mode=='timing':
 import itertools,copy
 ship_ptrs=[rw(obj+off)+16*rw(obj+off+2)for off in [0xa,0xe]];enterprise=rw(obj+0x12)+16*rw(obj+0x14)
 module0=bytes(u.mem_read(obj,0x44));ship0=[bytes(u.mem_read(p,0xbe))for p in ship_ptrs];enterprise0=bytes(u.mem_read(enterprise,0x80));sprite0=copy.deepcopy(sprites);background0=copy.deepcopy(backgrounds)
 for offset in [0xbd1,0xc64,0xd72,0x1446,0x15e9,0x16a6,0x176d,0x1818,0x18ca,0x1979,0x1a28,0x1c49,0x1e57,0x1f73]:traps[base(5)+offset]='controller-helper-'+str(offset)
 for segment,offset,name in [(2,0x1417,'background'),(2,0x2bb3,'stars'),(2,0x1645,'palette'),(2,0x1014,'blink'),(2,0x1277,'departure'),(2,0x28d8,'reset'),(3,0x303,'enterpriseDraw'),(3,0x4cb,'enterpriseMove'),(3,0x6ce,'enterpriseDeadline'),(5,0x1f8c,'speed')]:traps[base(segment)+offset]='master-'+name
 controller_mode=True;timing_mode=True;helper_result=1;cases=[]
 requests=[(100,*r)for r in itertools.product([0,32,33,65,66,100],[0,1],[0,1],[0,1],[0,1],[0,1],[0,1],[0,2,3,100],[0,100],[0,100])]
 requests += [(clock,50,0,0,*r)for clock in [0,0xfffffffe]for r in itertools.product([0,1],[0,1],[0,1],[0,1],[0,2,3,100],[0,100],[0,100])]
 for clock,control_value,changed,refresh,palette_due,blink_due,ship_due,enterprise_due,phase,phaseA,phaseB in requests:
  u.mem_write(obj,module0)
  for p,state in zip(ship_ptrs,ship0):u.mem_write(p,state)
  u.mem_write(enterprise,enterprise0);sprites=copy.deepcopy(sprite0);backgrounds=copy.deepcopy(background0)
  slider=49 if changed and control_value!=49 else control_value;ww(obj+0x40,slider);ww(obj+0x3a,refresh)
  for off,due in [(0x26,ship_due),(0x2a,blink_due),(0x2e,enterprise_due),(0x36,palette_due)]:u.mem_write(obj+off,struct.pack('<I',(clock+(0 if due else 1))&0xffffffff))
  ww(ship_ptrs[0]+0x62,phaseA);ww(ship_ptrs[1]+0x62,phaseB);ww(enterprise+0x62,phase);events.clear();controller_calls.clear();call(2,0x18a9,[*ptr(obj)])
  cases.append(dict(input=dict(now=clock,slider=slider,control=control_value,refresh=refresh,paletteDue=palette_due,blinkDue=blink_due,shipDue=ship_due,enterpriseDue=enterprise_due,phase=phase,phaseA=phaseA,phaseB=phaseB),
   calls=controller_calls[:],phase=rw(enterprise+0x62),slider=rw(obj+0x40),refresh=rw(obj+0x3a),
   nextShip=struct.unpack('<I',u.mem_read(obj+0x26,4))[0],nextBlink=struct.unpack('<I',u.mem_read(obj+0x2a,4))[0],nextEnterprise=struct.unpack('<I',u.mem_read(obj+0x2e,4))[0],nextPalette=struct.unpack('<I',u.mem_read(obj+0x36,4))[0]))
 timing_mode=False;timer_rows=[]
 for clock in [0,1,50,65535,65536,100000,0xfffffffe]:
  call(2,0,[*ptr(obj)]);timer_rows.append(dict(now=clock,maximumRows=rw(obj+0x3e),refresh=rw(obj+0x3a),random=struct.unpack('<I',u.mem_read(ds+0x51e,4))[0],
   nextShip=struct.unpack('<I',u.mem_read(obj+0x26,4))[0],nextBlink=struct.unpack('<I',u.mem_read(obj+0x2a,4))[0],nextEnterprise=struct.unpack('<I',u.mem_read(obj+0x2e,4))[0],nextPalette=struct.unpack('<I',u.mem_read(obj+0x36,4))[0]))
 options.output.write_text(json.dumps(dict(sourceHashes=SOURCE_HASHES,cases=cases,timers=timer_rows),separators=(',',':'))+'\n');print(options.output,len(cases))
elif options.mode=='art':
 import copy
 ship=rw(obj+0xa)+16*rw(obj+0xc);original=bytes(u.mem_read(ship,0xbe));sprite=copy.deepcopy(sprites[ship]);profiles=[]
 for large in [0,1]:
  for mode in range(6):
   u.mem_write(ship,original);sprites[ship]=copy.deepcopy(sprite);events.clear()
   call(5,0x1e57,[*ptr(ship),large]);initialization=events[:];events.clear();call(5,0xede,[*ptr(ship),mode])
   profiles.append(dict(large=large,mode=mode,initialization=initialization,selection=events[:],sprite=copy.deepcopy(sprites[ship]),words=list(struct.unpack('<48H',u.mem_read(ship+0x60,96)))))
 options.output.write_text(json.dumps(dict(sourceHashes=SOURCE_HASHES,controller='5:02fb/0770/0ede/1e57',profiles=profiles),indent=2)+'\n');print(options.output)
elif options.mode=='geometry':
 import copy
 ship=rw(obj+0xa)+16*rw(obj+0xc);original=bytes(u.mem_read(ship,0xbe));sprite=copy.deepcopy(sprites[ship]);states=[]
 for mode in range(6):
  for large in [0,1]:
   for width,height in [(46,46),(92,92)]:
    for x,y in [(-300,-100),(0,0),(300,200),(620,470),(800,700)]:
     for function,extra in [(0xbd1,[]),(0xc64,[0]),(0xc64,[1]),(0xd72,[]),(0x1446,[]),(0x15e9,[]),(0x16a6,[]),(0x176d,[]),(0x1818,[]),(0x18ca,[]),(0x1979,[]),(0x1a28,[0]),(0x1a28,[1]),(0x1c49,[0]),(0x1c49,[1])]:
      u.mem_write(ship,original);sprites[ship]=copy.deepcopy(sprite);sprites[ship]['rect']=[x,y,x+62,y+22]
      ww(ship+0x64,extra[0] if function in [0x1a28,0x1c49] else 0);ww(ship+0x70,mode);ww(ship+0x6c,large);ww(ship+0x82,width);ww(ship+0x84,height);events.clear()
      value=call(5,function,[*ptr(ship),*extra]);states.append(dict(function=function,mode=mode,large=large,width=width,height=height,x=x,y=y,extra=extra,rect=sprites[ship]['rect'][:],value=u.reg_read(UC_X86_REG_AX),after=list(struct.unpack('<48H',u.mem_read(ship+0x60,96)))))
 presets=[]
 u.mem_write(ship,original);sprites[ship]=copy.deepcopy(sprite)
 for large in [0,1]:
  call(5,0x1e57,[*ptr(ship),large]);raw=list(struct.unpack('<48H',u.mem_read(ship+0x60,96)))
  presets.append(dict(large=large,width=raw[17],height=raw[18],squareRect=raw[19:23],flatRect=raw[23:27],flatWidth=raw[27],flatHeight=raw[28],flatOffset=raw[29:31],diagonalOffset=raw[31:33],flatCache=raw[33:37],diagonalCache=raw[37:41]))
 initial_rects=[]
 for viewport in [[0,0,640,480],[10,20,810,620],[0,0,320,480]]:
  u.mem_write(ds+0x6be,struct.pack('<4h',*viewport));ww(ds+0x6ec,viewport[2]-viewport[0]);ww(ds+0x6ee,viewport[3]-viewport[1])
  for large in [0,1]:
   call(5,0x1e57,[*ptr(ship),large])
   for mode in [0,1]:
    ww(ship+0x70,mode);call(5,0xb03,[*ptr(ship),*ptr(0x95000)]);initial_rects.append(dict(viewport=viewport,large=large,mode=mode,rect=list(struct.unpack('<4h',u.mem_read(0x95000,8)))))
 options.output.write_text(json.dumps(dict(sourceHashes=SOURCE_HASHES,states=states,presets=presets,initialRects=initial_rects),separators=(',',':'))+'\n');print(options.output,len(states))
else:
 frames=[];phase_counts={};event_counts={};plays=[];state_digest=hashlib.sha256();prefix_hashes={};samples=[];last_phases=None
 initial=dict(smallStars=list(map(list,struct.iter_unpack('<2h',u.mem_read(ds+0x6f4,1000)))),active=list(struct.unpack('<250H',u.mem_read(ds+0xadc,500))),largeStars=list(map(list,struct.iter_unpack('<2h',u.mem_read(ds+0xcd0,100)))),module=list(struct.unpack('<34H',u.mem_read(obj,68))),random=struct.unpack('<I',u.mem_read(ds+0x51e,4))[0])
 for clock in range(options.seed,options.seed+options.duration_ms+1,options.step_ms):
  events.clear()
  try:call(2,0x18a9,list(ptr(obj)))
  except Exception:
   options.output.with_suffix('.partial.json').write_text(json.dumps(dict(initial=initial,frames=frames,phaseCounts=phase_counts,eventCounts=event_counts,plays=plays),separators=(',',':'))+'\n');raise
  ship_ptrs=[rw(obj+off)+16*rw(obj+off+2)for off in [0xa,0xe]]
  ship_states=[list(struct.unpack('<128H',u.mem_read(p+0x60,256)))for p in ship_ptrs]
  for state in ship_states:phase_counts[state[1]]=phase_counts.get(state[1],0)+1
  for event in events:
   event_counts[event['kind']]=event_counts.get(event['kind'],0)+1
   if event['kind']=='play':plays.append(dict(time=clock,**event))
  validations=[dict(order=[ship_ptrs.index(p) if p in ship_ptrs else 'enterprise' for p in backgrounds[q]['sprites']],rect=backgrounds[q]['rect']) for q in backgrounds for _ in []]
  if clock==options.seed:
   after_first=dict(smallStars=list(map(list,struct.iter_unpack('<2h',u.mem_read(ds+0x6f4,1000)))),active=list(struct.unpack('<250H',u.mem_read(ds+0xadc,500))),largeStars=list(map(list,struct.iter_unpack('<2h',u.mem_read(ds+0xcd0,100)))),random=struct.unpack('<I',u.mem_read(ds+0x51e,4))[0],protected=list(struct.unpack('<4h',u.mem_read(ds+0x6c6,8))),cache=list(struct.unpack('<4h',u.mem_read(ds+0x6dc,8))))
  enterprise=rw(obj+0x12)+16*rw(obj+0x14)
  normalized=dict(at=clock,ships=[dict(zip(['phase','direction','counter','rowFill','diag','large','inactive','mode'],state[1:9]),rect=sprites[p]['rect'][:],mesh=list(struct.unpack('<4h',u.mem_read(rw(p+0xba)+16*rw(p+0xbc)+4,8))))for p,state in zip(ship_ptrs,ship_states)],enterprise=dict(phase=rw(enterprise+0x62),directions=list(struct.unpack('<2h',u.mem_read(enterprise+0x76,4))),rect=sprites[enterprise]['rect'][:]),rowCount=rw(ds+0x88),maximumRows=rw(obj+0x3e),palette=list(struct.unpack('<2h',u.mem_read(ds+0x72,4))),random=struct.unpack('<I',u.mem_read(ds+0x51e,4))[0])
  state_digest.update(json.dumps(normalized,separators=(',',':')).encode()+b'\n')
  phases=[ship['phase']for ship in normalized['ships']]+[normalized['enterprise']['phase']]
  if phases!=last_phases or len(frames)%1000==0 or clock==options.seed+options.duration_ms:samples.append(normalized)
  last_phases=phases
  if len(frames)+1 in [101,601,24001]:prefix_hashes[str(len(frames)+1)]=state_digest.hexdigest()
  frames.append(dict(normalized=normalized,at=clock,ships=ship_states,module=list(struct.unpack('<34H',u.mem_read(obj,68))),
    random=struct.unpack('<I',u.mem_read(ds+0x51e,4))[0],rects=[sprites[p]['rect']for p in ship_ptrs],
    validate=[dict(rect=e['rect'],sprites=[p['rect']for p in e['sprites']])for e in events if e['kind']=='background-validate'],
    eventsSha256=hashlib.sha256(json.dumps(events,sort_keys=True,separators=(',',':')).encode()).hexdigest()))
  if len(frames)%1000==0:
   print('frames',len(frames),'phases',sorted(phase_counts),flush=True)
   if options.summary:
    # Long instruction traces may outlive an execution session. Preserve a
    # clearly incomplete, fully completed-callback prefix for diagnosis.
    options.output.with_suffix('.partial.json').write_text(json.dumps(dict(
     complete=False,sourceHashes=SOURCE_HASHES,seed=options.seed,stepMilliseconds=options.step_ms,
     requestedMilliseconds=options.duration_ms,completedMilliseconds=clock-options.seed,
     viewport=viewport,dirty=True,frameCount=len(frames),stateSha256=state_digest.hexdigest(),
     prefixSha256=prefix_hashes,samples=samples,phaseCounts=phase_counts,eventCounts=event_counts,
     plays=plays),separators=(',',':'))+'\n')
 result=dict(sourceHashes=SOURCE_HASHES,seed=options.seed,stepMilliseconds=options.step_ms,
  durationMilliseconds=options.duration_ms,viewport=viewport,dirty=options.dirty,
  initial=initial,afterFirst=after_first,phaseCounts=phase_counts,eventCounts=event_counts,plays=plays,
  stateSha256=state_digest.hexdigest(),prefixSha256=prefix_hashes,frameCount=len(frames),samples=samples,
  qualifications=[('Actual AD_MOD47/49/51 dirty selection, setters, SavePart and RestorePart execute in a bounded sidecar. Tholian5:e65 executes at the original slot16 callbacks with the shared module RNG.' if options.dirty else 'All-sprites validation is a declared adapter, not a whole-scene RNG qualification.'),
   'Master callbacks use the declared supplied interval; original After Dark host cadence is not qualified. Windows pixels, saved-canvas raster and synchronous dissolve wall time remain declared contracts. No guest or audio/device APIs execute.'])
 if not options.summary:result['frames']=frames
 options.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
 print(options.output,phase_counts,event_counts,flush=True)
