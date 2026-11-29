#!/usr/bin/env python3
"""Execute original15/17 Kirk background constructors, clock and drawing.

Requires optional Unicorn and hash-qualified user-owned NE inputs. Original
controller, RNG, grid shifts and timer instructions run in bounded private
memory. Bitmap sizes/loading, linked sprite registration and GDI primitives are
explicit contracts; unknown calls/interrupts and execution budgets fail. The
returned primitive geometry does not itself establish native GDI raster or DAC
identity. A JSON action array contains {method,time,...pose guard inputs}.
"""
import argparse
import json
import struct
import hashlib
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path)
parser.add_argument('--actions',type=Path)
parser.add_argument('--compact',action='store_true',help='Record per-state hashes without GDI contracts or memory addresses')
parser.add_argument('--seed',type=int,default=1992)
parser.add_argument('--rare',action='store_true')
parser.add_argument('--depth',type=int,choices=[1,4,8,32],default=8)
parser.add_argument('--can-change-palette',action='store_true')
parser.add_argument('--width',type=int,default=640)
parser.add_argument('--height',type=int,default=360)
parser.add_argument('--output',type=Path,required=True)
options=parser.parse_args()
if not 0<=options.seed<=65535:parser.error('Original srand takes an unsigned16-bit seed')
if not 160<=options.width<=4096 or not 120<=options.height<=4096:parser.error('Invalid private canvas dimensions')
for name,expected in [('MISSION.AD','12cdbcc9f6142095be64f4859a1c4d6eb969464e4540be49e2609c17b6622e04'),('AD_MOD.DLL','dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306')]:
 if hashlib.sha256((options.source/name).read_bytes()).hexdigest()!=expected:raise ValueError('Unqualified original '+name)
from ne16 import NE
from unicorn import *
from unicorn.x86_const import *
root=options.source;m=NE(root/'MISSION.AD');a=NE(root/'AD_MOD.DLL')
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000);bases=[];p=0x10000
for s in m.segs:bases.append(p);u.mem_write(p,s['data']);p+=(len(s['data'])+31)//16*16
base=lambda s:bases[s-1];sel=lambda s:base(s)//16
ptr=lambda p:(p&15,p>>4)
word=lambda p,n:u.mem_write(p,struct.pack('<H',n&65535));read=lambda p:struct.unpack('<H',u.mem_read(p,2))[0]
traps={};ext={};heap=0x80000;events=[];shapes={};parts=[];depth=options.depth;can_change=options.can_change_palette;bounds=[0,0,options.width,options.height];color=[0,0,0]
def alloc(n=128):
 global heap
 p=heap;heap+=(n+15)//16*16
 if heap>0x8e000:raise RuntimeError('heap')
 return p
def trap(name):
 if name not in ext:ext[name]=0x100+len(ext)*8;traps[0xf0000+ext[name]]=name
 return ext[name],0xf000
for i,s in enumerate(m.segs,1):
 if not s['flags']&0x100:continue
 at=s['offset']+s['size']
 for j in range(m.u16(at)):
  width,kind,o,_,_=struct.unpack_from('<BB3H',m.b,at+2+j*8);t=m.relocs[i-1][o]
  if t[0]=='internal':target=(t[2],sel(t[1]))
  elif t[0]=='ordinal':target=trap(a.names.get(t[2],str(t)) if t[1]=='AD_MOD' else str(t))
  elif t[0]=='entry':sg,of=m.entries[t[1]];target=(of,sel(sg))
  elif t[0]=='osfixup':continue
  else:raise RuntimeError(t)
  seen=set()
  while o!=65535:
   if o in seen:raise RuntimeError('cycle')
   seen.add(o)
   if width==2:word(base(i)+o,target[1])
   elif width==3:u.mem_write(base(i)+o,struct.pack('<2H',*target))
   elif width==5:word(base(i)+o,target[0])
   else:raise RuntimeError(width)
   if kind&4:break
   o=struct.unpack_from('<H',s['data'],o)[0]
