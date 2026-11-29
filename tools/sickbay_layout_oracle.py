#!/usr/bin/env python3
"""Audit original Sickbay constructor/panel coordinate arithmetic in private memory.

Optional research dependency: Unicorn. Usage: SCRIPT ORIGINAL_DIRECTORY [W H BOTTOM JITTER].
Inputs are SHA-256 pinned. Graphics/font calls return only decoded original
bitmap dimensions and STFT metrics; drawing is recorded, not executed. Sound
memory-budget calculations and the sound-loading loop are skipped explicitly.
The coordinate audit stops before text-thread initialization, profile selection,
audio playback or operating-system drawing. Unknown imports, interrupts, escaped
code and instruction limits abort. This does not substitute for the separate
native Windows capture and does not establish diagnostic timing or audio sync.
No original executable bytes or guest screenshots are included in the output.
"""
import sys,struct,json
from collections import deque
history=deque(maxlen=20)
from pathlib import Path
from ne16 import NE
ROOT=Path(sys.argv[1]);viewport=(640,480);jitter=0
from unicorn import *
from unicorn.x86_const import *
import hashlib
HASHES={'SICKBAY.AD':'9ce03ecd5ed003b89e9aec70636e45ac3ec2913edf3c72d5094f5d824697b454','AD_MOD.DLL':'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'}
for name,digest in HASHES.items():
 if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise ValueError('Unqualified original '+name)
m=NE(ROOT/'SICKBAY.AD');a=NE(ROOT/'AD_MOD.DLL');manifest=json.loads((Path(__file__).resolve().parents[1]/'all/art/startrek/sickbay/index.json').read_text())
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000)
base=lambda s:0x10000+(s-1)*0x10000
sel=lambda s:base(s)//16
ww=lambda p,n:u.mem_write(p,struct.pack('<H',n&65535))
rw=lambda p:struct.unpack('<H',u.mem_read(p,2))[0]
ptr=lambda p:(p&15,p>>4)
lin=lambda ar,i=0:ar[i]+16*ar[i+1]
traps={};ext={};vars={};newptr=0xa0000;events=[];clock=0;images={};origin=(0,0);fontCurrent=None;colour=None
# The default audit stops before the text/controller initialization. Dedicated
# bounded controller probes may replace this boundary and individual traps.
stop_at=0x23ef;trap_handlers={};code_observer=None;allowed_code_ranges=[]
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
    if name not in vars:vars[name]=0x90000+len(vars)*32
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
for s,o,name in [(1,0xd32,'setjmp'),(6,0,'catchptr'),(6,57,'catchpop'),(7,0,'soundinit'),(3,0x13,'random'),(2,0x48c,'sound-size'),(4,0x49d,'sound-size')]:traps[base(s)+o]=name
raw_random=0;resources={};fontmap={};metrics={};ds=base(8);viewport=(640,480);jitter=0
textvt=alloc(128)
for slot in range(0,128,4):u.mem_write(textvt+slot,struct.pack('<HH',*trap('text-'+str(slot))))
canvas=alloc(4);vt=alloc(512);u.mem_write(canvas,struct.pack('<HH',*ptr(vt)));u.mem_write(ds+0x472,struct.pack('<HH',*ptr(canvas)))
for slot in range(0,512,4):u.mem_write(vt+slot,struct.pack('<HH',*trap('canvas-'+str(slot))))
def args(n=16):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 return list(struct.unpack('<'+'H'*n,u.mem_read(ss+sp+4,n*2)))
def ret(value=0,cleanup=0):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16
 off,seg=struct.unpack('<HH',u.mem_read(ss+sp,4));u.reg_write(UC_X86_REG_SP,sp+4+cleanup);u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,value>>16);u.reg_write(UC_X86_REG_CS,seg);u.reg_write(UC_X86_REG_IP,off)
