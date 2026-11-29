#!/usr/bin/env python3
"""Recover original Scotty schematic layout and annotation drawing commands.

Optional research dependency: Unicorn. Original files are hash-pinned and read
only. Only NE arithmetic, constructors and layout routines run in bounded private
memory. Image creation, fonts, canvas and sound are declared in-memory contracts;
no Windows API or host API is exposed. Unknown calls/interrupts fail. This is a
static geometry probe; original wipe/fade/audio scheduling is not emulated.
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
SOURCE_HASHES={
 'SCOTTYS.AD':'782536566d3a8e8a93342a12d413321c1a95d476c1c321769f86105524f9ae6b',
 'AD_MOD.DLL':'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306',
 'ST_RESDB.DLL':'6d877ba1d72b901e1f97ad1d3c95bfb42a4edb7653f0b26539fa4b20a5907656'}
for name,expected in SOURCE_HASHES.items():
 if hashlib.sha256((options.source/name).read_bytes()).hexdigest()!=expected:
  raise ValueError('Layout offsets are qualified only for supplied1992 '+name)
history=deque(maxlen=20)
from ne16 import NE

from unicorn import *
from unicorn.x86_const import *
m=NE(options.source/'SCOTTYS.AD');a=NE(options.source/'AD_MOD.DLL');manifest=json.loads((REPO/'all/art/startrek/scottys-files/index.json').read_text())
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
   if width==2:u.mem_write(base(i)+at,struct.pack('<H',target[1]))
   elif width==3:u.mem_write(base(i)+at,struct.pack('<HH',*target))
   elif width==5:u.mem_write(base(i)+at,struct.pack('<H',target[0]))
   else:raise ValueError(width)
   if kind&4:break
   at=struct.unpack_from('<H',s['data'],at)[0]
for s,o,name in [(1,0xc1c,'setjmp'),(22,0,'catchptr'),(22,57,'catchpop'),(6,0,'string'),(3,0x9bd,'image-init'),(8,0,'soundgate-init')]:traps[base(s)+o]=name
fontmap={};metrics={};ds=base(23)
canvas=alloc(4);vt=alloc(512);u.mem_write(canvas,struct.pack('<HH',*ptr(vt)));u.mem_write(ds+0x3d2,struct.pack('<HH',*ptr(canvas)))
for slot in range(0,512,4):u.mem_write(vt+slot,struct.pack('<HH',*trap('canvas-'+str(slot))))
for offset,fid in [(0x3d6,'102'),(0x3da,'100'),(0x3de,'101')]:
 p=alloc();lo,seg=ptr(p);ww(ds+offset,lo);ww(ds+offset+2,seg);fontmap[p]=fid
 f=manifest['fonts'][fid];metric=alloc(8);u.mem_write(metric,struct.pack('<4H',f['ascent'],f['descent'],f['maxWidth'],1));metrics[p]=metric
for offset,n in [(0x3e2,1),(0x3e4,0),(0x3e6,2),(0x3e8,0),(0x3ea,0),(0x3ec,0),(0x3ee,640),(0x3f0,480),(0x3f2,8),(0x3f4,480),(0x3f6,640)]:ww(ds+offset,n)
def args(n=16):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 return list(struct.unpack('<'+'H'*n,u.mem_read(ss+sp+4,n*2)))
def ret(value=0):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 off,seg=struct.unpack('<HH',u.mem_read(ss+sp,4));u.reg_write(UC_X86_REG_SP,sp+4);u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,value>>16);u.reg_write(UC_X86_REG_CS,seg);u.reg_write(UC_X86_REG_IP,off)
def farvalue(p):return (p&15)|((p>>4)<<16)
def hook(_u,address,size,_):
 global fontCurrent,colour
 if address==0xf0000:u.emu_stop();return
 if address in [base(7)+0x1c0,base(10)+0x31a,base(11)]:events.append(dict(kind='text-init',args=args(10)))
 name=traps.get(address)
 if name is None:
  if not any(base(s)<=address<base(s)+len(m.segs[s-1]['data']) for s in range(1,21)):raise RuntimeError(('Forbidden code',hex(address),list(history)))
  history.append((u.reg_read(UC_X86_REG_CS),u.reg_read(UC_X86_REG_IP)))
  return
 ar=args()
 if name=='canvas-44':fontCurrent=lin(ar,2);ret()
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
 elif name=='soundgate-init':
  p=alloc();u.mem_write(p,struct.pack('<HH',0x5e7,sel(8)));ret(farvalue(p))
 elif name=='@XObject@0$bnew$qui':ret(farvalue(alloc(ar[0])))
 elif name=='image-init':
  group,index=ar[6:8];rid=str(group+index);b=manifest['bitmaps'].get(rid)
  if not b:raise RuntimeError(('Absent original bitmap',group,index))
  target=lin(ar,8);u.mem_write(target,struct.pack('<4h',0,0,b['w'],b['h']))
  for q in [2,4]:
   p=alloc(16);u.mem_write(lin(ar,q),struct.pack('<HH',*ptr(p)));images[p]=rid
  events.append(dict(kind='image',object=lin(ar),group=group,index=index,rectAddress=target));ret()
 elif name=='string':
  index=ar[0] if ar[0]<32768 else ar[0]-65536;text=manifest['strings']['128'][index] if index>=0 else ''
  u.mem_write(lin(ar,1),text.encode('cp1252')[:49]+b'\0');ret(index>=0)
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
   target['point']=point;u.mem_write(lin(ar)+8,struct.pack('<2h',*point));events.append(dict(kind='cue-text',text=text,xy=point,font=fontmap[fontCurrent],colour=colour,justify=target['justify']));ret()
  elif slot==20:ret(1)
  elif slot==24:ret(farvalue(lin(ar)+8))
  elif slot in [12,16,32]:ret()
  else:raise RuntimeError(('Unqualified text-thread service',slot))
 else:raise RuntimeError((name,ar[:10],hex(address)))
u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError('Forbidden interrupt')))
u.reg_write(UC_X86_REG_DS,sel(23));u.reg_write(UC_X86_REG_SS,0xe000)
def call(s,o,ar):
 u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(ar)),0,0xf000,*ar));u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_CS,sel(s));u.reg_write(UC_X86_REG_IP,o)
 u.emu_start(base(s)+o,0xfffff,count=1000000,timeout=1000000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Instruction/time limit exhausted')
 return u.reg_read(UC_X86_REG_AX)+16*u.reg_read(UC_X86_REG_DX)

rows=[]
for sg in [4,12,17,14,15,16,5,20,20,20,13,13,18,19]:
 before=len(events);obj=call(sg,0,[0,0]);v=rw(obj)+rw(obj+2)*16;o=rw(v+16);s=(rw(v+18)*16-0x10000)//0x4000+1;call(s,o,list(ptr(obj)));nodes=[]
 for i in range(7):
  ch=rw(obj+8+i*4)+rw(obj+10+i*4)*16
  if not ch or not rw(obj+0x28+i*2):continue
  origin=list(struct.unpack('<2h',u.mem_read(obj+0x38+i*4,4)));node=dict(slot=i,xy=origin,size=[rw(ch+0x10),rw(ch+0x12)])
  ims=[e for e in events[before:] if e['kind']=='image' and e['object']==ch]
  if ims:
   node['kind']='drawing';node['parts']=[]
   for j,e in enumerate(ims):
    r=list(struct.unpack('<4h',u.mem_read(ch+0x44+8*j,8)));node['parts'].append(dict(bitmap=e['group']+e['index'],rect=r))
   fontCurrent=rw(ch+0x5c)+rw(ch+0x5e)*16;colour=[65535,0,0];vt=rw(ch)+rw(ch+2)*16;off=rw(vt+32);s=(rw(vt+34)*16-0x10000)//0x4000+1;start=len(events);call(s,off,list(ptr(ch)));node['annotations']=events[start:]
  else:
   node['kind']='text';t=rw(ch+0x62)+rw(ch+0x64)*16;f=rw(t+0xbc)+rw(t+0xbe)*16
   if f not in fontmap:raise ValueError(('Unrecognized text class',sg,i,hex(ch),hex(t),hex(f)))
   node['font']=fontmap[f];node['range']=[rw(t+6),rw(t+10)];node['lineFonts']=[]
   tv=rw(t)+rw(t+2)*16;fo=rw(tv+8);fs=(rw(tv+10)*16-0x10000)//0x4000+1
   for line in range(node['range'][1]-node['range'][0]+1):
    call(fs,fo,[*ptr(t),line]);font=rw(t+0xbc)+rw(t+0xbe)*16;node['lineFonts'].append(fontmap[font])
   measured=sum(manifest['bitmaps'][manifest['fonts'][fid]['bitmap']]['h'] for fid in node['lineFonts'])
   if measured!=node['size'][1]:raise ValueError(('Unqualified line height',sg,i,measured,node['size'][1]))
   calls=[e for e in events[before:] if e['kind']=='text-init' and lin(e['args'])==t]
   if not calls:raise ValueError(('Unobserved text initializer',sg,i))
   node['initializerColour']=list(struct.unpack('<3H',u.mem_read(lin(calls[-1]['args'],6),6)))
   # Completed yellow text is independently matched in the native Windows
   # heading. The initializer RGB argument is retained separately; it is not completed glyph ink.
   node['colour']=list(struct.unpack('<3H',u.mem_read(ds+0xb4,6)))
   begin=len(events);cv=rw(ch)+rw(ch+2)*16;co=rw(cv+4);cs=(rw(cv+6)*16-0x10000)//0x4000+1
   for tick in range(500):
    clock+=50;call(cs,co,list(ptr(ch)))
    if rw(ch+0xe):break
   else:raise RuntimeError(('Text widget did not finish',sg,i))
   node['lines']=[e for e in events[begin:] if e['kind']=='cue-text']
   if len(node['lines'])!=node['range'][1]-node['range'][0]+1:raise ValueError('Unqualified text cue count')
   for line,record in enumerate(node['lines']):record['font']=node['lineFonts'][line];record['colour']=node['colour']
  nodes.append(node)
 rows.append(dict(constructorSegment=sg,nodes=nodes))


for card in rows:
 for node in card['nodes']:
  if 'colour' in node:node['colour']=[c>>8 for c in node['colour']]
  if 'initializerColour' in node:node['initializerColour']=[c>>8 for c in node['initializerColour']]
  for command in [*node.get('annotations',[]),*node.get('lines',[])]:
   command['colour']=[c>>8 for c in command['colour']]
used=sorted({str(part['bitmap']) for card in rows for node in card['nodes'] for part in node.get('parts',[])},key=int)
contract={'fonts':{key:manifest['fonts'][key] for key in ['100','101','102']},
 'bitmaps':{key:[manifest['bitmaps'][key]['w'],manifest['bitmaps'][key]['h']] for key in used}}
result=dict(schemaVersion=1,sourceHashes=SOURCE_HASHES,viewport=[640,480],cards=rows,contract=contract,
 qualifications=['Original constructors, placement, intrinsic text sizes and annotation functions execute.',
 'Image initializer contract uses the decoded original bitmap bounds; glyph measurement uses original offsets and STFT metrics.',
 'Text threads complete instantly in the probe. Cue geometry/expanded strings are original; font callbacks supply per-line fonts. Completed glyph ink is native-verified yellow; the initializerRGB argument is retained separately without assigning it to completed glyph ink.',
 'Layout is canonical640x480. Timing, dissolve/wipe effects, palette realization and GDI line edges are not established by this probe.',
 'The fourteen weighted cards include three bridge views and two Klingon views.'] )
options.output.parent.mkdir(parents=True,exist_ok=True)
options.output.write_text(json.dumps(result,indent=2)+'\n')
print(options.output)