for s,o,name in [(55,0,'context'),(55,0x40,'context'),(1,0xcdc,'setjmp'),(51,0,'sprite-ctor'),(51,0x99,'sprite-init'),(51,0x197,'sprite-invalidate'),(29,0x1d1,'background-init'),(34,0x1ee,'shape-ctor'),(34,0x3bb,'shape-load'),(34,0x295,'shape-draw')]:traps[base(s)+o]=name
obj=0x90000;canvas=0x91000;vtable=0x91200
u.mem_write(canvas,struct.pack('<2H',*ptr(vtable)))
for slot in range(0,0x200,4):u.mem_write(vtable+slot,struct.pack('<2H',*trap('canvas-'+hex(slot))))
lin=lambda ar,i=0:ar[i]+ar[i+1]*16
rect=lambda p:list(struct.unpack('<4h',u.mem_read(p,8)))
def args():
 p=u.reg_read(UC_X86_REG_SS)*16+u.reg_read(UC_X86_REG_SP)+4
 return list(struct.unpack('<20H',u.mem_read(p,40)))
def ret(v=0):
 p=u.reg_read(UC_X86_REG_SS)*16+u.reg_read(UC_X86_REG_SP);o,s=struct.unpack('<2H',u.mem_read(p,4))
 u.reg_write(UC_X86_REG_SP,u.reg_read(UC_X86_REG_SP)+4);u.reg_write(UC_X86_REG_AX,v&65535);u.reg_write(UC_X86_REG_DX,v>>16);u.reg_write(UC_X86_REG_CS,s);u.reg_write(UC_X86_REG_IP,o)
def far(p):o,s=ptr(p);return o+s*65536
def rgb(p):return [n>>8 for n in struct.unpack('<3H',u.mem_read(p,6))]