def farvalue(p):return (p&15)|((p>>4)<<16)
def hook(_u,address,size,_):
 global fontCurrent,colour,origin
 if address==0xf0000 or (stop_at is not None and address==base(3)+stop_at):u.emu_stop();return
 if code_observer is not None:code_observer(address)
 if address in [base(4)+0x6f1,base(4)+0x7dd,base(2)+0x674,base(2)+0x6bd,base(2)+0x6cd]:events.append(dict(kind='configure',method=hex(address),args=args(8)))
 if address==base(3)+0x360:u.reg_write(UC_X86_REG_IP,0x3c7);return
 name=traps.get(address)
 if name is None:
  if not any(lo<=address<hi for lo,hi in allowed_code_ranges) and not any(not m.segs[s-1]['flags']&1 and base(s)<=address<base(s)+len(m.segs[s-1]['data']) for s in range(1,9)):raise RuntimeError(('Forbidden code',hex(address),list(history)))
  history.append((u.reg_read(UC_X86_REG_CS),u.reg_read(UC_X86_REG_IP)))
  return
 ar=args()
 if name in trap_handlers:trap_handlers[name](ar);return
 if name=='random':events.append(dict(kind='random',range=ar[0]));ret(jitter if ar[0] in [6,10] else 0)
 elif name=='raw-random':ret(raw_random)
 elif name=='sound-size':ret(0)
 elif name=="('ordinal', 'USER', 106)":ret(0,2)
 elif 'GetDeepestMonitor' in name:ret(0)
 elif 'GetMonitorInfo' in name:u.mem_write(lin(ar,1),struct.pack('<4h',0,0,*viewport));ret(16)
 elif 'GetScreenCanvas' in name:ret(farvalue(canvas))
 elif 'GetControlValue' in name:ret(1)
 elif 'IXFont' in name:ret()
 elif name=='@XFont@0Load$qs':
  fid=str(100+ar[2]);fontmap[lin(ar)]=fid;f=manifest['fonts'][fid];p=alloc(8);u.mem_write(p,struct.pack('<4H',f['ascent'],f['descent'],f['maxWidth'],1));metrics[lin(ar)]=p;events.append(dict(kind='font-load',font=fid,args=ar[:4]));ret()
 elif name=='@XImage@0LoadImage$qss':images[lin(ar)]=str(ar[2]+ar[3]);ret()
 elif name=='@XArtDatabase@0GetBounds$qssn5XRect':
  b=manifest['bitmaps'][str(ar[2]+ar[3])];u.mem_write(lin(ar,4),struct.pack('<4h',0,0,b['w'],b['h']));ret()
 elif name=='@XImage@0GetBounds$qn5XRect':
  b=manifest['bitmaps'][images[lin(ar)]];u.mem_write(lin(ar,2),struct.pack('<4h',0,0,b['w'],b['h']));ret()
 elif 'WinOffScreenCanvas@0$bctr' in name:
  p=lin(ar) or alloc();u.mem_write(p,struct.pack('<HH',*ptr(vt)));ret(farvalue(p))
 elif 'IOffScreenCanvas' in name:ret()
 elif any(x in name for x in ['IXSlowTextThread','SetGraphicsState','IXLineBreaker','SetMargin']):
  e=dict(kind=name,args=ar[:10])
  if 'IXLineBreaker' in name:e['rect']=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8)))
  events.append(e);ret()
 elif 'GetGState' in name:ret(farvalue(alloc(64)))
 elif '@XCanvas@0CopyPixels$' in name:events.append(dict(kind='copy',source=lin(ar,2),sourceRect=list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),destRect=list(struct.unpack('<4h',u.mem_read(lin(ar,6),8)))));ret()
 elif name=='canvas-144':events.append(dict(kind='image',rid=images.get(lin(ar,2)),rect=list(struct.unpack('<4h',u.mem_read(lin(ar,4),8))),canvas=lin(ar)));ret()
 elif name in ['canvas-0','canvas-4']:ret()
 elif name in ['canvas-92','canvas-96','canvas-100','canvas-104']:events.append(dict(kind=name,rect=list(struct.unpack('<4h',u.mem_read(lin(ar,2),8))),colour=colour,canvas=lin(ar)));ret()
 elif 'GetTicks' in name:ret(0)
 elif 'XResource@0LoadById' in name:
  kind=bytes(u.mem_read(lin(ar,2),4)).decode('ascii');rid=ar[4]
  from adextract import extract
  from adstartrek import resource_classes
  _,rs=extract(ROOT/'SICKBAY.AD');classes=resource_classes(rs)
  resource=next(r for r in rs if classes.get(r.type)==kind and r.id==rid)
  p=alloc(len(resource.data));u.mem_write(p,resource.data);resources[lin(ar)]=p;events.append(dict(kind='resource',resource=kind,id=rid));ret()
 elif 'XResource@0Lock' in name:ret(farvalue(resources[lin(ar)]))
 elif 'XResource@0Unlock' in name or 'XSound@0Release' in name:ret()
 elif 'XSound@0LoadSound' in name:events.append(dict(kind='soundload',id=ar[2]+ar[3]));ret()
 elif 'GetSoundLength' in name:ret(0)
 elif 'IsEmpty' in name:ret(1)
 elif name.startswith('text-'):
  e=dict(kind=name,args=ar[:16])
  if name=='text-8':
   e['position']=list(struct.unpack('<2h',u.mem_read(lin(ar,4),4)));p=lin(ar,6);e['text']=bytes(u.mem_read(p,256)).split(b'\0')[0].decode('cp1252');e['object']=lin(ar)
  events.append(e);ret()
 elif 'XSlowTextThread@0$bctr' in name or 'XLineBreaker@0$bctr' in name:
  p=lin(ar) or alloc();u.mem_write(p,struct.pack('<HH',*ptr(textvt)));ret(farvalue(p))
 elif name in ['canvas-68','canvas-72']:ret()
 elif name=='canvas-36':origin=list(struct.unpack('<2h',u.mem_read(lin(ar,2),4)));events.append(dict(kind='origin',xy=origin));ret()
 elif 'XResource@0LoadByName' in name:
  kind=bytes(u.mem_read(lin(ar,2),32)).split(b'\0')[0].decode('ascii');tag=bytes(u.mem_read(lin(ar,4),32)).split(b'\0')[0].decode('ascii');rid=int(manifest['diagnosticAliases'][tag.upper()])
  from adextract import extract
  from adstartrek import resource_classes
  _,rs=extract(ROOT/'SICKBAY.AD');classes=resource_classes(rs);r=next(r for r in rs if classes.get(r.type)==kind and r.id==rid);p=alloc(len(r.data));u.mem_write(p,r.data);resources[lin(ar)]=p;events.append(dict(kind='resource',resource=kind,id=rid,tag=tag));ret()
 elif 'LoadByName' in name:ret()
 elif 'IXHeap' in name or 'UseHeap' in name or 'RestoreHeap' in name or 'Open' in name or 'DoBlankScreen' in name:ret()
 elif name=='_ZeroBaseXRect':
  p=lin(ar);r=struct.unpack('<4h',u.mem_read(p,8));u.mem_write(p,struct.pack('<4h',0,0,r[2]-r[0],r[3]-r[1]));ret()
 elif name=='canvas-44':fontCurrent=lin(ar,2);ret()
 elif name in ['canvas-28','canvas-40']:ret()
 elif name=='canvas-24':colour=list(struct.unpack('<3H',u.mem_read(lin(ar,2),6)));ret()
 elif 'GSave' in name or 'GRestore' in name:ret()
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
 elif name.startswith('@XObject@0$bctr$') or '$bctr$' in name:
  p=lin(ar) or alloc();u.mem_write(p,struct.pack('<HH',*ptr(vt)));ret(farvalue(p))
 else:raise RuntimeError((name,ar[:10],hex(address),list(history)))
