#!/usr/bin/env python3
"""Bounded original SPACE actor constructor/spawn/Time/Draw oracle.

The selected original actor classes execute unmodified SPACE instructions
and shared AD_MOD33/42/43 arithmetic. Heap, timer, mask/image/canvas and sound
requests are explicit in-memory contracts, not Windows/host API execution.
ScreenBackground dispatch is deliberately outside this component probe. The
source chooser and framework dirty-dispatch are qualified separately. Unknown
calls/interrupts fail. Optional research dependency: Unicorn. Input media is
read-only/hash pinned. No timing or palette-realization claim is implied.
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
parser.add_argument('--ship',type=int,choices=[0,1,2,3,4,5,6,7,8,9,10,11,12],default=4);parser.add_argument('--seed',type=int,default=1992)
parser.add_argument('--ticks',type=int,default=1501);parser.add_argument('--width',type=int,default=640);parser.add_argument('--height',type=int,default=480)
parser.add_argument('--rolling-math',action='store_true');parser.add_argument('--constructors',action='store_true');parser.add_argument('--sine',action='store_true');parser.add_argument('--chooser',action='store_true')
parser.add_argument('--draw',action='store_true');parser.add_argument('--maximum',action='store_true');parser.add_argument('--reject',type=int,default=0)
parser.add_argument('--lifecycle',action='store_true',help='Explicit component Load/Spawn/Time sequence, not the module director')
parser.add_argument('--memory',type=int,choices=[0,1],default=0)
parser.add_argument('--rolling-rotation',action='store_true',help='Original20x20 heading grid under an inactive stage0 contract')
parser.add_argument('--tick-ms',type=int,choices=[20,50,100],default=20)
options=parser.parse_args()
from adspace_ships import HASHES
SOURCE_HASHES={**HASHES,'ST_RESDB.DLL':'6d877ba1d72b901e1f97ad1d3c95bfb42a4edb7653f0b26539fa4b20a5907656'}
for name,expected in SOURCE_HASHES.items():
 if hashlib.sha256((options.source/name).read_bytes()).hexdigest()!=expected:raise ValueError('Unqualified original '+name)
if not(0<=options.seed<=65535 and 0<=options.ticks<=10000 and 320<=options.width<=4096 and 320<=options.height<=4096 and 0<=options.reject<=5):raise ValueError('Bounded source controls/viewport required')
history=deque(maxlen=20)
from ne16 import NE, relocated_bytes

from unicorn import *
from unicorn.x86_const import *
m=NE(options.source/'SPACE.AD');a=NE(options.source/'AD_MOD.DLL');manifest=json.loads((REPO/'all/art/startrek/space/index.json').read_text())
from adextract import extract
from adstartrek import resource_classes,animation_groups
_,sharedres=extract(options.source/'ST_RESDB.DLL');manifest['groups']={**animation_groups(sharedres,resource_classes(sharedres),manifest['bitmaps']),**manifest['groups']}
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000);u.reg_write(UC_X86_REG_FPCW,0x037f);u.reg_write(UC_X86_REG_FPTAG,0xffff)
bases={};nextbase=0x10000
for i,sg in enumerate(m.segs,1):bases[i]=nextbase;nextbase+=(len(sg['data'])+4095)//4096*4096
base=lambda s:bases[s]
sel=lambda s:base(s)//16
ww=lambda p,n:u.mem_write(p,struct.pack('<H',n&65535))
rw=lambda p:struct.unpack('<H',u.mem_read(p,2))[0]
ptr=lambda p:(p&15,p>>4)
lin=lambda ar,i=0:ar[i]+16*ar[i+1]
traps={};ext={};vars={};newptr=0x80000;events=[];clock=0;images={};origin=(0,0);fontCurrent=None;colour=None;gstates=[];threads={}
def alloc(n=1024):
 global newptr
 p=newptr;newptr+=(n+15)//16*16
 if newptr>=0xd0000:raise RuntimeError('Private heap exhausted')
 return p
def trap(name):
 if name in ['_CenterXRect','_OffsetXRect']:return {'_CenterXRect':286,'_OffsetXRect':102}[name],0x5500
 if name.startswith('@XEnterprise@')or name.startswith('@Melt@'):
  ordinal=next(k for k,v in a.names.items()if v==name);sg,off=a.entries[ordinal];return off,{33:0x4500,46:0x4800}[sg]
 if name in ['@FSINI$QS','@FSINF$QL','@FSQRT$QL','@FDIVIF$QLL','@FATANII$QSS','@FSQRTF$QL','@FASINF$QL']:return {'@FSINI$QS':166,'@FSINF$QL':298,'@FSQRT$QL':652,'@FDIVIF$QLL':1640,'@FATANII$QSS':1185,'@FSQRTF$QL':927,'@FASINF$QL':401}[name],0x4000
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
   u.mem_write(base(i)+at,relocated_bytes(width,target,s['data'][at:],bool(kind&4)))
   if kind&4:break
   at=struct.unpack_from('<H',s['data'],at)[0]
for s,o,name in [(1,3094,'setjmp'),(27,0,'catchptr'),(27,57,'catchpop')]:traps[base(s)+o]=name

ab={42:0x55000,43:0x40000,33:0x45000,46:0x48000,63:0x50000,1:0x60000};exported={pos:a.names.get(ordinal,str(pos))for ordinal,pos in a.entries.items()}
for sg,at in ab.items():u.mem_write(at,a.segs[sg-1]['data'])
for sg,at in ab.items():
 data=a.segs[sg-1]
 if not data['flags']&0x100:continue
 rp=data['offset']+data['size']
 for k in range(a.u16(rp)):
  width,kind,off,_,_=struct.unpack_from('<BB3H',a.b,rp+2+8*k);t=a.relocs[sg-1][off]
  if t[0]=='internal' and t[1] in ab:target=(t[2],ab[t[1]]//16)
  elif t[0]=='osfixup':continue
  elif t[0]=='internal' and t[1:]==(16,0):target=trap('catchptr')
  elif t[0]=='internal' and t[1:]==(16,57):target=trap('catchpop')
  elif t[0]=='internal' and t[1:]in exported:
   name=exported[t[1:]]
   if 'their' in name:
    if name not in vars:vars[name]=0x70000+len(vars)*32
    target=ptr(vars[name])
   else:target=trap(name)
  else:target=trap('unqualified-math-'+str(t))
  chain=set()
  while off!=65535:
   if off in chain:raise RuntimeError('Math relocation cycle')
   chain.add(off)
   u.mem_write(at+off,relocated_bytes(width,target,data['data'][off:],bool(kind&4)))
   if kind&4:break
   off=struct.unpack_from('<H',data['data'],off)[0]

traps[0x60000+11147]='setjmp'
fontmap={};metrics={};handles={};sprites={};polygons={};palettes={};rgbIndices={};activePalette=[];regions={};clips={};bounds={};backgrounds={};ds=base(30)
canvas=alloc(4);vt=alloc(512);u.mem_write(canvas,struct.pack('<HH',*ptr(vt)))
for slot in range(0,512,4):u.mem_write(vt+slot,struct.pack('<HH',*trap('canvas-'+str(slot))))
sounddb=alloc(4);soundvt=alloc(16);u.mem_write(sounddb,struct.pack('<2H',*ptr(soundvt)));u.mem_write(soundvt+8,struct.pack('<2H',*trap('sounddb-load')));
for key,p in vars.items():
 if key.endswith('theirSoundDatabase'):u.mem_write(p,struct.pack('<2H',*ptr(sounddb)))
canvasVtable=vt;point=alloc(4);penOrigin=alloc(4);palette=alloc(2048)
def args(n=16):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 return list(struct.unpack('<'+'H'*n,u.mem_read(ss+sp+4,n*2)))
def ret(value=0,cleanup=0):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 off,seg=struct.unpack('<HH',u.mem_read(ss+sp,4));u.reg_write(UC_X86_REG_SP,sp+4+cleanup);u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,value>>16);u.reg_write(UC_X86_REG_CS,seg);u.reg_write(UC_X86_REG_IP,off)
def farvalue(p):return (p&15)|((p>>4)<<16)
allowedCode=bytearray(0x100000)
for segment,start in bases.items():allowedCode[start:start+len(m.segs[segment-1]['data'])]=bytes([1])*len(m.segs[segment-1]['data'])
for segment,start in ab.items():
 if segment!=63:allowedCode[start:start+len(a.segs[segment-1]['data'])]=bytes([1])*len(a.segs[segment-1]['data'])
def hook(_u,address,size,_):
 global fontCurrent,colour,activePalette,clock
 if address==0xf0000:u.emu_stop();return
 if address==base(8)+0x151 and options.reject:
  placeCalls[0]+=1;ret(int(placeCalls[0]>options.reject));return
 # no text-init hooks
 name=traps.get(address)
 if name is None:
  if not allowedCode[address]:raise RuntimeError(('Forbidden code',hex(address),list(history)))
  history.append(address)
  return
 ar=args()
 if name=='sky-ready' or name=='fake-tick':ret(1)
 elif name=='fake-weight':ret(rw(lin(ar)+0x72) if rw(lin(ar)+0x6c) and not rw(lin(ar)+0x6e) else 0)
 elif name=='fake-spawn':ww(lin(ar)+0x6e,1);events.append(dict(kind='spawn',index=actors.index(lin(ar))));ret(1)
 elif '@XHeap@0UseHeap' in name or '@XHeap@0RestoreHeap' in name:ret()
 elif '@GraphicsState@0GetPenColor' in name:ret(farvalue(palette))
 elif 'CalcMemoryNeeded' in name or name=='zero':ret(0)
 elif name=='@Sprite@0Draw$qn7XCanvas':ret()
 elif '@XArtDatabase@0ArtFileExists' in name:ret(1)
 elif name=='_EqualXRect':ret(bytes(u.mem_read(lin(ar),8))==bytes(u.mem_read(lin(ar,2),8)))
 elif '@XSoundDevice@0Open' in name:ret(1)
 elif name=='sounddb-load':
  p=alloc(32);t=alloc(16);u.mem_write(p,struct.pack('<2H',*ptr(t)));u.mem_write(t+8,struct.pack('<2H',*trap('sound-play')));ret(farvalue(p))
 elif name=='sound-play':ret(1)
 elif '@XImage@0Release' in name:ret()
 elif '@XArtDatabase@0GetMaxBounds' in name:
  rs=list(manifest['groups'][str(ar[2])]['frameRects'].values());r=[min(r[0] for r in rs),min(r[1]for r in rs),max(r[2]for r in rs),max(r[3]for r in rs)];u.mem_write(lin(ar,3),struct.pack('<4h',*r));ret(1)
 elif '@Background@0RemoveSprite' in name:events.append(dict(kind='remove',object=lin(ar,2)));ret()
 elif '@Background@0GetLastSprite' in name:ret(0)
 elif '@Background@0GetFirstSprite' in name or '@Background@0GetNextSprite' in name:ret(0)
 elif '@Background@0GetCanvas' in name:ret(farvalue(canvas))
 elif '@Background@0GetBounds' in name:u.mem_write(lin(ar,2),struct.pack('<4h',0,0,options.width,options.height));ret()
 elif name=='@PortableModule@0GetControlValue$qs':
  if not options.chooser:raise RuntimeError('Actor probe unexpectedly queried module controls')
  ret([42,shipControl,30][ar[0]])
 elif name=='@XArtDatabase@0GetBounds$qssn5XRect':
  r=manifest['groups'][str(ar[2])]['frameRects'][str(ar[2]+ar[3])];u.mem_write(lin(ar,4),struct.pack('<4h',*r));ret(1)
 elif name=='_EmptyXRect':
  r=struct.unpack('<4h',u.mem_read(lin(ar),8));ret(r[2]<=r[0]or r[3]<=r[1])
 elif name=='_ZeroBaseXRect':
  p=lin(ar);r=struct.unpack('<4h',u.mem_read(p,8));
  u.mem_write(p,struct.pack('<4H',0,0,(r[2]-r[0])&65535,(r[3]-r[1])&65535));ret(ar[0]|ar[1]<<16)
 elif name=='_PtInXRect':
  x,y=struct.unpack('<2h',u.mem_read(lin(ar),4));r=struct.unpack('<4h',u.mem_read(lin(ar,2),8));ret(r[0]<=x<r[2]and r[1]<=y<r[3])
 elif name=='_InsetXRect':
  p=lin(ar);r=list(struct.unpack('<4h',u.mem_read(p,8)));dx,dy=[v if v<32768 else v-65536 for v in ar[2:4]];u.mem_write(p,struct.pack('<4h',r[0]+dx,r[1]+dy,r[2]-dx,r[3]-dy));ret(ar[0]|ar[1]<<16)
 elif name=='_UnionXRect':
  r=list(struct.unpack('<4h',u.mem_read(lin(ar),8)));t=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));o=[min(r[0],t[0]),min(r[1],t[1]),max(r[2],t[2]),max(r[3],t[3])];u.mem_write(lin(ar,4),struct.pack('<4h',*o));ret(ar[4]|ar[5]<<16)
 elif name=='_CenterXRect':
  p=lin(ar);r=list(struct.unpack('<4h',u.mem_read(p,8)));t=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));dx=int((t[0]+t[2]-r[0]-r[2])/2);dy=int((t[1]+t[3]-r[1]-r[3])/2);u.mem_write(p,struct.pack('<4h',r[0]+dx,r[1]+dy,r[2]+dx,r[3]+dy));ret(ar[0]|ar[1]<<16)
 elif name=='_SectXRect':
  r=struct.unpack('<4h',u.mem_read(lin(ar),8));t=struct.unpack('<4h',u.mem_read(lin(ar,2),8));o=[max(r[0],t[0]),max(r[1],t[1]),min(r[2],t[2]),min(r[3],t[3])];valid=o[2]>o[0]and o[3]>o[1];u.mem_write(lin(ar,4),struct.pack('<4h',*(o if valid else [0,0,0,0])));ret(int(valid))
 elif name=='canvas-148':events.append(dict(kind='imagePalette',canvas=lin(ar),bitmap=images[lin(ar,2)],rect=list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),palette=lin(ar,6),colours=palettes[lin(ar,6)][:]));ret()
 elif '@XCanvas@0FlipCanvas' in name:events.append(dict(kind='flip',canvas=lin(ar),rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8))),xy=ar[4:6]));ret()
 elif '@XImage@0LoadMask' in name:images[lin(ar)]='mask-'+str(ar[2]+ar[3]);ret(1)
 elif name=='@XPalette@0SetPaletteSize$qus':palettes[lin(ar)]=(palettes[lin(ar)]+[[0,0,0]]*ar[2])[:ar[2]];ret()
 elif name=='canvas-44':fontCurrent=lin(ar,2);ret()
 elif name=='canvas-28':
  index=ar[2]+ar[3]*65536;colour=rgbIndices.get(index,activePalette[index] if index<len(activePalette) else [0,0,0]);ret()
 elif name=='canvas-40':ret()
 elif 'GetDepth' in name:ret(8)
 elif name=='@XCanvas@0GetPixels$qv':ret(farvalue(canvas))
 elif name=='date':u.mem_write(lin(ar),struct.pack('<2H',1992,0x0301));ret()
 elif name=='time':u.mem_write(lin(ar),struct.pack('<2H',0x0c22,0x3800));ret()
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
 elif 'IOffScreenCanvas' in name:bounds[lin(ar)]=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));events.append(dict(canvas=lin(ar),kind='offscreen',rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)))));ret()
 elif name in ['canvas-0','canvas-68','canvas-72']:ret()
 elif name=='canvas-84':events.append(dict(canvas=lin(ar),kind='point',xy=list(struct.unpack('<2h',u.mem_read(lin(ar,2),4))),colour=colour));ret()
 elif name in ['canvas-20','canvas-32','canvas-48','canvas-52','canvas-56','canvas-60','canvas-176']:events.append(dict(canvas=lin(ar),kind=name,value=ar[2]));ret()
 elif name in ['canvas-92','canvas-96','canvas-100','canvas-104']:
  events.append(dict(canvas=lin(ar),kind={'canvas-92':'frameRect','canvas-96':'fillRect','canvas-100':'frameEllipse','canvas-104':'fillEllipse'}[name],rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8))),colour=colour));ret()
 elif '@XHandle@0$bctr' in name:
  p=lin(ar) or alloc(32);t=alloc(32);u.mem_write(p,struct.pack('<2H',*ptr(t)));
  for slot in range(0,32,4):u.mem_write(t+slot,struct.pack('<2H',*trap('handle-'+str(slot))))
  ret(farvalue(p))
 elif name=='handle-4':handles[lin(ar)]=alloc(ar[2]+65536*ar[3]);ret()
 elif name=='handle-12':ret(farvalue(handles[lin(ar)]))
 elif name in ['handle-0','handle-20']:ret()
 elif '@Sprite@0GetImageRect' in name:u.mem_write(lin(ar,2),bytes(u.mem_read(lin(ar)+0x14,8)));ret()
 elif '@Sprite@0SetImageRect' in name:u.mem_write(lin(ar)+0x14,bytes(u.mem_read(lin(ar,2),8)));ret()
 elif '@Sprite@0SetMaskRect' in name:u.mem_write(lin(ar)+0x20,bytes(u.mem_read(lin(ar,2),8)));ret()
 elif '@Sprite@0MoveSprite$qss' in name:
  p=lin(ar)+0x28;r=list(struct.unpack('<4h',u.mem_read(p,8)));dx,dy=[v if v<32768 else v-65536 for v in ar[2:4]];r=[r[0]+dx,r[1]+dy,r[2]+dx,r[3]+dy];u.mem_write(p,struct.pack('<4h',*r));events.append(dict(kind='move',rect=r));ret()
 elif '@Sprite@0MoveSpriteTo' in name:u.mem_write(lin(ar)+0x28,bytes(u.mem_read(lin(ar,2),8)));events.append(dict(kind='move',rect=list(struct.unpack('<4h',u.mem_read(lin(ar)+0x28,8)))));ret()
 elif 'ISprite' in name:
  target=lin(ar);u.mem_write(target+0x10,struct.pack('<2H',*ar[2:4]));u.mem_write(target+0x1c,struct.pack('<2H',*ar[6:8]));u.mem_write(target+0x14,bytes(u.mem_read(lin(ar,4),8)));u.mem_write(target+0x20,bytes(u.mem_read(lin(ar,8),8)));u.mem_write(target+0x28,bytes(u.mem_read(lin(ar,10),8)));u.mem_write(target+0xc,struct.pack('<2H',*ar[12:14]))
  sprites[lin(ar)]={'image':lin(ar,2),'imageRect':list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),'mask':lin(ar,6),'maskRect':list(struct.unpack('<4h',u.mem_read(lin(ar,8),8))),'rect':list(struct.unpack('<4h',u.mem_read(lin(ar,10),8)))};events.append(dict(canvas=lin(ar),kind='sprite-init',object=lin(ar),**sprites[lin(ar)]));ret()
 elif name=='service-Sprite-4':sprites[lin(ar)]['rect']=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));ret()
 elif name=='service-Sprite-8':events.append(dict(canvas=lin(ar),kind='sprite',**sprites[lin(ar)]));ret()
 elif '@XRegion@0RectRegion' in name or '@XRegion@0EllipseRegion' in name:regions[lin(ar)]=[dict(kind='ellipse' if 'Ellipse' in name else 'rect',rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8))))];ret()
 elif '@XRegion@0UnionRegion' in name:regions[lin(ar,4)]=regions.get(lin(ar),[])[:]+regions.get(lin(ar,2),[])[:];ret()
 elif name=='canvas-12':clips[lin(ar)]=regions.get(lin(ar,2));events.append(dict(canvas=lin(ar),kind='clip',shapes=clips[lin(ar)]));ret()
 elif name=='canvas-80':regions[lin(ar,2)]=clips.get(lin(ar));ret()
 elif '@Sprite@0GetSpriteRect' in name:u.mem_write(lin(ar,2),bytes(u.mem_read(lin(ar)+0x28,8)));ret()
 elif 'IBackground' in name:backgrounds[lin(ar)]={'canvas':lin(ar,2),'rect':list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),'sprites':[]};ret()
 elif '@Background@0AddSprite' in name:
  sprites[lin(ar,2)]['rect']=list(struct.unpack('<4h',u.mem_read(lin(ar,6),8)));backgrounds[lin(ar)]['sprites'].append(lin(ar,2));ret()
 elif '@Background@0Validate' in name:
  bg=backgrounds[lin(ar)];events.append(dict(canvas=bg['canvas'],kind='background-validate',rect=bg['rect'],sprites=[dict(sprites[p]) for p in bg['sprites']]));ret()
 elif '@XCanvas@0CopyPixelsMask$' in name:events.append(dict(canvas=lin(ar),kind='copyMask',fromCanvas=lin(ar,2),maskCanvas=lin(ar,4),source=list(struct.unpack('<4h',u.mem_read(lin(ar,6),8))),maskRect=list(struct.unpack('<4h',u.mem_read(lin(ar,8),8))),rect=list(struct.unpack('<4h',u.mem_read(lin(ar,10),8)))));ret()
 elif '@XCanvas@0CopyPixels$' in name:events.append(dict(canvas=lin(ar),kind='copy',fromCanvas=lin(ar,2),source=list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),rect=list(struct.unpack('<4h',u.mem_read(lin(ar,6),8)))));ret()
 elif '@XImage@0LoadImage' in name:
  images[lin(ar)]=str(ar[2]+ar[3]);ret(1)
 elif '@XImage@0GetBounds' in name:
  bm=manifest['bitmaps'][images[lin(ar)].replace('mask-','')];u.mem_write(lin(ar,2),struct.pack('<4h',0,0,bm['w'],bm['h']));ret()
 elif name=='canvas-144':events.append(dict(canvas=lin(ar),kind='image',bitmap=images[lin(ar,2)],rect=list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),colour=colour));ret()
 elif '@XSound@0LoadSound' in name:events.append(dict(canvas=lin(ar),kind='sound-load',group=ar[2],index=ar[3]));ret(1)
 elif '@XPalette@0RotatePalette' in name:
  p=lin(ar);start,count,shift=ar[2:5];shift=shift if shift<32768 else shift-65536;old=palettes[p][:]
  for i in range(count):palettes[p][(start+(i+shift)%count)%len(old)]=old[(start+i)%len(old)]
  events.append(dict(kind='rotatePalette',palette=p,args=ar[2:5]));ret()
 elif '@XPalette@0SetPaletteEntry' in name:palettes[lin(ar)][ar[2]]=list(struct.unpack('<3H',u.mem_read(lin(ar,3),6)));ret()
 elif '@XPalette@0Copy' in name:palettes[lin(ar)]=palettes.get(lin(ar,2),[]);ret()
 elif '@XPalette@0LoadById' in name:
  from adextract import extract
  palettes[lin(ar)]=[[c*257 for c in rgb] for rgb in manifest['palettes'][str(ar[2])]];ret(1)
 elif name=='canvas-156':activePalette=palettes.get(lin(ar,2),[]);ret()
 elif '@XPalette@0GetNearestPaletteIndex' in name:
  colours=palettes[lin(ar)];target=struct.unpack('<3H',u.mem_read(lin(ar,2),6));ret(min(range(len(colours)),key=lambda i:sum(abs(colours[i][k]-target[k]) for k in range(3))))
 elif name=='@FSINF$QL':
  def sine(v):
   v=((v+32768)&65535)-32768;negative=v<0;v=abs(v)&255
   if v>128:v-=128;negative=not negative
   out=65536 if v==64 else struct.unpack_from('<H',a.segs[62]['data'],0x30a+2*v)[0];return -out if negative else out
  si=ar[1]if ar[1]<32768 else ar[1]-65536;b=sine(si);out=b+((sine(si+1)-b)>>8)*(ar[0]>>8);ret(out&0xffffffff);u.reg_write(UC_X86_REG_SP,u.reg_read(UC_X86_REG_SP)+4)
 elif name=='@FSINI$QS':
  x=ar[0] if ar[0]<32768 else ar[0]-65536;negative=x<0;x=abs(x)&255
  if x>128:x-=128;negative=not negative
  value=65536 if x==64 else struct.unpack_from('<H',a.segs[62]['data'],0x30a+2*x)[0];ret(-value if negative else value);u.reg_write(UC_X86_REG_SP,u.reg_read(UC_X86_REG_SP)+2)
 elif '@XSound@0GetSoundLength' in name:ret(1352)
 elif '@XSoundDevice@0Play' in name:events.append(dict(canvas=lin(ar),kind='play',sound=lin(ar,2)));ret(1)
 elif 'IXFont' in name:ret()
 elif '@XFont@0Load$qs'==name:fontmap[lin(ar)]=str(100+ar[2]);ret(1)
 elif name=='canvas-152':ret(1)
 elif name=='canvas-160':ret(farvalue(palette))
 elif name=='canvas-64':ret(farvalue(penOrigin))
 elif name=='canvas-36':u.mem_write(penOrigin,bytes(u.mem_read(lin(ar,2),4)));ret()
 elif name=='canvas-76':u.mem_write(lin(ar,2),struct.pack('<4h',*bounds.get(lin(ar),[0,0,options.width,options.height])));ret()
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
 elif name=='_OffsetXRect':
  p=lin(ar);r=struct.unpack('<4h',u.mem_read(p,8));dx,dy=(n if n<32768 else n-65536 for n in ar[2:4]);u.mem_write(p,struct.pack('<4h',r[0]+dx,r[1]+dy,r[2]+dx,r[3]+dy));ret(ar[0]|ar[1]<<16)
 elif name=='_MoveData':u.mem_write(lin(ar,2),bytes(u.mem_read(lin(ar),ar[4]+ar[5]*65536)));ret()
 elif 'GetFontMetrics' in name:ret(farvalue(metrics[lin(ar)]))
 elif 'MeasureText' in name:
  f=manifest['fonts'][fontmap[lin(ar)]];p=lin(ar,2);n=ar[4]+65536*ar[5];text=bytes(u.mem_read(p,n)).decode('cp1252');total=0;bm=manifest['bitmaps'][f['bitmap']]
  for c in text:
   i=ord(c)-33;total+=((f['offsets'][i+1] if i+1<len(f['offsets']) else bm['w'])-f['offsets'][i]) if 0<=i<len(f['offsets']) else f['space']
  ret(total)
 elif 'GetMilliseconds' in name:ret(clock)
 elif name=='setjmp' or 'PUSHFARCATCH' in name:ret(cleanup=4)
 elif name in ['catchptr','catchpop'] or 'AsynchCapable' in name or 'POPFARCATCH' in name:ret()
 elif name=='@XSlowTextThread@0$bctr$qv':
  p=lin(ar) or alloc();vt=alloc(40);u.mem_write(p,struct.pack('<HH',*ptr(vt)))
  for slot in range(0,40,4):u.mem_write(vt+slot,struct.pack('<HH',*trap('thread-'+str(slot))))
  threads[p]={'justify':0};ret(farvalue(p))
 elif name in ['@XObject@0$bdtr$qv','@XObject@0$bdele$qnv']:ret()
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
placeCalls=[0]
u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError(('Forbidden interrupt',a[1],hex(u.reg_read(UC_X86_REG_CS)),hex(u.reg_read(UC_X86_REG_IP)),list(history)))))
u.reg_write(UC_X86_REG_DS,sel(30));u.reg_write(UC_X86_REG_SS,0xe000)
def call(s,o,ar):
 saved=[u.reg_read(register)for register in[UC_X86_REG_SI,UC_X86_REG_DI]]
 u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(ar)),0,0xf000,*ar));u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_CS,sel(s));u.reg_write(UC_X86_REG_IP,o)
 u.emu_start(base(s)+o,0xfffff,count=1000000,timeout=1000000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Instruction/time limit exhausted')
 if saved!=[u.reg_read(register)for register in[UC_X86_REG_SI,UC_X86_REG_DI]]:raise RuntimeError('Source call corrupted callee-saved SI/DI; verify service ABI')
 return u.reg_read(UC_X86_REG_AX)+16*u.reg_read(UC_X86_REG_DX)



if options.rolling_math:
 def rolling_math(offset,values):
  ar=[part for value in values for part in[value&65535,(value>>16)&65535]]
  u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(ar)),0,0xf000,*ar))
  for reg,value in[(UC_X86_REG_SP,0xff00),(UC_X86_REG_BP,0),(UC_X86_REG_CS,0x4000),(UC_X86_REG_IP,offset)]:u.reg_write(reg,value)
  u.emu_start(0x40000+offset,0xfffff,count=10000,timeout=1000000)
  if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Original rolling math budget exhausted')
  value=u.reg_read(UC_X86_REG_AX)+(u.reg_read(UC_X86_REG_DX)<<16)
  return value if value<0x80000000 else value-0x100000000
 roots=[];divisions=[];seed=1992
 for value in[0,1,2,3,4,5,25,40,65536,16777215,16777216,16777217,20000000,0x7fffffff,-1,-2147483648]:
  roots.append([value,rolling_math(652,[value]),rolling_math(927,[value])])
 for numerator,denominator in[(0,0),(1,0),(-1,0),(1,2),(-1,2),(1,-2),(-1,-2),(65536,65536),(-2147483648,1),(1,-2147483648)]:
  divisions.append([numerator,denominator,rolling_math(1640,[denominator,numerator])])
 for i in range(1024):
  seed=(seed*1664525+1013904223)&0xffffffff;value=seed if seed<0x80000000 else seed-0x100000000
  roots.append([value,rolling_math(652,[value]),rolling_math(927,[value])])
  seed=(seed*1664525+1013904223)&0xffffffff;denominator=seed if seed<0x80000000 else seed-0x100000000
  divisions.append([value,denominator,rolling_math(1640,[denominator,value])])
 options.output.write_text(json.dumps(dict(roots=roots,divisions=divisions),separators=(',',':'))+'\n');print('Original Rolling math',len(roots),'roots',len(divisions),'divisions');raise SystemExit
if options.constructors:
 rows=[]
 for factory,segment in enumerate([12,19,20,11,4,7,23,22,5,21,6,16,18]):
  call(1,0x408,[1992]);before=struct.unpack('<I',u.mem_read(base(30)+0x544,4))[0];p=call(segment,0,[0,0]);after=struct.unpack('<I',u.mem_read(base(30)+0x544,4))[0]
  if before!=after:raise RuntimeError('Constructor unexpectedly consumed original PRNG')
  rows.append(dict(factory=factory,segment=segment,order=rw(p+0x70),weight=rw(p+0x72)))
 options.output.write_text(json.dumps(rows,separators=(',',':'))+'\n');print('Original13 constructor orders/weights, no RNG draws');raise SystemExit
if options.sine:
 def mathcall(offset,ar):
  u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(ar)),0,0xf000,*ar))
  for register,value in[(UC_X86_REG_SP,0xff00),(UC_X86_REG_BP,0),(UC_X86_REG_CS,0x4000),(UC_X86_REG_IP,offset)]:u.reg_write(register,value)
  u.emu_start(0x40000+offset,0xfffff,count=10000,timeout=1000000)
  if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Math instruction/time budget')
  result=u.reg_read(UC_X86_REG_AX)+(u.reg_read(UC_X86_REG_DX)<<16);return result if result<0x80000000 else result-0x100000000
 rows=[]
 for integer in range(-258,259):
  for fraction in[0,1,255,256,32767,32768,65280,65535]:
   value=(integer<<16)+fraction;rows.append([value,mathcall(298,[value&65535,(value>>16)&65535])])
 options.output.write_text(json.dumps(dict(sine=list(struct.unpack_from('<129H',a.segs[62]['data'],0x30a)),rows=rows),separators=(',',':'))+'\n');print(len(rows),'original FSINF cases');raise SystemExit
if options.chooser:
 traps[base(15)+0x6b5]='sky-ready';traps[base(15)+0x7dc]='sky-ready'
 main=alloc(120);u.mem_write(main,bytes(120));u.mem_write(main+6,struct.pack('<I',0xffffffff));ww(main+10,3);ww(main+0x12,1);ww(main+0x26,13);ww(main+0x36,13);u.mem_write(main+0x16,struct.pack('<2H',*ptr(canvas)))
 bg=alloc(64);backgrounds[bg]={'canvas':canvas,'rect':[0,0,options.width,options.height],'sprites':[]};u.mem_write(main+0x38,struct.pack('<2H',*ptr(bg)));actors=[]
 for index in range(13):
  p=alloc(160);table=alloc(72);u.mem_write(p,struct.pack('<2H',*ptr(table)))
  for slot,name in[(40,'fake-tick'),(44,'fake-tick'),(48,'fake-spawn'),(60,'fake-weight')]:u.mem_write(table+slot,struct.pack('<2H',*trap(name)))
  ww(p+0x6c,1);ww(p+0x72,[30,30,100,100,100,100,100,100,30,100,100,100,30][index]);actors.append(p);u.mem_write(main+0x3c+index*4,struct.pack('<2H',*ptr(p)))
 rows=[]
 for profile in range(240):
  seed=profile*257;call(1,0x408,[seed]);shipControl=[0,10,30,40,100][profile%5];clock=1000
  for index,p in enumerate(actors):ww(p+0x6e,int((profile+index)%7==0));ww(p+0x6c,int((profile+index)%11!=0))
  before=[dict(active=rw(p+0x6e),ready=rw(p+0x6c),weight=rw(p+0x72))for p in actors];u.mem_write(main+12,bytes(4));events.clear();call(2,0x90d,ptr(main))
  rows.append(dict(seed=seed,control=shipControl,before=before,rng=struct.unpack('<I',u.mem_read(base(30)+0x544,4))[0],next=struct.unpack('<I',u.mem_read(main+12,4))[0],events=[e for e in events if e['kind']=='spawn']))
 options.output.write_text(json.dumps(rows,separators=(',',':'))+'\n');print(len(rows),'original weighted chooser decisions under explicit actor contracts');raise SystemExit
if options.maximum:
 u.mem_write(soundvt+16,struct.pack('<2H',*trap('zero')));main=alloc(120);u.mem_write(main,bytes(120));ww(main+0x36,12);u.mem_write(main+0x28,bytes([0,1,3,4,5,6,7,8,9,10,11,12]));call(2,0x120c,[*ptr(main),8,1])
 options.output.write_text(json.dumps(dict(sourceHashes=SOURCE_HASHES,maximum=[rw(main+0x24),rw(main+0x22)]),separators=(',',':'))+'\n');print('Original ScreenBackground maximum',rw(main+0x24),rw(main+0x22));raise SystemExit
shipclasses=[12,19,20,11,4,7,23,22,5,21,6,16,18]
call(1,0x408,[options.seed]);call(1,0x41b,[]);call(14,0x2c,[u.reg_read(UC_X86_REG_AX),0]);ctorSeed=struct.unpack('<I',u.mem_read(base(30)+0x544,4))[0]
obj=call(shipclasses[options.ship],0,[0,0]);assert struct.unpack('<I',u.mem_read(base(30)+0x544,4))[0]==ctorSeed
rect=alloc(8);u.mem_write(rect,struct.pack('<4h',0,0,options.width,options.height));u.mem_write(base(30)+0x55e,struct.pack('<4h',0,0,options.width,options.height))
def virtual(slot,args):
 vt=rw(obj)+16*rw(obj+2);address=rw(vt+slot)+16*rw(vt+slot+2)
 sg=next(k for k,v in bases.items()if v<=address<v+len(m.segs[k-1]['data']));return call(sg,address-base(sg),[*ptr(obj),*args])
virtual(36,[options.memory,*ptr(canvas),*ptr(rect)]);bg=alloc(64);backgrounds[bg]={'canvas':canvas,'rect':[0,0,options.width,options.height],'sprites':[]};virtual(56,ptr(bg))
if options.lifecycle and options.ship==2:
 def motion(p):
  signed=lambda at:struct.unpack('<i',u.mem_read(p+at,4))[0]
  return [*struct.unpack('<4h',u.mem_read(p+0x28,8)),signed(0x74),signed(0x78),signed(0x7c),*struct.unpack('<2h',u.mem_read(p+0x80,4)),bool(rw(p+0x84)+rw(p+0x86)),rw(p+0x8c),*[signed(at)for at in[0x8e,0x92,0x96,0x9a,0x9e,0xa2,0xa6]]]
 def rolling_state():
  child=rw(obj+0x14e)+16*rw(obj+0x150)
  return [struct.unpack('<I',u.mem_read(base(30)+0x544,4))[0],struct.unpack('<I',u.mem_read(base(30)+0x154,4))[0],rw(obj+0x6c),rw(obj+0x6e),
   struct.unpack('<h',u.mem_read(obj+0x14a,2))[0],struct.unpack('<h',u.mem_read(obj+0x14c,2))[0],struct.unpack('<h',u.mem_read(obj+0x166,2))[0],
   *[struct.unpack('<I',u.mem_read(obj+at,4))[0]for at in[0x152,0x156,0x15a,0x168]],rw(obj+0x162),rw(obj+0x164),rw(obj+0x16c),motion(obj),motion(child)]
 for _ in range(1000):
  virtual(40,[])
  if rw(obj+0x6c):break
 else:raise RuntimeError('Rolling bank did not finish loading')
 if options.rolling_rotation:
  rows=[];clock=1000
  for current in range(20):
   for wanted in range(20):
    call(14,0x2c,[1992,0]);ww(obj+0x14a,current);ww(obj+0x166,wanted);ww(obj+0x14c,0)
    u.mem_write(obj+0x15a,bytes(4));u.mem_write(obj+0x168,bytes(4));virtual(44,[])
    rows.append([current,wanted,struct.unpack('<h',u.mem_read(obj+0x14a,2))[0],struct.unpack('<I',u.mem_read(base(30)+0x154,4))[0],struct.unpack('<I',u.mem_read(obj+0x168,4))[0],struct.unpack('<I',u.mem_read(obj+0x15a,4))[0]])
  options.output.write_text(json.dumps(rows,separators=(',',':'))+'\n');print('Original400 Rolling heading/wrap/tie cases');raise SystemExit
 initial=rolling_state();rows=[]
 for index in range(options.ticks):
  clock=index*options.tick_ms;events.clear();attempt=index%50==0;returned=virtual(48,[])if attempt else None;virtual(44,[])
  rows.append([clock,returned,*rolling_state()])
 options.output.write_text(json.dumps(dict(seed=options.seed,viewport=[options.width,options.height],period=options.tick_ms,reject=options.reject,initial=initial,rows=rows),separators=(',',':'))+'\n');print('Original Rolling lifecycle',len(rows),'callbacks');raise SystemExit
if options.lifecycle and options.ship==12:
 def lifecycle_state():
  melt=rw(obj+0x80)+16*rw(obj+0x82);path=rw(obj+0x84)+16*rw(obj+0x86)
  return [struct.unpack('<I',u.mem_read(base(30)+0x544,4))[0],struct.unpack('<I',u.mem_read(ab[63]+0x9e8,4))[0],
   rw(obj+0x6e),*struct.unpack('<4h',u.mem_read(obj+0x28,8)),rw(obj+0x88),rw(melt+0x6a),bool(rw(melt+0x22)+rw(melt+0x24)),rw(obj+0x8e),
   struct.unpack('<I',u.mem_read(obj+0x8a,4))[0],rw(obj+0x90),*struct.unpack('<4h',u.mem_read(path+4,8)),
   *struct.unpack('<3i',u.mem_read(path+0x14,12))]
 for _ in range(1000):
  virtual(40,[])
  if rw(obj+0x6c):break
 else:raise RuntimeError('Melt did not finish loading')
 initial=lifecycle_state();rows=[]
 for index in range(options.ticks):
  clock=index*options.tick_ms;events.clear();returned=virtual(48,[])if index%50==0 else None;virtual(44,[])
  program=[[*c['rect'],*c['colour']]for c in events if c['kind']=='fillRect']
  if program and len(program)!=17:raise RuntimeError(('Unexpected gray program',len(program)))
  digest=hashlib.sha256(json.dumps(program,separators=(',',':')).encode()).hexdigest()if program else None
  rows.append([clock,returned is not None,*lifecycle_state(),digest])
 options.output.write_text(json.dumps(dict(seed=options.seed,viewport=[options.width,options.height],period=options.tick_ms,reject=options.reject,initial=initial,rows=rows),separators=(',',':'))+'\n');print('Original Melt lifecycle',len(rows),'callbacks');raise SystemExit
if options.lifecycle and options.ship==3:
 def one(p):
  signed=lambda at:struct.unpack('<i',u.mem_read(p+at,4))[0]
  return [*struct.unpack('<4h',u.mem_read(p+0x28,8)),*struct.unpack('<4h',u.mem_read(p+0x62,8)),rw(p+0x6c),rw(p+0x6e),*[signed(o)for o in[0x74,0x78,0x7c,0x80,0x84]],struct.unpack('<I',u.mem_read(p+0x92,4))[0],rw(p+0x88)]
 def state():return [struct.unpack('<I',u.mem_read(base(30)+0x544,4))[0],one(obj),*[one(rw(obj+o)+16*rw(obj+o+2))for o in[0x98,0x9c]]]
 for _ in range(1000):
  virtual(40,[])
  if rw(obj+0x6c):break
 else:raise RuntimeError('Warp did not finish loading')
 initial=state();rows=[]
 for index in range(options.ticks):
  clock=index*options.tick_ms;events.clear();returned=virtual(48,[])if index%50==0 else None;virtual(44,[]);rows.append([clock,returned,*state()])
 options.output.write_text(json.dumps(dict(seed=options.seed,viewport=[options.width,options.height],reject=options.reject,initial=initial,rows=rows),separators=(',',':'))+'\n');print('Original Warp lifecycle',len(rows),'three-actor updates');raise SystemExit
if options.lifecycle:
 if options.ship not in [0,1,8]:raise ValueError('Lifecycle sequence currently qualifies zoom and Borg components')
 def lifecycle_state():
  row=dict(seed=struct.unpack('<I',u.mem_read(base(30)+0x544,4))[0],state=bytes(u.mem_read(obj,130)).hex())
  if options.ship in [0,1]:
   loader=rw(obj+0x74)+16*rw(obj+0x76);handle=rw(loader+0x10)+16*rw(loader+0x12)
   row.update(loader=bytes(u.mem_read(loader,34)).hex(),frames=bytes(u.mem_read(handles[handle],168)).hex())
  return row
 if options.ship==8:
  for _ in range(1000):
   virtual(40,[])
   if rw(obj+0x6c):break
  else:raise RuntimeError('Original Borg loading did not complete')
 initial=lifecycle_state();initial['commands']=events[:];rows=[]
 for index in range(options.ticks):
  clock=index*options.tick_ms;events.clear()
  if options.ship in [0,1]:virtual(40,[])
  attempt=index%100==(0 if options.ship==8 else 20);returned=virtual(48,[])if attempt else None
  admission=int(rw(obj+0x6e))if attempt else None
  virtual(44,[])
  # Borg inherits the declared base Sprite.Draw service; the original zoom
  # class has its own Draw and executes that original request sequence here.
  if options.draw and options.ship in [0,1]and rw(obj+0x6e):virtual(8,ptr(canvas))
  rows.append(dict(at=clock,spawnActive=admission,spawnReturn=returned,**lifecycle_state(),commands=events[:]))
 result=dict(sourceHashes=SOURCE_HASHES,factory=options.ship,memory=options.memory,componentSeed=options.seed,viewport=[options.width,options.height],reject=options.reject,initial=initial,rows=rows)
 if options.ship==8:result['jitter']=list(struct.unpack_from('<6h',u.mem_read(base(30)+0x100,12)))
 options.output.write_text(json.dumps(result,separators=(',',':'))+'\n');print('Original actor lifecycle',options.ship,len(rows),'explicit component callbacks');raise SystemExit
if options.ship in [0,1,8]:raise ValueError('Use --lifecycle for zoom/Borg source components')
for _ in range(1000):
 virtual(40,[])
 if rw(obj+0x6c):break
else:raise RuntimeError('Original loading did not complete')
def state():return dict(seed=struct.unpack('<I',u.mem_read(base(30)+0x544,4))[0],customSeed=struct.unpack('<I',u.mem_read(base(30)+0x154,4))[0],state=bytes(u.mem_read(obj,256)).hex())
before=state();virtual(48,[]);initial=state();initial['commands']=events[:]
if options.ship==11:
 p=rw(obj+0x7e)+16*rw(obj+0x80);initial['path']=bytes(u.mem_read(p,34)).hex()
rows=[]
for index in range(options.ticks):
 clock=index*20;events.clear();virtual(44,[])
 if options.draw and rw(obj+0x6e):virtual(8,ptr(canvas))
 rows.append(dict(at=clock,**state(),commands=events[:]))
options.output.write_text(json.dumps(dict(sourceHashes=SOURCE_HASHES,ship=options.ship,componentSeed=options.seed,viewport=[options.width,options.height],reject=options.reject,draw=options.draw,beforeSpawn=before,initial=initial,rows=rows),separators=(',',':'))+'\n')
print('Original Space actor',options.ship,'spawn +',len(rows),'Time callbacks','with Draw'if options.draw else'')