metadata=json.loads((Path(__file__).resolve().parents[1]/'all/art/startrek/mission/index.json').read_text())
clock=0;random_calls=0;window_end=None;window_stopped=False;meter_flip=[0,0];origin=[0,0];graphics=[];image_ids={};image_bounds={};sprite_ids={};sprite_lists={};calls=[];lists={};iterators={}
def rptr(p):return read(p)+16*read(p+2)
def signed(n):return n if n<32768 else n-65536
def putrect(p,r):u.mem_write(p,struct.pack('<4h',*r))
def hook(_,p,size,__):
 global color,random_calls,window_stopped,origin
 if p==window_end:window_stopped=True;u.emu_stop();return
 if p==0xf0000:u.emu_stop();return

 if p==base(1)+0x41d:random_calls+=1
 name=traps.get(p)
 if name is None:
  if not any(base(s)<=p<base(s)+len(m.segs[s-1]['data'])for s in [1,15,17,20,26,27,29,30,32,33,46,51]):raise RuntimeError(('forbidden',hex(p)))
  return
 ar=args();target=lin(ar);calls.append([name,ar[:10]])
 if name=='@XObject@0$bnew$qui':ret(far(alloc(ar[0])))
 elif name=='@Background@0$bctr$qv':ret(far(target))
 elif name=='@DList@0$bctr$qv':
  target=target or alloc(128);lists[target]=[];ret(far(target))
 elif name=='@DList@0InsertLast$qn5DLink':lists[target].append(lin(ar,2));ret()
 elif name=='@DLink@0$bctr$qv':ret(far(target))
 elif name=='@DList@0GetFirst$qv':iterators[target]=0;ret(far(lists[target][0])if lists[target]else 0)
 elif name=='@DList@0GetNext$qv':
  iterators[target]=iterators.get(target,0)+1;i=iterators[target];ret(far(lists[target][i])if i<len(lists[target])else 0)
 elif name=='@DList@0GetLast$qv':ret(far(lists[target][-1])if lists[target]else 0)
 elif 'Background@0GetCanvas' in name or 'Background@0GetMixCanvas' in name:ret(far(canvas))
 elif 'Background@0GetMixDepth' in name:ret(depth)
 elif 'WinOffScreenCanvas@0$bctr' in name or 'XImage@0$bctr' in name:
  target=target or alloc(128);u.mem_write(target,struct.pack('<2H',*ptr(vtable)));image_bounds[target]=bounds[:];ret(far(target))
 elif 'WinOffScreenCanvas@0IOffScreenCanvas' in name:image_bounds[target]=rect(lin(ar,2));ret()
 elif 'XArtDatabase@0GetBounds' in name:
  bitmap=metadata['bitmaps'][str(ar[2]+ar[3])];putrect(lin(ar,4),[0,0,bitmap['w'],bitmap['h']]);ret()
 elif 'XImage@0LoadImage' in name or 'XImage@0LoadMask' in name:
  rid=ar[2]+ar[3];bitmap=metadata['bitmaps'][str(rid)];image_ids[target]=rid;image_bounds[target]=[0,0,bitmap['w'],bitmap['h']];ret()
 elif 'XImage@0GetBounds' in name:putrect(lin(ar,2),image_bounds[target]);ret()
 elif name in ['@XCanvas@0Open$qv','@XCanvas@0Close$qv']:ret()
 elif name in ['canvas-0x90','@WindowsCanvas@0DrawImage$qnx6XImagenx5XRect']:events.append(dict(kind='image',target=target,bitmap=image_ids.get(lin(ar,2)),rect=rect(lin(ar,4))));ret()
 elif 'Sprite@0ISprite' in name:
  u.mem_write(target+0x10,struct.pack('<2H',*ar[2:4]));putrect(target+0x14,rect(lin(ar,4)));putrect(target+0x20,rect(lin(ar,8)));putrect(target+0x28,rect(lin(ar,10)));u.mem_write(target+0xc,struct.pack('<2H',*ar[12:14]));ret()
 elif 'Sprite@0SetID' in name:sprite_ids[target]=ar[2]+ar[3]*65536;ret()
 elif 'Sprite@0SetImageRect' in name:putrect(target+0x14,rect(lin(ar,2)));ret()
 elif 'Sprite@0SetMaskRect' in name:putrect(target+0x20,rect(lin(ar,2)));ret()
 elif 'GetMilliseconds' in name:ret(clock)
 elif 'Background@0GetLastSprite' in name:ret(far(sprite_lists[target][-1])if sprite_lists.get(target)else 0)
 elif 'Background@0AddSprite' in name:
  sprite=lin(ar,2);previous=lin(ar,4);items=sprite_lists.setdefault(target,[]);items.insert(items.index(previous)+1 if previous in items else 0,sprite);putrect(sprite+0x28,rect(lin(ar,6)));ret()
 elif 'Sprite@0GetImageRect' in name:
  events.append(dict(kind='getImageRect',target=target,rect=rect(target+0x14)));putrect(lin(ar,2),rect(target+0x14));ret()
 elif 'Sprite@0GetSpriteRect' in name:putrect(lin(ar,2),rect(target+0x28));ret()
 elif 'XCanvas@0CopyPixelsMask' in name:
  events.append(dict(kind='maskedBlit',source=lin(ar,2),mask=lin(ar,4),sourceRect=rect(lin(ar,6)),maskRect=rect(lin(ar,8)),rect=rect(lin(ar,10))));ret()
 elif 'XCanvas@0CopyPixels' in name:
  events.append(dict(kind='blit',source=lin(ar,2),sourceRect=rect(lin(ar,4)),rect=rect(lin(ar,6))));ret()
 elif 'XCanvas@0FlipCanvas' in name:
  events.append(dict(kind='flip',target=target,rect=rect(lin(ar,2)),horizontal=ar[4],vertical=ar[5]));meter_flip[0]^=ar[4];meter_flip[1]^=ar[5];ret()
 elif 'Sprite@0MoveSpriteTo' in name:putrect(target+0x28,rect(lin(ar,2)));ret()
 elif name=='@Sprite@0$bctr$qv':ret(far(target or alloc(128)))
 elif 'XCanvas@0GSave' in name:graphics.append((color[:],origin[:]));ret()
 elif 'XCanvas@0GRestore' in name:color,origin=graphics.pop();ret()
 elif name=='sprite-ctor':ret(far(target or alloc()))
 elif name=='sprite-init':
  r=rect(lin(ar,4));u.mem_write(target+0xc,struct.pack('<2H',*ar[2:4]));putrect(target+0x62,r);parts.append(dict(address=target,rect=r));ret()
 elif name=='background-init':putrect(target+8,bounds);ret()
 elif 'Background@0GetBounds' in name:putrect(lin(ar,2),bounds);ret()
 elif name=='_EmptyXRect':
  r=rect(target);ret(int(r[2]<=r[0]or r[3]<=r[1]))
 elif name=='_ZeroBaseXRect':
  r=rect(target);putrect(target,[0,0,r[2]-r[0],r[3]-r[1]]);ret()
 elif name=='_OffsetXRect':
  r=rect(target);x,y=map(signed,ar[2:4]);putrect(target,[r[0]+x,r[1]+y,r[2]+x,r[3]+y]);ret()
 elif name=='_SetXRect':putrect(target,list(map(signed,ar[2:6])));ret()
 elif name=='_SetXPoint':u.mem_write(target,struct.pack('<2H',*ar[2:4]));ret()
 elif name=='shape-ctor':p=target or alloc();shapes[p]=[];ret(far(p))
 elif name=='shape-load':
  n=ar[2];table=lin(ar,3)
  for i in range(n):
   co,cs,count,po,ps=struct.unpack('<5H',u.mem_read(table+i*10,10));shapes[target].append(dict(rgb=rgb(co+cs*16),points=[list(struct.unpack('<2h',u.mem_read(po+ps*16+4*j,4)))for j in range(count)]))
  ret()
 elif name=='shape-draw':events.extend([dict(kind='polygon',**p)for p in shapes[target]]);ret()
 elif name=='@XRegion@0$bctr$qv':ret(far(target or alloc()))
 elif name=='@XRegion@0RectRegion$qnx5XRect':ret()
 elif name=='@XCanvas@0GetDepth$qv':ret(depth)
 elif name=='canvas-0x4c':putrect(lin(ar,2),bounds);ret()
 elif name=='canvas-0x98':ret(can_change)
 elif name=='canvas-0x58':events.append(dict(kind='line',origin=list(struct.unpack('<2h',u.mem_read(lin(ar,2),4))),target=list(struct.unpack('<2h',u.mem_read(lin(ar,4),4))),rgb=color[:]));ret()
 elif name=='canvas-0x54':events.append(dict(kind='point',point=list(struct.unpack('<2h',u.mem_read(lin(ar,2),4))),rgb=color[:]));ret()
 elif name=='canvas-0x24':origin=list(struct.unpack('<2h',u.mem_read(lin(ar,2),4)));ret()
 elif name=='canvas-0x18':color=rgb(lin(ar,2));ret()
 elif name in ['canvas-0x60','canvas-0x68']:events.append(dict(kind='rect'if name.endswith('60')else'ellipse',rect=rect(lin(ar,2)),rgb=color));ret()
 elif name in ['canvas-0x0','canvas-0x44','canvas-0x48','canvas-0xc','canvas-0x50']:ret()
 elif name=='setjmp' or ('PUSHFARCATCH'in name):
  sp=u.reg_read(UC_X86_REG_SP);ret();u.reg_write(UC_X86_REG_SP,sp+8)
 elif name in ['context','sprite-invalidate']or'FARCATCH'in name or'Invalidate'in name:ret()
 elif'FARTHROW'in name:raise RuntimeError(('rejected',ar[:2]))
 else:raise RuntimeError((name,ar[:10],hex(p)))