u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError('Forbidden interrupt')))
u.reg_write(UC_X86_REG_DS,sel(8));u.reg_write(UC_X86_REG_SS,0xe000)
def call(s,o,ar):
 u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(ar)),0,0xf000,*ar));u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_CS,sel(s));u.reg_write(UC_X86_REG_IP,o)
 u.emu_start(base(s)+o,0xfffff,count=1000000,timeout=1000000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000 and not(stop_at is not None and u.reg_read(UC_X86_REG_CS)==sel(3) and u.reg_read(UC_X86_REG_IP)==stop_at):raise RuntimeError('Instruction/time limit exhausted')
 return u.reg_read(UC_X86_REG_AX)+16*u.reg_read(UC_X86_REG_DX)
if __name__=='__main__':
 viewport=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (640,480)
 bottom=int(sys.argv[4]) if len(sys.argv)>4 else 0;jitter=int(sys.argv[5]) if len(sys.argv)>5 else 0
 if not 1<=viewport[0]<=4096 or not 1<=viewport[1]<=4096 or bottom not in (0,1) or not 0<=jitter<6:raise ValueError('Viewport/placement outside audit bounds')
 obj=call(3,0x6f,[0,0]);ww(obj+0x529,bottom);events.clear();call(3,0x146e,list(ptr(obj)))
 rect=lambda o:list(struct.unpack('<4h',u.mem_read(obj+o,8)))
 result=dict(viewport=viewport,origin=origin,bottom=bottom,jitter=jitter,images=[{k:e[k] for k in ['rid','rect']} for e in events if e['kind']=='image'],lamps=[e['destRect'] for e in events if e['kind']=='copy'][:2],textRect=rect(0x10),font='100' if rw(obj+0x539) else '101')
 bp=u.reg_read(UC_X86_REG_SS)*16+u.reg_read(UC_X86_REG_BP)
 result['layoutArithmetic']={name:struct.unpack('<h',u.mem_read(bp+offset,2))[0] for name,offset in [('panelWidth',-6),('panelHeight',-8),('freeSpace',-10),('left',-12),('offsetY',-14)]}
 print(json.dumps(result))
