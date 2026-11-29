#!/usr/bin/env python3
"""Private, bounded canvas contracts for the Communications original-code oracle.

Imported only by comms_text_oracle.py. Optional research dependency: Unicorn.
Pinned COMMS/AD_MOD original NE code runs in one MiB of private memory. Fonts,
resource metadata, drawing, clock, allocation and audio are explicit in-memory
contracts; no Windows or host API is exposed. Unknown imports, interrupts,
escaped code, relocation cycles, heap exhaustion and execution bounds abort.
Dirty-region rasterization is not emulated. This qualifies emitted commands
and source controller arithmetic, not GDI rasterization or native AV timing.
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
parser.add_argument('--style',choices=['subspace10','subspace24','klingon30','horta22','beam10','beam24'],default='horta22')
parser.add_argument('--beam-mode',choices=['page','arithmetic','palette'],default='page')
parser.add_argument('--beam-hooks',choices=['block','instruction'],default='block')
parser.add_argument('--ticks',type=int,default=1000)
parser.add_argument('--step',type=int,default=20)
parser.add_argument('--message',default='Captain, we are entering the Neutral Zone.')
parser.add_argument('--width',type=int,default=640)
parser.add_argument('--height',type=int,default=480)
parser.add_argument('--seed',type=int,default=1)
options=parser.parse_args()
if not 0<=options.seed<=0xffffffff:raise ValueError('Bounded32-bit Borland random seed')
if not 1<=options.ticks<=10000 or not 1<=options.step<=1000 or len(options.message)>2048:raise ValueError('Bounded input limit')
if not 200<=options.width<=2048 or not 100<=options.height<=1024:raise ValueError('Bounded canvas dimensions')
SOURCE_HASHES={
 'ST_SND.DLL':'127044f4e7c86ed7b6a024061f80bbd7b153235ded34465ba6b46b095908cd17',
 'COMMS.AD':'18519debd33ec0b32df6b27561391ab121ef83b2ef97f5b40df8d07b7dc29e85',
 'AD_MOD.DLL':'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306',
 'ST_RESDB.DLL':'6d877ba1d72b901e1f97ad1d3c95bfb42a4edb7653f0b26539fa4b20a5907656'}
for name,expected in SOURCE_HASHES.items():
 if hashlib.sha256((options.source/name).read_bytes()).hexdigest()!=expected:
  raise ValueError('Offsets are qualified only for supplied1992 '+name)
history=deque(maxlen=20)
from ne16 import NE, relocated_bytes

from unicorn import *
from unicorn.x86_const import *
m=NE(options.source/'COMMS.AD');a=NE(options.source/'AD_MOD.DLL');manifest=json.loads((REPO/'all/art/startrek/communications/index.json').read_text())
from adextract import extract
from adstartrek import animation_groups,resource_classes
_,shared=extract(options.source/'ST_RESDB.DLL');manifest['groups']={**animation_groups(shared,resource_classes(shared),manifest['bitmaps']),**manifest['groups']}
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000)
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
   u.mem_write(base(i)+at,relocated_bytes(width,target,s['data'][at:at+4],bool(kind&4)))
   if kind&4:break
   at=struct.unpack_from('<H',s['data'],at)[0]
for s,o,name in [(1,0x17b4,'setjmp'),(13,0,'catchptr'),(13,57,'catchpop')]:traps[base(s)+o]=name
fontmap={};metrics={};soundmap={};ds=base(14)
# The original module owns a DWORD Borland RNG state at DS:05fe. An
# explicit initial state exercises branches without replacing its generator.
u.mem_write(ds+0x5fe,struct.pack('<I',options.seed))
canvas=alloc(4);vt=alloc(512);u.mem_write(canvas,struct.pack('<HH',*ptr(vt)))
canvas_bounds={canvas:[0,0,options.width,options.height]}
for slot in range(0,512,4):u.mem_write(vt+slot,struct.pack('<HH',*trap('canvas-'+str(slot))))
for offset,n in [(0x9ce,0),(0x9d0,0),(0x9d2,options.width),(0x9d4,options.height),(0x9de,8)]:ww(ds+offset,n)
for name,p in vars.items():
 if 'theirSoundDatabase'in name or 'theirResourceFile'in name:
  ob=alloc();v=alloc();u.mem_write(p,struct.pack('<HH',*ptr(ob)));u.mem_write(ob,struct.pack('<HH',*ptr(v)));u.mem_write(v+8,struct.pack('<HH',*trap('load-resource'if 'theirResourceFile'in name else'load-sound')))
def args(n=16):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 return list(struct.unpack('<'+'H'*n,u.mem_read(ss+sp+4,n*2)))
def ret(value=0,cleanup=0):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 off,seg=struct.unpack('<HH',u.mem_read(ss+sp,4));u.reg_write(UC_X86_REG_SP,sp+4+cleanup);u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,value>>16);u.reg_write(UC_X86_REG_CS,seg);u.reg_write(UC_X86_REG_IP,off)
def farvalue(p):return (p&15)|((p>>4)<<16)
trap_handlers={};allowed_code_ranges=[];observer=None;contract_calls=set()
def hook(_u,address,size,_):
 global fontCurrent,colour
 if address==0xf0000:u.emu_stop();return
 if observer:observer(address)
 if address in [base(7)+0x1c0,base(10)+0x31a,base(11)]:events.append(dict(kind='text-init',args=args(10)))
 name=traps.get(address)
 if name is None:
  if not any(lo<=address<hi for lo,hi in allowed_code_ranges) and not any(not seg['flags']&1 and base(i)<=address<base(i)+len(seg['data']) for i,seg in enumerate(m.segs,1)):raise RuntimeError(('Forbidden code',hex(address),list(history)))
  history.append((u.reg_read(UC_X86_REG_CS),u.reg_read(UC_X86_REG_IP)))
  return
 ar=args()
 contract_calls.add(name)
 if name in trap_handlers:trap_handlers[name](ar);return
 if name=='load-resource':
  from adextract import extract
  _,rs=extract(options.source/'COMMS.AD');r=next(r for r in rs if r.type==32516 and r.id==ar[4]);p=alloc(len(r.data));u.mem_write(p,r.data);ob=alloc();v=alloc();u.mem_write(ob,struct.pack('<HH',*ptr(v)));u.mem_write(v,struct.pack('<HH',*trap('resource-free')));u.mem_write(v+12,struct.pack('<HH',*trap('resource-lock')));images[ob]=p;ret(farvalue(ob))
 elif name=='resource-lock':ret(farvalue(images[lin(ar)]))
 elif name=='resource-free':ret()
 elif name=='_GetIndexedString':
  value=manifest['strings'][str(ar[0])][ar[1]-1].encode('cp1252')[:ar[4]-1];u.mem_write(lin(ar,2),value+b'\0');ret(len(value))
 elif name=='load-sound':
  p=alloc();soundmap[p]=ar[2]+ar[3];events.append(dict(kind='sound-load',cue=ar[2]+ar[3]));ret(farvalue(p))
 elif 'XSoundDevice@0Play'in name:events.append(dict(kind='cue',cue=soundmap[lin(ar,2)]));ret()
 elif 'XSoundDevice@0Stop'in name:events.append(dict(kind='stop'));ret()
 elif 'XSound@0GetSoundLength'in name:
  from admission import sound_lengths
  ret(sound_lengths(options.source/'ST_SND.DLL')['milliseconds'][str(soundmap[lin(ar)])])
 elif name=='@XFont@0Load$qs':
  fid=str(100+ar[2]);fontmap[lin(ar)]=fid;f=manifest['fonts'][fid];p=alloc(8);u.mem_write(p,struct.pack('<4H',f['ascent'],f['descent'],f['maxWidth'],1));metrics[lin(ar)]=p;events.append(dict(kind='font-load',font=fid));ret()
 elif name=='@XImage@0LoadImage$qss':images[lin(ar)]=str(ar[2]+ar[3]);events.append(dict(kind='image-load',rid=images[lin(ar)]));ret()
 elif name=='@XImage@0LoadMask$qss':images[lin(ar)]=str(ar[2]+ar[3]);events.append(dict(kind='mask-load',rid=images[lin(ar)]));ret()
 elif name=='@XImage@0GetBounds$qn5XRect':
  b=manifest['bitmaps'][images[lin(ar)]];u.mem_write(lin(ar,2),struct.pack('<4h',0,0,b['w'],b['h']));ret()
 elif name=='@XArtDatabase@0GetBounds$qssn5XRect':
  b=manifest['bitmaps'][str(ar[2]+ar[3])];u.mem_write(lin(ar,4),struct.pack('<4h',0,0,b['w'],b['h']));ret()
 elif name=='@XArtDatabase@0GetMaxBounds$qsn5XRect':
  b=manifest['groups'][str(ar[2])];u.mem_write(lin(ar,3),struct.pack('<4h',0,0,b['w'],b['h']));ret()
 elif 'IXSlowTextThread'in name:events.append(dict(kind='slow-init',args=ar[:7]));ret()
 elif 'IScreenBackground'in name:events.append(dict(kind='screen-background',args=ar[:6]));ret()
 elif name=='@Sprite@0ISprite$qn7XCanvasn5XRectt1t2t2n10Background':events.append(dict(kind='sprite-init',args=ar[:14]));ret()
 elif '@Background@0AddSprite'in name:events.append(dict(kind='sprite-add',args=ar[:8]));ret()
 elif name=='@WinOffScreenCanvas@0IOffScreenCanvas$qnx5XRectnx7XCanvass':
  canvas_bounds[lin(ar)]=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)));ret()
 elif 'IXFont'in name or name in ['canvas-68','canvas-72','canvas-156','canvas-32','canvas-0','canvas-4']:ret()
 elif 'GetDepth'in name:ret(8)
 elif name=='@XCanvas@0GetBounds$qn5XRect':u.mem_write(lin(ar,2),struct.pack('<4h',*canvas_bounds[lin(ar)]));ret()
 elif name=='canvas-144':events.append(dict(kind='image',canvas=lin(ar),rid=images.get(lin(ar,2)),rect=list(struct.unpack('<4h',u.mem_read(lin(ar,4),8)))));ret()
 elif name=='@XCanvas@0FlipCanvas$qnx5XRectss':events.append(dict(kind='flip',canvas=lin(ar),rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8))),flags=ar[4:6]));ret()
 elif '@XCanvas@0CopyPixels$'in name:events.append(dict(kind='copy',target=lin(ar),source=lin(ar,2),sourceRect=list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),destRect=list(struct.unpack('<4h',u.mem_read(lin(ar,6),8)))));ret()
 elif name=='canvas-76':u.mem_write(lin(ar,2),struct.pack('<4h',*canvas_bounds[lin(ar)]));ret()
 elif name=='canvas-96':events.append(dict(kind='fill',colour=colour,rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)))));ret()
 elif name=='canvas-44':fontCurrent=lin(ar,2);ret()
 elif name=='canvas-28':colour={1:[65535,0,0],2:[65535,65535,0]}.get(ar[2]+ar[3]*65536,[0,0,0]);ret()
 elif name=='canvas-40':ret()
 elif name=='canvas-24':colour=list(struct.unpack('<3H',u.mem_read(lin(ar,2),6)));ret()
 elif 'GSave' in name:gstates.append((fontCurrent,colour));ret()
 elif 'GRestore' in name:fontCurrent,colour=gstates.pop();ret()
 elif name=='canvas-88':
  events.append(dict(kind='line',a=list(struct.unpack('<2h',u.mem_read(lin(ar,2),4))),b=list(struct.unpack('<2h',u.mem_read(lin(ar,4),4))),colour=colour));ret()
 elif name=='canvas-132':
  f=manifest['fonts'][fontmap[fontCurrent]];text=bytes(u.mem_read(lin(ar,2),ar[4]+ar[5]*65536)).decode('cp1252');bm=manifest['bitmaps'][f['bitmap']];width=0
  for c in text:
   i=ord(c)-33;width+=((f['offsets'][i+1] if i+1<len(f['offsets']) else bm['w'])-f['offsets'][i]) if 0<=i<len(f['offsets']) else f['space']
  ret(width)
 elif name=='canvas-124':
  p=lin(ar,2);n=ar[4]+ar[5]*65536;text=bytes(u.mem_read(p,n)).decode('cp1252');xy=struct.unpack('<2h',u.mem_read(lin(ar,6),4));events.append(dict(kind='text',text=text,xy=xy,font=fontmap.get(fontCurrent),colour=colour));ret()
 elif name=='@XObject@0$bnew$qui':ret(farvalue(alloc(ar[0])))
 elif name=='_SetXRect':
  u.mem_write(lin(ar),struct.pack('<4H',*ar[2:6]));ret(ar[0]|ar[1]<<16)
 elif name=='_SetXPoint':
  u.mem_write(lin(ar),struct.pack('<2H',*ar[2:4]));ret(ar[0]|ar[1]<<16)
 elif name=='_OffsetXRect':
  p=lin(ar);r=struct.unpack('<4h',u.mem_read(p,8));dx,dy=(n if n<32768 else n-65536 for n in ar[2:4]);u.mem_write(p,struct.pack('<4h',r[0]+dx,r[1]+dy,r[2]+dx,r[3]+dy));ret(ar[0]|ar[1]<<16)
 elif name=='_InsetXRect':
  r=struct.unpack('<4h',u.mem_read(lin(ar),8));dx,dy=(n if n<32768 else n-65536 for n in ar[2:4]);u.mem_write(lin(ar),struct.pack('<4h',r[0]+dx,r[1]+dy,r[2]-dx,r[3]-dy));ret(ar[0]|ar[1]<<16)
 elif name=='_ZeroBaseXRect':
  r=struct.unpack('<4h',u.mem_read(lin(ar),8));u.mem_write(lin(ar),struct.pack('<4h',0,0,r[2]-r[0],r[3]-r[1]));ret(ar[0]|ar[1]<<16)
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
 elif name=='@XObject@0$bctr$qv':p=lin(ar) or alloc();ret(farvalue(p))
 elif 'GetGState'in name:ret(ar[0]|ar[1]<<16)
 elif 'SetGraphicsState'in name:ret()
 elif name.startswith('thread-'):
  target=threads[lin(ar)];slot=int(name.split('-')[1])
  if slot==4:target['justify']=ar[2];ret()
  elif slot==8:
   point=list(struct.unpack('<2h',u.mem_read(lin(ar,4),4)));raw=bytes(u.mem_read(lin(ar,6),4096)).split(b'\0',1)[0];text=raw.decode('cp1252')
   target['point']=point;u.mem_write(lin(ar)+8,struct.pack('<2h',*point));events.append(dict(kind='cue-text',text=text,xy=point,font=fontmap[fontCurrent],colour=colour,justify=target['justify']));ret()
  elif slot==20:ret(1)
  elif slot==24:ret(farvalue(lin(ar)+8))
  elif slot in [12,16,32]:ret()
  else:raise RuntimeError(('Unqualified text-thread service',slot))
 elif name in ['@WinOffScreenCanvas@0$bctr$qv','@XFont@0$bctr$qv','@XImage@0$bctr$qv']:
  p=lin(ar)or alloc();u.mem_write(p,struct.pack('<HH',*ptr(globals()['vt'])));ret(farvalue(p))
 else:raise RuntimeError((name,ar[:10],hex(address)))
code_hook=u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError('Forbidden interrupt')))
u.reg_write(UC_X86_REG_DS,sel(14));u.reg_write(UC_X86_REG_SS,0xe000)
def call(s,o,ar):
 u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(ar)),0,0xf000,*ar));u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_CS,sel(s));u.reg_write(UC_X86_REG_IP,o)
 u.emu_start(base(s)+o,0xfffff,count=1000000,timeout=1000000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Instruction/time limit exhausted')
 return u.reg_read(UC_X86_REG_AX)+16*u.reg_read(UC_X86_REG_DX)