u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda*a:(_ for _ in()).throw(RuntimeError('interrupt')))
def call(s,o,ar):
 u.mem_write(0xeff00,struct.pack('<'+'H'*(len(ar)+2),0,0xf000,*ar))
 for r,v in[(UC_X86_REG_SS,0xe000),(UC_X86_REG_SP,0xff00),(UC_X86_REG_BP,0),(UC_X86_REG_CS,sel(s)),(UC_X86_REG_IP,o)]:u.reg_write(r,v)
 u.emu_start(base(s)+o,0xfffff,count=1500000,timeout=1000000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('limit')
 return u.reg_read(UC_X86_REG_AX)+u.reg_read(UC_X86_REG_DX)*65536

kirk=0x94000
word(base(130)+0x798,options.seed);word(base(130)+0x79a,0)
def snapshot():
 def part(field):return rptr(obj+field)
 moving=part(0x8c)
 return dict(randomCalls=random_calls,rng=struct.unpack('<I',u.mem_read(base(130)+0x798,4))[0],
  grids=[list(struct.unpack('<42h',u.mem_read(part(0x72+i*4)+0x6a,84)))for i in range(4)],
  previous=signed(read(obj+0x82)),lamps=[read(part(i)+0x76)for i in [0x84,0x88]],
  meterFlip=meter_flip[:],star=read(part(0x6e)+0x6e),enterprise=read(part(0x5e)+0x76),
  slots=list(struct.unpack('<12h',u.mem_read(obj+0x94,24))),
  moving=dict(phase=read(moving+0x7c),target=list(struct.unpack('<2h',u.mem_read(moving+0x7e,4))),
    sourceRect=rect(moving+0x14),rect=rect(moving+0x28))if moving else None,
  deadlines=[struct.unpack('<I',u.mem_read(kirk+i,4))[0]for i in [0x6e,0x76,0x7a,0x7e,0x82]],toggle=read(kirk+0x92))
def background_clock(action):
 global window_end,window_stopped
 for name,off,default in [('pose',0x62,1),('baseMode',6,0),('blink',0x94,0),('subphase',0x66,1),('chance',0x96,0)]:word(kirk+off,action.get(name,default))
 frame=0xef000;u.mem_write(frame-0x100,bytes(0x200));u.mem_write(frame+6,struct.pack('<2H',*ptr(kirk)))
 u.mem_write(frame-6,struct.pack('<I',clock));window_end=base(15)+0x139f;window_stopped=False
 for reg,value in [(UC_X86_REG_SS,0xe000),(UC_X86_REG_SP,0xef00),(UC_X86_REG_BP,0xf000),(UC_X86_REG_DS,sel(130)),(UC_X86_REG_CS,sel(15)),(UC_X86_REG_IP,0x1107)]:u.reg_write(reg,value)
 u.emu_start(base(15)+0x1107,0xfffff,count=1500000,timeout=1000000)
 window_end=None
 if not window_stopped:raise RuntimeError('Original background clock range limit')
call(17,0x6ce,list(ptr(obj)));call(17,0x826,[*ptr(obj),*ptr(canvas),int(options.rare)])
u.mem_write(kirk+0x4e,struct.pack('<2H',*ptr(obj)));word(kirk+0x98,int(options.rare))
initial=snapshot();rows=[]
actions=json.loads(options.actions.read_text())if options.actions else [dict(method='initialize',time=0)]+[dict(method='clock',time=i)for i in range(20,1001,20)]
if len(actions)>4000 or any(not isinstance(a.get('time'),int) or not 0<=a['time']<=600000 for a in actions):raise ValueError('At most4000 actions and bounded integer clocks required')
methods=dict(console=0x140a,enterprise=0x1a62,meter=0x1d3a,star=0x13b4,tribble=0x2d78,spawn=0x2d03,lamp1=0x1a1c,lamp2=0x1a3f)
for action in actions:
 clock=action['time'];method=action['method']
 if method=='initialize':
  for routine in [0x1324,0x19e4,0x310a,0x3222]+([0x2d03]if options.rare else[]):call(17,routine,list(ptr(obj)))
 elif method=='draw':
  call(17,0x11dc,[*ptr(obj),*ptr(canvas)])
  for object in reversed(sprite_lists.get(obj,[])):
   destination=rptr(rptr(object)+8)
   for sg,start in enumerate(bases,1):
    if start<=destination<start+len(m.segs[sg-1]['data']):call(sg,destination-start,[*ptr(object),*ptr(canvas)]);break
 elif method=='clock':background_clock(action)
 else:call(17,methods[method],list(ptr(obj)))
 rows.append(dict(input=action,state=snapshot()))
def normalized(state):
 moving=state['moving']
 if moving and moving['sourceRect']==[0,0,0,0]:moving=None
 return [state['randomCalls'],state['rng'],state['grids'],state['previous'],state['lamps'],state['meterFlip'],state['star'],state['enterprise'],state['slots'],
  [moving['phase'],moving['target'],moving['sourceRect'],moving['rect']]if moving else None,state['deadlines'],state['toggle']]
def digest(state):return hashlib.sha256(json.dumps(normalized(state),separators=(',',':')).encode()).hexdigest()
result=dict(sourceSha256=hashlib.sha256((root/'MISSION.AD').read_bytes()).hexdigest(),seed=options.seed,rare=options.rare,viewport=bounds,
 initial=digest(initial)if options.compact else initial,
 rows=[dict(input=row['input'],sha256=digest(row['state']))for row in rows]if options.compact else rows)
if not options.compact:result.update(events=events,parts=[dict(rect=part['rect'])for part in parts])
options.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
print(str(options.output),random_calls)
