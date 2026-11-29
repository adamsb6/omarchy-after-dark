#!/usr/bin/env python3
"""Execute original Food Dispenser initialization and its ten-phase controller.

Optional research dependency: Unicorn. Hash-qualified original files are read
only. Graphics/canvas/font objects are bounded in-memory contracts. Background
validation dispatches the actual original5:0116 DoorSprite callback, preserving
its two random food choices, original crop geometry and x87 positioning. Each
nested callback saves/restores its caller context and private stack, without
executing any Windows or host API. The original20d2 audio busy-wait receives a
declared monotonic clock advance to the clip's known end; requested and returned
call times are both recorded. This proves control and raster commands, not
historical CPU performance. Native frames qualify the separate artwork.
Unknown services, code outside module arithmetic, and all interrupts abort.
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
options=parser.parse_args()
SOURCE_HASHES={'PANELS.AD': '570d7284142c5d147223e5f3934955af11d061c2259e6d74686620c9df7261b5', 'AD_MOD.DLL': 'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306', 'ST_SND.DLL': '127044f4e7c86ed7b6a024061f80bbd7b153235ded34465ba6b46b095908cd17', 'ST_RESDB.DLL': '6d877ba1d72b901e1f97ad1d3c95bfb42a4edb7653f0b26539fa4b20a5907656'}
for name,expected in SOURCE_HASHES.items():
 if hashlib.sha256((options.source/name).read_bytes()).hexdigest()!=expected:raise ValueError('Unqualified original '+name)
history=deque(maxlen=20);seen_services=set();pending=[]
QUALIFIED_SERVICES=set(["('ordinal', 'GDI', 34)", '@Background@0$bctr$qv', '@Background@0AddSprite$qn6Spritet1n5XRect', '@Background@0IBackground$qn7XCanvasn5XRectsss', '@Background@0Validate$qv', '@POPFARCATCH$QV', '@PUSHFARCATCH$QNQL$V', '@Sprite@0$bctr$qv', '@Sprite@0GetImageRect$qn5XRect', '@Sprite@0ISprite$qn7XCanvasn5XRectt1t2t2n10Background', '@Sprite@0MoveSpriteTo$qn5XRect', '@Sprite@0SetImageRect$qn5XRect', '@Sprite@0SetMaskRect$qn5XRect', '@WinOffScreenCanvas@0$bctr$qv', '@WinOffScreenCanvas@0IOffScreenCanvas$qnx5XRectnx7XCanvass', '@XCanvas@0CopyPixels$qn7XCanvasnx5XRectt2', '@XCanvas@0GetDepth$qv', '@XCanvas@0GetPixels$qv', '@XImage@0$bctr$qv', '@XImage@0GetBounds$qn5XRect', '@XImage@0LoadImage$qss', '@XObject@0$bctr$qv', '@XObject@0$bnew$qui', '@XRegion@0$bctr$qv', '@XRegion@0RectRegion$qnx5XRect', '@XRegion@0UnionRegion$qnx7XRegionn7XRegion', '@XSound@0$bctr$qv', '@XSound@0GetSoundLength$qv', '@XSound@0LoadSound$qss', '@XSoundDevice@0Play$qnx6XSound', '@XTimer@0GetMilliseconds$qv', '_OffsetXRect', '_SetXPoint', '_SetXRGBColor', '_SetXRect', '_ZeroBaseXRect', 'canvas-104', 'canvas-12', 'canvas-144', 'canvas-176', 'canvas-24', 'canvas-36', 'canvas-64', 'canvas-68', 'canvas-72', 'canvas-76', 'canvas-88', 'canvas-92', 'canvas-96', 'catchpop', 'catchptr', 'service-Sprite-4', 'setjmp'])
from ne16 import NE
from admission import sound_lengths
sound_lengths_ms=sound_lengths(options.source/'ST_SND.DLL')['milliseconds'];sound_ids={}

from unicorn import *
from unicorn.x86_const import *
m=NE(options.source/'PANELS.AD');a=NE(options.source/'AD_MOD.DLL');manifest=json.loads((REPO/'all/art/startrek/ship-panels/index.json').read_text())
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
traps={};ext={};vars={};newptr=0x80000;events=[];clock=0;images={};origin=(0,0);fontCurrent=None;colour=None;gstates=[];threads={}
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
for s,o,name in [(1,0xc7a,'date'),(1,0xc8f,'time'),(1,12585,'setjmp'),(15,0,'catchptr'),(15,57,'catchpop')]:traps[base(s)+o]=name
fontmap={};metrics={};sprites={};polygons={};palettes={};rgbIndices={};activePalette=[];regions={};clips={};bounds={};backgrounds={};ds=base(17)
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
def hook(_u,address,size,_):
 global fontCurrent,colour,activePalette,clock
 if address==0xf0000:u.emu_stop();return
 # no text-init hooks
 name=traps.get(address)
 if name is not None and name not in QUALIFIED_SERVICES:raise RuntimeError(('Unqualified service',name))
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
 elif 'IOffScreenCanvas' in name:bounds[lin(ar)]=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));events.append(dict(canvas=lin(ar),kind='offscreen',rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)))));ret()
 elif name in ['canvas-0','canvas-68','canvas-72']:ret()
 elif name=='canvas-84':events.append(dict(canvas=lin(ar),kind='point',xy=list(struct.unpack('<2h',u.mem_read(lin(ar,2),4))),colour=colour));ret()
 elif name in ['canvas-20','canvas-32','canvas-48','canvas-52','canvas-56','canvas-60','canvas-176']:events.append(dict(canvas=lin(ar),kind=name,value=ar[2]));ret()
 elif name in ['canvas-92','canvas-96','canvas-100','canvas-104']:
  events.append(dict(canvas=lin(ar),kind={'canvas-92':'frameRect','canvas-96':'fillRect','canvas-100':'frameEllipse','canvas-104':'fillEllipse'}[name],rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8))),colour=colour));ret()
 elif 'ISprite' in name:
  sprites[lin(ar)]={'image':lin(ar,2),'imageRect':list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),'mask':lin(ar,6),'maskRect':list(struct.unpack('<4h',u.mem_read(lin(ar,8),8))),'rect':list(struct.unpack('<4h',u.mem_read(lin(ar,10),8)))};events.append(dict(canvas=lin(ar),kind='sprite-init',object=lin(ar),**sprites[lin(ar)]));ret()
 elif name=='service-Sprite-4':sprites[lin(ar)]['rect']=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));ret()
 elif name=='service-Sprite-8':events.append(dict(canvas=lin(ar),kind='sprite',**sprites[lin(ar)]));ret()
 elif '@XRegion@0RectRegion' in name or '@XRegion@0EllipseRegion' in name:regions[lin(ar)]=[dict(kind='ellipse' if 'Ellipse' in name else 'rect',rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8))))];ret()
 elif '@XRegion@0UnionRegion' in name:regions[lin(ar,4)]=regions.get(lin(ar),[])[:]+regions.get(lin(ar,2),[])[:];ret()
 elif name=='canvas-12':clips[lin(ar)]=regions.get(lin(ar,2));events.append(dict(canvas=lin(ar),kind='clip',shapes=clips[lin(ar)]));ret()
 elif name=='canvas-80':regions[lin(ar,2)]=clips.get(lin(ar));ret()
 elif '@Sprite@0GetSpriteRect' in name:u.mem_write(lin(ar,2),struct.pack('<4h',*sprites[lin(ar)]['rect']));ret()
 elif '@Sprite@0GetImageRect' in name:u.mem_write(lin(ar,2),struct.pack('<4h',*sprites[lin(ar)]['imageRect']));ret()
 elif '@Sprite@0MoveSpriteTo' in name:sprites[lin(ar)]['rect']=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));ret()
 elif '@Sprite@0SetMaskRect' in name:sprites[lin(ar)]['maskRect']=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));ret()
 elif '@Sprite@0SetImageRect' in name:sprites[lin(ar)]['imageRect']=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));ret()
 elif 'IBackground' in name:backgrounds[lin(ar)]={'canvas':lin(ar,2),'rect':list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),'sprites':[]};ret()
 elif '@Background@0AddSprite' in name:
  sprites[lin(ar,2)]['rect']=list(struct.unpack('<4h',u.mem_read(lin(ar,6),8)));backgrounds[lin(ar)]['sprites'].append(lin(ar,2));ret()
 elif '@Background@0Validate' in name:
  bg=backgrounds[lin(ar)];callbacks=[(5,0x116,[*ptr(p),*ptr(bg['canvas'])]) for p in bg['sprites'] if rw(p)==0x539 and rw(p+2)==sel(5) and rw(p+0x62)]
  events.append(dict(canvas=bg['canvas'],kind='background-validate',rect=bg['rect'],sprites=[dict(sprites[p]) for p in bg['sprites']]))
  if callbacks:pending.append((u.context_save(),callbacks));u.emu_stop()
  else:ret()
 elif '@XCanvas@0CopyPixels$' in name:events.append(dict(canvas=lin(ar),kind='copy',fromCanvas=lin(ar,2),source=list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),rect=list(struct.unpack('<4h',u.mem_read(lin(ar,6),8)))));ret()
 elif '@XImage@0LoadImage' in name:
  images[lin(ar)]=str(ar[2]+ar[3]);ret(1)
 elif '@XImage@0GetBounds' in name:
  bm=manifest['bitmaps'][images[lin(ar)]];u.mem_write(lin(ar,2),struct.pack('<4h',0,0,bm['w'],bm['h']));ret()
 elif name=='canvas-144':events.append(dict(canvas=lin(ar),kind='image',bitmap=images[lin(ar,2)],rect=list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),colour=colour));ret()
 elif '@XSound@0LoadSound' in name:
  sound_ids[lin(ar)]=ar[2]+ar[3];events.append(dict(canvas=lin(ar),kind='sound-load',group=ar[2],index=ar[3]));ret(1)
 elif '@XPalette@0SetPaletteEntry' in name:palettes[lin(ar)][ar[2]]=list(struct.unpack('<3H',u.mem_read(lin(ar,3),6)));ret()
 elif '@XPalette@0Copy' in name:palettes[lin(ar)]=palettes.get(lin(ar,2),[]);ret()
 elif '@XPalette@0LoadById' in name:
  from adextract import extract
  _,rs=extract(options.source/'PANELS.AD');raw=next(r.data for r in rs if r.type==32514 and r.id==ar[2]);version,count=struct.unpack_from('<2H',raw);palettes[lin(ar)]=[[c*257 for c in raw[4+4*i:7+4*i]] for i in range(count)];ret(1)
 elif name=='canvas-156':activePalette=palettes.get(lin(ar,2),[]);ret()
 elif '@XPalette@0GetNearestPaletteIndex' in name:
  colours=palettes[lin(ar)];target=struct.unpack('<3H',u.mem_read(lin(ar,2),6));ret(min(range(len(colours)),key=lambda i:sum(abs(colours[i][k]-target[k]) for k in range(3))))
 elif name=='@FSINI$QS':
  x=ar[0] if ar[0]<32768 else ar[0]-65536;negative=x<0;x=abs(x)&255
  if x>128:x-=128;negative=not negative
  value=65536 if x==64 else struct.unpack_from('<H',a.segs[62]['data'],0x30a+2*x)[0];ret(-value if negative else value);u.reg_write(UC_X86_REG_SP,u.reg_read(UC_X86_REG_SP)+2)
 elif '@XSound@0GetSoundLength' in name:ret(sound_lengths_ms[str(sound_ids[lin(ar)])])
 elif '@XSoundDevice@0Play' in name:events.append(dict(canvas=lin(ar),kind='play',sound=sound_ids[lin(ar,2)]));ret(1)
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
 elif name in ['setjmp','catchptr','catchpop'] or 'AsynchCapable' in name or 'PUSHFARCATCH' in name or 'POPFARCATCH' in name:ret()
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
u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError(('Forbidden interrupt',a[1],hex(u.reg_read(UC_X86_REG_CS)),hex(u.reg_read(UC_X86_REG_IP)),list(history)))))
u.mem_write(base(16)+6,struct.pack('<4h',0,0,640,480));u.reg_write(UC_X86_REG_DS,sel(17));u.reg_write(UC_X86_REG_SS,0xe000)
def call(s,o,ar):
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
 return u.reg_read(UC_X86_REG_AX)+16*u.reg_read(UC_X86_REG_DX)





def state():
 p=rw(obj+0xba)+rw(obj+0xbc)*16
 return dict(next=struct.unpack('<I',u.mem_read(obj+0x1c,4))[0],soundNext=struct.unpack('<I',u.mem_read(obj+0x92,4))[0],
 seed=struct.unpack('<I',u.mem_read(ds+0x624,4))[0],rect=list(struct.unpack('<4h',u.mem_read(obj+0xe2,8))),
 doors=[list(struct.unpack('<4h',u.mem_read(obj+0xca+8*i,8))) for i in range(3)],phase=u.mem_read(obj+0xee,1)[0],pulse=u.mem_read(obj+0xef,1)[0],lit=rw(obj+0xf0),velocity=struct.unpack('<b',u.mem_read(obj+0xf2,1))[0],frame=sprites[p]['imageRect'][0]//40)
rows=[];heap_start=newptr;constructors=[]
for seed in [1,42,1992,12345,0xdeadbeef]:
 newptr=heap_start;u.mem_write(ds+0x624,struct.pack('<I',seed));call(5,0,[0,0])
 constructors.append(dict(kind='door',seed=seed,finalSeed=struct.unpack('<I',u.mem_read(ds+0x624,4))[0]))
for seed in [1,42,1992,12345,0xdeadbeef]:
 newptr=heap_start;u.mem_write(heap_start,b'\0'*(0xd0000-heap_start));events.clear();clock=0
 u.mem_write(ds+0x624,struct.pack('<I',seed));obj=call(7,0,[0,0]);constructors.append(dict(kind='main',seed=seed,finalSeed=struct.unpack('<I',u.mem_read(ds+0x624,4))[0]));v=rw(obj)+rw(obj+2)*16;sg=(rw(v+54)*16-0x10000)//0x4000+1
 call(sg,rw(v+52),[*ptr(obj),*ptr(canvas),*ptr(point)])
 initial=state();initial_events=events[:];frames=[]
 clock=0
 while clock<=60000:
  requested=clock;events.clear();call(7,0x1c0d,list(ptr(obj)));frames.append(dict(requestedAt=requested,at=clock,expected=state(),commands=events[:]));clock+=20
 rows.append(dict(seed=seed,initial=initial,frames=[dict(requestedAt=f['requestedAt'],at=f['at'],expected=f['expected'],cues=[e['sound'] for e in f['commands'] if e['kind']=='play'],foodCopies=[dict(source=e['source'],rect=e['rect']) for e in f['commands'] if e['kind']=='copy'],buttonPaints=[dict(rect=e['rect'],colour=e['colour']) for e in f['commands'] if e['kind']=='fillRect' and e['canvas']==rw(obj+0xa6)+16*rw(obj+0xa8)]) for f in frames]))
callback_profiles=[]
p=rw(obj+0xbe)+16*rw(obj+0xc0)
for seed in range(200):
 slot=seed%3;events.clear();u.mem_write(ds+0x624,struct.pack('<I',seed))
 call(5,0xfc,[*ptr(p),slot]);call(5,0x116,[*ptr(p),*ptr(canvas)])
 callback_profiles.append(dict(seed=seed,slot=slot,finalSeed=struct.unpack('<I',u.mem_read(ds+0x624,4))[0],
  copies=[dict(source=e['source'],rect=e['rect']) for e in events if e['kind']=='copy']))
options.output.write_text(json.dumps(dict(sourceHashes=SOURCE_HASHES,services=sorted(seen_services),soundMilliseconds={'1905':sound_lengths_ms['1905']},profiles=rows,foodCallbacks=callback_profiles,constructors=constructors),separators=(',',':'))+'\n')
print(sum(len(r['frames']) for r in rows),'original Food Dispenser ticks and actual random-food callbacks')
