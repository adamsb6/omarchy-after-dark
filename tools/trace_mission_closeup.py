#!/usr/bin/env python3
"""Probe The Mission's original voice and encounter controllers in private memory.

The default probes original arithmetic, shuffle and scheduler segments1/26/27/47.
Encounter modes execute original movement, sound and completion controllers;
bank modes execute their initializers and preparation arithmetic; plant also
executes its125-particle mask drawing, using trapped monochrome pixel writes.
Dedicated inputs probe pool epochs, camera choices, voice-tick boundaries, curve
and rectangle math, and beam geometry/impact timing. Windows/raster/audio calls
are trapped; unknown calls, interrupts and instruction/time exhaustion fail.
This does not execute the complete Windows module or prove native raster/AV
equivalence. The voice-tick probe supplies actor readiness modes. No audio plays.
Requires optional Unicorn and the user's hash-qualified original1992 media.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import time
import wave
from adstartrek_actors import SOURCE_HASHES
from adextract import extract

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path)
parser.add_argument('--seed',type=int,default=1992)
parser.add_argument('--camera',choices=['kirk','tube'],default='kirk')
parser.add_argument('--forced-return',action='store_true')
parser.add_argument('--no-sound-device',action='store_true')
parser.add_argument('--range-input',type=Path,help='JSON list of {seed,bound} inputs for original27:0014')
parser.add_argument('--curve-input',type=Path,help='JSON list of {controls,count} inputs for original4:0000')
parser.add_argument('--rect-input',type=Path,help='JSON list of {start,end,count} inputs for original37:0541')
parser.add_argument('--camera-input',type=Path,help='JSON list of {seed,previous,forcedReturn} camera transition inputs')
parser.add_argument('--pool-input',type=Path,help='JSON list of {seed,slots,weights,count} original47 pool inputs')
parser.add_argument('--voice-tick-input',type=Path,help='JSON list of controlled original26:055f scheduler state inputs')
parser.add_argument('--beam-input',type=Path,help='JSON list of original31:0798 {origin,target,clip,alignTarget} geometry inputs')
parser.add_argument('--encounter',choices=['nomad','botany-bay','planet-killer','romulan','klingon','balok','station','green-face','amoeba','tholian','red-humanoid','energy-hand','battlecruiser','plant','enterprise'])
parser.add_argument('--botany',action='store_true',help='Probe original5:018c Botany Bay drift controller')
parser.add_argument('--nomad',action='store_true',help='Run original28:019e Nomad movement/sound/clip controller')
parser.add_argument('--bounds',nargs=4,type=int,metavar=('LEFT','TOP','RIGHT','BOTTOM'),help='Explicit caller rectangle for an encounter probe')
parser.add_argument('--clock-step-ms',type=int,default=20)
parser.add_argument('--plant-raster-time',type=int,help='Record the exact plant mask pixels at this supplied callback time')
parser.add_argument('--output',type=Path,required=True)
options=parser.parse_args()
if sum([bool(options.encounter),options.botany,options.nomad])>1:parser.error('Choose one encounter')
options.planet_killer=options.encounter=='planet-killer'
options.nomad=options.nomad or options.encounter=='nomad'
options.botany=options.botany or options.encounter=='botany-bay'
options.ship=options.encounter in ['romulan','klingon']
options.balok=options.encounter=='balok'
options.station=options.encounter=='station'
options.face=options.encounter=='green-face'
options.amoeba=options.encounter=='amoeba'
options.tholian=options.encounter=='tholian'
options.red=options.encounter=='red-humanoid'
options.energy=options.encounter=='energy-hand'
options.cruiser=options.encounter=='battlecruiser'
options.plant=options.encounter=='plant'
options.enterprise=options.encounter=='enterprise'
options.bank=options.station or options.amoeba or options.tholian or options.red or options.energy or options.cruiser or options.plant or options.enterprise
encounter=options.nomad or options.botany or options.planet_killer or options.ship or options.balok or options.station or options.face or options.amoeba or options.tholian or options.red or options.energy or options.cruiser or options.plant or options.enterprise
if options.plant_raster_time is not None and (not options.plant or not 0<=options.plant_raster_time<=120000 or options.clock_step_ms<1 or options.plant_raster_time%options.clock_step_ms):parser.error('Plant raster time must be an actual bounded plant callback')
if options.bounds and not encounter:parser.error('Caller bounds belong to an encounter probe')
if options.range_input and (encounter or options.curve_input or options.forced_return or options.no_sound_device):parser.error('Range probe runs separately')
if options.curve_input and (encounter or options.forced_return or options.no_sound_device):parser.error('Curve probe runs separately')
if options.rect_input and (encounter or options.curve_input or options.range_input or options.forced_return or options.no_sound_device):parser.error('Rectangle probe runs separately')
if options.camera_input and (encounter or options.curve_input or options.rect_input or options.range_input or options.forced_return or options.no_sound_device):parser.error('Camera transition probe runs separately')
if options.pool_input and (encounter or options.curve_input or options.rect_input or options.camera_input or options.range_input or options.forced_return or options.no_sound_device):parser.error('Pool probe runs separately')
if options.voice_tick_input and (encounter or options.pool_input or options.curve_input or options.rect_input or options.camera_input or options.range_input or options.forced_return or options.no_sound_device):parser.error('Voice tick probe runs separately')
if options.beam_input and (encounter or options.voice_tick_input or options.pool_input or options.curve_input or options.rect_input or options.camera_input or options.range_input or options.forced_return or options.no_sound_device):parser.error('Beam probe runs separately')
if options.forced_return and options.camera!='kirk':parser.error('Forced return belongs to Kirk')
if not 1<=options.clock_step_ms<=(2000 if options.face else 100):parser.error('Clock step exceeds encounter limit')
if encounter and (options.forced_return or options.no_sound_device):parser.error('Nomad probe has its own sound timeline')

class NE:
 def u16(self,p):return struct.unpack_from('<H',self.b,p)[0]
 def __init__(self,p):
  self.path=p;self.b=p.read_bytes();n=struct.unpack_from('<I',self.b,0x3c)[0];self.n=n
  self.names={}
  for p in [n+self.u16(n+0x26),struct.unpack_from('<I',self.b,n+0x2c)[0]]:
   while self.b[p]:
    z=self.b[p];name=self.b[p+1:p+1+z].decode('cp1252');o=self.u16(p+1+z);self.names[o]=name;p+=z+3
  self.entries={};p=n+self.u16(n+4);end=p+self.u16(n+6);o=1
  while p<end:
   count,kind=self.b[p:p+2];p+=2
   if not count:break
   if not kind:o+=count;continue
   for i in range(count):
    if kind==255:flags,_,seg,off=struct.unpack_from('<BH BH'.replace(' ',''),self.b,p);p+=6
    else:flags,off=struct.unpack_from('<BH',self.b,p);seg=kind;p+=3
    self.entries[o]=(seg,off);o+=1
  self.segs=[]
  for i in range(self.u16(n+0x1c)):
   off,size,flags,alloc=struct.unpack_from('<4H',self.b,n+self.u16(n+0x22)+8*i);off<<=self.u16(n+0x32);size=size or 65536
   self.segs.append(dict(offset=off,size=size,flags=flags,data=self.b[off:off+size]))
  it=n+self.u16(n+0x2a);self.imports=[]
  for i in range(self.u16(n+0x1e)):
   p=it+self.u16(n+self.u16(n+0x28)+2*i);self.imports.append(self.b[p+1:p+1+self.b[p]].decode('ascii'))
  self.relocs=[]
  for si,s in enumerate(self.segs,1):
   rs={}
   if s['flags']&0x100:
    p=s['offset']+s['size'];cnt=self.u16(p);p+=2
    for j in range(cnt):
     src,flags,off,a,b=struct.unpack_from('<BB3H',self.b,p+8*j);kind=flags&3
     if kind==0:target=('entry',b) if a&255==255 else ('internal',a&255,b)
     elif kind==1:target=('ordinal',self.imports[a-1],b)
     elif kind==2:
      q=it+b;target=('name',self.imports[a-1],self.b[q+1:q+1+self.b[q]].decode('ascii'))
     else:target=('osfixup',a,b)
     rs[off]=target
     if not flags&4:
      seen={off}
      while off+2<=s['size']:
       off=self.u16(s['offset']+off)
       if off==65535 or off in seen:break
       seen.add(off);rs[off]=target
   self.relocs.append(rs)


from unicorn import *
from unicorn.x86_const import *
from adextract import extract
ROOT=options.source
for filename,expected in [('MISSION.AD',SOURCE_HASHES['MISSION.AD']),('AD_MOD.DLL','dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'),('ST_SND.DLL','127044f4e7c86ed7b6a024061f80bbd7b153235ded34465ba6b46b095908cd17')]:
 if hashlib.sha256((ROOT/filename).read_bytes()).hexdigest()!=expected:raise ValueError('Unqualified1992 '+filename)
m=NE(ROOT/'MISSION.AD');a=NE(ROOT/'AD_MOD.DLL')
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000);bases=[];p=0x10000
for s in m.segs:bases.append(p);p+=(len(s['data'])+31)//16*16
base=lambda s:bases[s-1];sel=lambda s:base(s)//16
for i,s in enumerate(m.segs,1):u.mem_write(base(i),s['data'])
ptr=lambda p:(p&15,p>>4)
w=lambda p,n:u.mem_write(p,struct.pack('<H',n&65535));r=lambda p:struct.unpack('<H',u.mem_read(p,2))[0]
traps={};ext={};vars={};newptr=0x80000

def alloc(n=1024):
 global newptr
 if n<0 or newptr+(n+15)//16*16>=0x8f000:raise RuntimeError('Private scratch memory budget exhausted')
 p=newptr;newptr+=(n+15)//16*16;return ptr(p)
def trap(name):
 if name not in ext:ext[name]=0x100+len(ext)*8;traps[0xf0000+ext[name]]=name
 return ext[name],0xf000
for i,s in enumerate(m.segs,1):
 if not s['flags']&0x100:continue
 p=s['offset']+s['size'];cnt=m.u16(p);p+=2
 for k in range(cnt):
  width,kind,off,x,y=struct.unpack_from('<BB3H',m.b,p+8*k);t=m.relocs[i-1][off]
  if t[0]=='internal':target=(t[2],sel(t[1]))
  elif t[0]=='ordinal':
   name=a.names.get(t[2],str(t)) if t[1]=='AD_MOD' else str(t)
   if name.startswith('@') and any(q in name for q in ['their','theCachedCanvas']):
    if name not in vars:vars[name]=0x60000+len(vars)*32
    target=ptr(vars[name])
   else:target=trap(name)
  elif t[0]=='entry':target=(m.entries[t[1]][1],sel(m.entries[t[1]][0]))
  elif t[0]=='osfixup':continue
  else:raise ValueError(t)
  chain=[];at=off
  while at!=65535:
   chain.append(at)
   if kind&4:break
   at=struct.unpack_from('<H',s['data'],at)[0]
  for at in chain:
   if width==2:u.mem_write(base(i)+at,struct.pack('<H',target[1]))
   elif width==3:u.mem_write(base(i)+at,struct.pack('<HH',*target))
   elif width==5:w(base(i)+at,target[0])
   else:raise ValueError(width)
aux={46:0x60000,42:0x63000,1:0x65000,63:0x68000};aux_makes=[];aux_jumps=set();aux_sizes={i:len(a.segs[i-1]["data"])for i in aux}
if options.enterprise:
 reverse={entry:name for ordinal,name in a.names.items() if (entry:=a.entries.get(ordinal))}
 for seg,b in aux.items():u.mem_write(b,a.segs[seg-1]['data'])
 for seg,b in aux.items():
  source=a.segs[seg-1]
  for at,t in a.relocs[seg-1].items():
   if t[0]=='osfixup':continue
   if t[0]=='entry':t=('internal',*a.entries[t[1]])
   if t[0]=='internal' and t[1] in aux:target=(t[2],aux[t[1]]>>4)
   else:
    name=reverse.get(tuple(t[1:]),str(t)) if t[0]=='internal' else str(t)
    name='melt-allocate' if name=='@XObject@0$bnew$qui' else 'melt-object-ctor' if name=='@XObject@0$bctr$qv' else name
    target=trap(name)
   #Relocation source width and flags are recorded in the original table.
   q=source['offset']+source['size'];n=a.u16(q);q+=2
   records=[struct.unpack_from('<BB3H',a.b,q+i*8) for i in range(n)]
   record=next(v for v in records if v[2]==at);width,flags=record[:2]
   offsets=[];off=at
   while off!=65535:
    offsets.append(off)
    if flags&4:break
    off=struct.unpack_from('<H',source['data'],off)[0]
   for off in offsets:
    if width==2:w(b+off,target[1])
    elif width==3:u.mem_write(b+off,struct.pack('<HH',*target))
    elif width==5:w(b+off,target[0])
    else:raise RuntimeError(width)
 #Map the original imported Melt API to its own code and state. MakeMeltImage
 #is the only raster boundary: record arguments then execute original Reset.
 for addr,name in list(traps.items()):
  if '@Melt@0' in name:
   entry=next(a.entries[i] for i,n in a.names.items() if n==name);off,selector=entry[1],aux[entry[0]]>>4
   u.mem_write(addr,bytes([0xea])+struct.pack('<HH',off,selector));del traps[addr];aux_jumps.add(addr)
 traps[aux[46]+0x6b]='melt-dtor'
# Mission's rand is1:041d and uses DS:0798/079a. Keep its original
# instructions running; initialize its real state rather than a foreign stub.
lengths={}
for cue in extract(ROOT/'ST_SND.DLL')[1]:
 with wave.open(io.BytesIO(cue.data)) as f:lengths[cue.id]=f.getnframes()*1000//f.getframerate()
objects={};handles={};canvas_rects={};curve_requests=[];raster_requests=[];beam_lines=[];beam_pen=[0,0,0];beam_frame=0;seed=1992;clock=0;events=[];face_frame=0;flips=[];energy_frame=None;plant_mask=bytearray(4096);projectiles=[];projectile_frames={};cruiser_frame=None;enterprise_frame=0
def args(n=14):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16;return list(struct.unpack('<'+'H'*n,u.mem_read(ss+sp+4,n*2)))
def ret(v=0):
 sp=u.reg_read(UC_X86_REG_SP);ss=u.reg_read(UC_X86_REG_SS)*16;o,s=struct.unpack('<HH',u.mem_read(ss+sp,4));u.reg_write(UC_X86_REG_SP,sp+4);u.reg_write(UC_X86_REG_AX,v&65535);u.reg_write(UC_X86_REG_DX,v>>16);u.reg_write(UC_X86_REG_CS,s);u.reg_write(UC_X86_REG_IP,o)
def hook(_,addr,size,__):
 global seed,beam_pen,beam_frame,face_frame,energy_frame,cruiser_frame,enterprise_frame
 if addr==0xf0000:u.emu_stop();return
 if options.enterprise and addr==aux[46]+0x80c:
  ar=args();p=ar[0]+ar[1]*16
  aux_makes.append(dict(time=clock,level=r(p+4),resolution=r(p+6),minimumChange=r(p+8),rect=list(struct.unpack('<4h',u.mem_read(p+0x5a,8)))))
  u.reg_write(UC_X86_REG_CS,aux[46]>>4);u.reg_write(UC_X86_REG_IP,0x1a78);return
 if options.enterprise and addr in aux_jumps:return
 if options.enterprise and any(b<=addr<b+aux_sizes[i]for i,b in aux.items()) and addr not in traps:return
 name=traps.get(addr)
 if options.ship and addr==base(4):
  ar=args();controls=[list(struct.unpack('<2h',u.mem_read(ar[i]+ar[i+1]*16,4))) for i in [3,5,7,9]]
  curve_requests.append(dict(count=ar[2],controls=controls))
 if options.enterprise and addr==base(39)+0x12d4:enterprise_frame=args()[2]
 if options.energy and addr==base(13)+0xff4:energy_frame=args()[2]
 if options.cruiser and addr==base(52)+0x1b7:
  ar=args();p=ar[0]+ar[1]*16
  read=lambda at,n:list(struct.unpack('<'+'h'*n,u.mem_read(ar[at]+ar[at+1]*16,n*2)))
  projectiles.append(dict(pointer=p,time=clock,seed=r(base(130)+0x798)+r(base(130)+0x79a)*65536,follow=read(2,2),motionStart=read(4,2),motionTarget=read(6,2),duration=ar[8]+ar[9]*65536,clip=read(10,4)))
 if options.cruiser and addr==base(14)+0x1624:cruiser_frame=args()[2]
 if name is None:
  if not any(base(s)<=addr<base(s)+len(m.segs[s-1]['data']) for s in ([1,27,31] if options.beam_input else [1,22] if options.camera_input else [1,37] if options.rect_input else [1,4,11] if options.curve_input else [1,2,3,4,5,6,7,9,10,11,12,13,14,23,24,27,28,30,33,35,36,37,38,39,40,47,49,50,52,55] if encounter else [1,26,27,47])):raise RuntimeError(('forbidden',hex(addr),u.reg_read(UC_X86_REG_CS),u.reg_read(UC_X86_REG_IP)))
  return
 ar=args()
 if 'GetMilliseconds' in name:ret(clock)
 elif name=='beam-frame-count':ret(3)
 elif name=='beam-set-frame':beam_frame=ar[2];ret()
 elif options.beam_input and 'Background@0AddSprite' in name:
  u.mem_write(ar[2]+ar[3]*16+0x28,bytes(u.mem_read(ar[6]+ar[7]*16,8)));ret()
 elif options.beam_input and (name=='beam-canvas-noop' or 'XCanvas@0GSave' in name or 'XCanvas@0GRestore' in name or 'XRegion@0RectRegion' in name or 'XRegion@0SectRegion' in name):ret()
 elif name=='beam-color':beam_pen=[n>>8 for n in struct.unpack('<3H',u.mem_read(ar[2]+ar[3]*16,6))];ret()
 elif name=='beam-line':
  points=[list(struct.unpack('<2h',u.mem_read(ar[i]+ar[i+1]*16,4))) for i in [2,4]]
  beam_lines.append(dict(origin=points[0],target=points[1],rgb=beam_pen));ret()
 elif name=='sound-state':ret()
 elif options.voice_tick_input and 'Play$' in name:events.append(dict(kind='play',time=clock,cue=objects[ar[2]+ar[3]*16]));ret()
 elif name=='camera-service' or (options.camera_input and ('XHeap@0UseHeap' in name or 'XHeap@0RestoreHeap' in name or 'GetCapsLockChange' in name)):ret()
 elif name=='_SetXRect':u.mem_write(ar[0]+ar[1]*16,struct.pack('<4H',*ar[2:6]));ret()
 elif 'XSound@0$bctr' in name:
  off,seg=alloc();objects[off+seg*16]=None;ret(off+seg*65536)
 elif 'XSound@0LoadSound' in name:objects[ar[0]+ar[1]*16]=ar[2]+ar[3];events.append(dict(kind='load',cue=ar[2]+ar[3]));ret()
 elif 'XSound@0GetSoundLength' in name:ret(lengths[objects[ar[0]+ar[1]*16]])
 elif 'XHandle@0$bctr' in name:
  off,seg=alloc(64);p=off+seg*16;w(p,0);w(p+2,0x7200 if options.bank else 0x7000);handles[p]={};ret(off+seg*65536)
 elif name.startswith('handle-method-'):
  p=ar[0]+ar[1]*16;method=int(name.rsplit('-',1)[1])
  #Inspected AD_MOD20:0a24 vtable: Allocate/Dispose/Access/Permanent/
  #Release/Lock/LockPermanent/Unlock. These are private scratch buffers.
  if method==4:
   n=ar[2]+ar[3]*65536;o,t=alloc(n);handles[p]=dict(size=n,pointer=o+t*65536);ret()
  elif method in [12,16,24,28]:ret(handles[p]['pointer'])
  elif method in [0,8,20,32]:ret()
  else:raise RuntimeError((name,ar[:9]))
 elif name=='exception' or 'FARCATCH' in name:ret()
 elif options.bank and ('XObject@0$bnew' in name or 'XImage@0$bctr' in name or 'WinOffScreenCanvas@0$bctr' in name):
  off,seg=alloc(ar[0] if 'XObject@0$bnew' in name else 128);p=off+seg*16;w(p,0);w(p+2,0x7000);canvas_rects[p]=[0,0,162,43] if options.enterprise else [0,0,96,131] if options.plant else [0,0,202,106] if options.cruiser else [0,0,128,132] if options.energy else [0,0,80,109] if options.red else [0,0,60,54] if options.tholian else [0,0,112,92] if options.amoeba else [0,0,175,118];ret(off+seg*65536)
 elif options.bank and ('XObject@0$bctr' in name or 'XObject@0$bdtr' in name or 'XObject@0$bdele' in name):ret(ar[0]+ar[1]*65536)
 elif options.plant and ('LRUBase@0$bctr' in name or 'LRUThing@0$bctr' in name):
  if ar[0] or ar[1]:ret(ar[0]+ar[1]*65536)
  else:
   off,seg=alloc(1024);ret(off+seg*65536)
 elif options.plant and 'LRUBase@0GetThing' in name:ret(0x74000000)
 elif options.plant and 'XCanvas@0GetPixels' in name:ret(0x75000000)
 elif options.plant and name=='pixel-set':
  x,y=struct.unpack('<2h',u.mem_read(ar[2]+ar[3]*16,4));color=ar[4]+ar[5]*65536
  if not(0<=x<64 and 0<=y<64) or color not in [0,0xffffff]:raise RuntimeError(('pixel',x,y,color))
  plant_mask[y*64+x]=int(color==0);ret()
 elif options.plant and name=='_CenterXRect':ret()
 elif options.plant and ('LRUBase@0ILRUBase' in name or 'Background@0Invalidate' in name):ret()
 elif options.enterprise and name=='canvas-bounds':u.mem_write(ar[2]+ar[3]*16,struct.pack('<4h',*canvas_rects[ar[0]+ar[1]*16]));ret()
 elif options.enterprise and name=='melt-allocate':
  off,seg=alloc(ar[0]);ret(off+seg*65536)
 elif options.enterprise and name=='melt-object-ctor':ret(ar[0]+ar[1]*65536)
 elif options.enterprise and name=='melt-dtor':ret()
 elif options.bank and ('Background@0GetMixCanvas' in name or 'Background@0GetCanvas' in name):ret(0x71000000)
 elif options.bank and ('Background@0GetMixDepth' in name or 'XCanvas@0GetDepth' in name):ret(8)
 elif options.bank and ('XImage@0LoadImage' in name or 'XImage@0LoadMask' in name):
  if options.enterprise:
   if ar[2:4]!=[3000,1]:raise RuntimeError(('enterpriseload',ar[:6]))
  elif options.plant:
   if ar[2:4]!=[4230,19]:raise RuntimeError(('plantload',ar[:6]))
  elif options.cruiser:
   if ar[2:4]!=[3000,2]:raise RuntimeError(('cruiserload',ar[:6]))
  elif options.energy:
   if ar[2:4] not in [[4230,8],[4230,9]]:raise RuntimeError('Unqualified energy image request')
   canvas_rects[ar[0]+ar[1]*16]=[0,0,69,81] if ar[3]==8 else [0,0,128,132]
  elif options.red:
   if ar[2:4] not in [[4230,0],[4230,1]]:raise RuntimeError('Unqualified humanoid image request')
   canvas_rects[ar[0]+ar[1]*16]=[0,0,73 if ar[3]==0 else 80,109]
  elif ar[2:4]!=([3000,8] if options.tholian else [4230,2] if options.amoeba else [3000,4]):raise RuntimeError('Unqualified station image request')
  ret()
 elif options.bank and ('XImage@0GetBounds' in name or name=='canvas-bounds'):
  u.mem_write(ar[2]+ar[3]*16,struct.pack('<4h',*canvas_rects[ar[0]+ar[1]*16]));ret()
 elif options.bank and 'WinOffScreenCanvas@0IOffScreenCanvas' in name:
  canvas_rects[ar[0]+ar[1]*16]=list(struct.unpack('<4h',u.mem_read(ar[2]+ar[3]*16,8)));ret()
 elif (options.amoeba or options.tholian or options.red or options.cruiser) and 'XCanvas@0FlipCanvas' in name:flips.append(ar[4:6]);ret()
 elif options.plant and name=='plant-flip':flips.append(ar[2:4]);ret()
 elif options.plant and name=='plant-frame':ret()
 elif options.bank and (name=='canvas-noop' or 'XCanvas@0CopyPixels' in name or 'XImage@0Draw' in name or 'XCanvas@0FlipCanvas' in name):ret()
 elif (options.tholian or options.cruiser or options.plant) and name=='multi-image-load':
  for i,at in enumerate([0,2]):u.mem_write(ar[at]+ar[at+1]*16,struct.pack('<HH',0x200+i*0x100,0x7100))
  ret()
 elif options.plant and name=='multi-frame-bounds':u.mem_write(ar[2]+ar[3]*16,struct.pack('<4h',0,0,96,131));ret()
 elif options.tholian and name=='multi-frame-bounds':
  sizes=[(60,54),(50,55),(47,54)];width,height=sizes[ar[4]]
  u.mem_write(ar[2]+ar[3]*16,struct.pack('<4h',0,0,width,height));ret()
 elif options.bank and name=='frame-init':
  p=ar[0]+ar[1]*16;v=bytes(u.mem_read(ar[6]+ar[7]*16,8));u.mem_write(p+0x14,v);u.mem_write(p+0x28,v);w(p+0x50,0);w(p+0x52,0)
  if options.tholian or options.cruiser:u.mem_write(p+0x64,struct.pack('<4H',*ar[4:6],*ar[8:10]))
  ret()
 elif options.plant and 'Sprite@0ISprite' in name:
  p=ar[0]+ar[1]*16;v=bytes(u.mem_read(ar[4]+ar[5]*16,8));u.mem_write(p+0x14,v);u.mem_write(p+0x28,v);w(p+0xc,ar[12]);w(p+0xe,ar[13]);w(p+0x1c,ar[6]);w(p+0x1e,ar[7]);u.mem_write(p+0x20,bytes(u.mem_read(ar[8]+ar[9]*16,8)));ret()
 elif (options.cruiser or options.plant) and 'Sprite@0$bctr' in name:ret(ar[0]+ar[1]*65536)
 elif options.cruiser and ('Sprite@0$bdtr' in name or name=='projectile-dtor'):ret()
 elif options.cruiser and name=='projectile-bounds':u.mem_write(ar[2]+ar[3]*16,struct.pack('<4h',0,0,32,34));ret()
 elif options.cruiser and name=='projectile-frame-count':ret(2)
 elif options.cruiser and name=='projectile-set-frame':projectile_frames[ar[0]+ar[1]*16]=ar[2];ret()
 elif encounter:
  def address(i=0):return ar[i]+ar[i+1]*16
  def rect(p):return list(struct.unpack('<4h',u.mem_read(p,8)))
  def write_rect(p,v):u.mem_write(p,struct.pack('<4h',*v))
  if 'Sprite@0SetImage$' in name or 'Sprite@0SetMask$' in name:ret()
  elif 'Sprite@0SetImageRect' in name:write_rect(address()+0x14,rect(address(2)));ret()
  elif 'Sprite@0SetMaskRect' in name:write_rect(address()+0x20,rect(address(2)));ret()
  elif name=='sprite-move-to':
   p=address();v=rect(address(2));write_rect(p+0x28,v)
   if r(p+0x54):w(p+0x50,(v[2]-v[0])//2);w(p+0x52,(v[3]-v[1])//2)
   ret()
  elif name=='sound-state' or 'Background@0RemoveSprite' in name or name=='canvas-lock':ret()
  elif name=='face-bounds':
   sizes=[(35,49),(32,49),(29,46)];face_frame=ar[4];width,height=sizes[face_frame];write_rect(address(2),[0,0,width,height]);ret()
  elif options.face and 'Background@0GetCanvas' in name:ret(0x71000000)
  elif name=='frame-bounds':write_rect(address(2),[0,0,177,209]);ret()
  elif 'XCanvas@0CopyPixelsMask' in name:
   raster_requests.append(dict(time=clock,**({'frame':face_frame} if options.face else {}),sourceRect=rect(address(6)),maskRect=rect(address(8)),destinationRect=rect(address(10))));ret()
  elif name=='_ZeroBaseXRect':
   v=rect(address());write_rect(address(),[0,0,v[2]-v[0],v[3]-v[1]]);ret()
  elif name=='sprite-flip':
   w(address()+0x6e,ar[2]);w(address()+0x70,ar[3]);ret()
  elif 'SetMoveByMiddle' in name:
   p=address();w(p+0x54,ar[2]);v=rect(p+0x28)
   if ar[2]:w(p+0x50,(v[2]-v[0])//2);w(p+0x52,(v[3]-v[1])//2)
   ret()
  elif 'Sprite@0GetSpriteRect' in name or 'Sprite@0GetImageRect' in name:
   write_rect(address(2),rect(address()+(0x14 if 'ImageRect' in name else 0x28)));ret()
  elif 'Sprite@0GetPosition' in name:
   p=address();v=rect(p+0x28);u.mem_write(0x94000,struct.pack('<2h',v[0]+r(p+0x50),v[1]+r(p+0x52)));o,s=ptr(0x94000);ret(o+s*65536)
  elif 'Sprite@0MoveSpriteAbs' in name:
   p=address();x,y=struct.unpack('<2h',u.mem_read(address(2),4));v=rect(p+0x28)
   x-=r(p+0x50);y-=r(p+0x52);write_rect(p+0x28,[x,y,x+v[2]-v[0],y+v[3]-v[1]]);ret()
  elif options.plant and 'Sprite@0GetImageRect' in name:write_rect(address(2),rect(address()+0x14));ret()
  elif options.enterprise and ('Sprite@0SetImage' in name or 'Sprite@0SetMask' in name):ret()
  elif options.enterprise and 'Background@0Invalidate' in name:ret()
  elif 'Background@0AddSprite' in name:write_rect(address(2)+0x28,rect(address(6)));ret()
  elif options.plant and name=='_PtInXRect':
   point=list(struct.unpack('<2h',u.mem_read(address(),4)));v=rect(address(2));ret(int(v[0]<=point[0]<v[2] and v[1]<=point[1]<v[3]))
  elif options.cruiser and name=='_SectXRect':
   a,b=rect(address()),rect(address(2));v=[max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])];write_rect(address(4),v);ret(int(v[2]>v[0] and v[3]>v[1]))
  elif name=='_OffsetXRect':
   v=rect(address());x=ar[2]-(65536 if ar[2]>=32768 else 0);y=ar[3]-(65536 if ar[3]>=32768 else 0)
   write_rect(address(),[v[0]+x,v[1]+y,v[2]+x,v[3]+y]);ret()
  elif 'Play$' in name:events.append(dict(kind='play',time=clock,cue=objects[address(2)]));ret()
  else:raise RuntimeError((name,ar[:9],hex(addr)))
 else:raise RuntimeError((name,ar[:9],hex(addr)))
u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *a:(_ for _ in ()).throw(RuntimeError('interrupt')))
def call(s,o,ar):
 u.mem_write(0xeff00,struct.pack('<'+'H'*(len(ar)+2),0,0xf000,*ar));u.reg_write(UC_X86_REG_SS,0xe000);u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0);u.reg_write(UC_X86_REG_CS,sel(s));u.reg_write(UC_X86_REG_IP,o)
 started=time.monotonic()
 # A255-point original curve executes many bounded integer instructions.
 # Wall time is a load guard, not part of the source semantics; keep the
 # instruction cap fixed while allowing contended reference/CI machines.
 u.emu_start(base(s)+o,0xfffff,count=1500000 if options.curve_input or options.ship or options.plant or options.enterprise else 300000,timeout=2000000 if options.curve_input or options.ship or options.plant or options.enterprise else 100000)
 if u.reg_read(UC_X86_REG_CS)!=0xf000:
  raise RuntimeError(f'Original{s}:{o:04x} stopped at {u.reg_read(UC_X86_REG_CS):04x}:{u.reg_read(UC_X86_REG_IP):04x}; wallTimeout={bool(u.query(UC_QUERY_TIMEOUT))}, elapsed={time.monotonic()-started:.3f}s (instruction bounds unchanged)')
 return u.reg_read(UC_X86_REG_AX)+u.reg_read(UC_X86_REG_DX)*65536
obj=0x90000;pool=0x92000
seed=options.seed
if not 0<=seed<=65535:raise ValueError("Original srand takes an unsigned16-bit seed")
w(base(130)+0x798,seed);w(base(130)+0x79a,0)
if options.beam_input:
 for offset in [0x44,0x48,0x50,0x0c,0x18,0x58]:
  o,t=trap('beam-color' if offset==0x18 else 'beam-line' if offset==0x58 else 'beam-canvas-noop')
  w(0x70000+offset,o);w(0x70000+offset+2,t)
 w(0x71000,0);w(0x71002,0x7000)
 values=[]
 for request in json.loads(options.beam_input.read_text()):
  origin,target,clip=request['origin'],request['target'],request['clip']
  if len(origin)!=2 or len(target)!=2 or len(clip)!=4 or any(not isinstance(n,int) or not -32768<=n<=32767 for n in origin+target+clip) or clip[2]<=clip[0] or clip[3]<=clip[1]:raise ValueError('Beam probe requires signed16-bit points and a nonempty clip rectangle')
  u.mem_write(obj+0x9c,struct.pack('<4h',*origin,*target));w(obj+0xd4,4);w(obj+0xd8,int(request.get('alignTarget',False)))
  u.mem_write(obj+0xa4,bytes(u.mem_read(base(93)+0x74,24)));u.mem_write(0x95000,struct.pack('<4h',*clip))
  beam_lines=[];call(31,0x798,[*ptr(obj),*ptr(0x71000),*ptr(0x95000),*ptr(0x95000),0])
  value=dict(input=request,lines=beam_lines.copy())
  if 'times' in request:
   times=request['times']
   if not 1<=len(times)<=512 or any(not isinstance(n,int) or not 0<=n<=60000 for n in times) or times!=sorted(times):raise ValueError('Beam times must be1..512 increasing bounded millisecond values')
   w(obj+0xda,0);w(obj+0xd6,1);w(obj+0xe4,0)
   u.mem_write(obj+0x88,struct.pack('<HH',*ptr(0x71000)));u.mem_write(obj+0x8c,struct.pack('<4h',*clip))
   u.mem_write(obj+0x94,struct.pack('<4h',target[0]-11,target[1]-13,target[0]+11,target[1]+13))
   traps[base(33)+0x3a8]='beam-frame-count';traps[base(33)+0x26c]='beam-set-frame';beam_frame=0
   timing=[]
   for clock in times:
    call(31,0x49f,[*ptr(obj)]);timing.append(dict(time=clock,phase=r(obj+0xda),impactFrame=beam_frame))
   value['timing']=timing
  values.append(value)
 result=dict(sourceSha256=SOURCE_HASHES['MISSION.AD'],controller='31:0798/0967',values=values,
  qualifications=['Original line geometry, RGB selection and point-offset instructions execute; canvas/region services are trapped.',
   'Line endpoint coordinates are recorded; Windows GDI clipping/raster pixels are not emulated.'])
elif options.voice_tick_input:
 #Initialize a real two-cue1303/1304 plan, then restore its valid private
 #sound objects for each controlled boundary case. No original actor runs.
 w(base(130)+0x798,12345);w(base(130)+0x79a,0);w(obj+0x3e,1)
 call(47,0x99,[*ptr(pool),0x28,sel(93),0x30,sel(93),4]);call(26,0x81b,[*ptr(obj),*ptr(pool),0])
 baseline=bytes(u.mem_read(obj,256));traps[base(27)+0x544]='sound-state'
 def put_long(p,n):w(p,n);w(p+2,n>>16)
 def get_long(p):return r(p)+r(p+2)*65536
 values=[]
 for request in json.loads(options.voice_tick_input.read_text()):
  phase,mode,clock=request['phase'],request['mode'],request['now']
  if phase not in range(5) or mode not in range(10) or not 0<=clock<=60000:raise ValueError('Controlled voice state out of bounds')
  u.mem_write(obj,baseline);w(obj+0x3c,phase);w(obj+6,mode);w(obj+0x34,1 if phase==3 else 0)
  put_long(obj+0x38,0);put_long(obj+8,0xffffffff if phase in [1,2,3] else 10000)
  put_long(obj+0x1c,500);put_long(obj+0x20,3000)
  w(obj+0x28,int(request.get('kind',0)));w(obj+0x2e,int(request.get('quiet',False)))
  put_long(base(130)+0x87a,1000);put_long(base(130)+0x87e,10000)
  events=[];call(26,0x55f,[*ptr(obj)])
  values.append(dict(input=request,phase=r(obj+0x3c),mode=r(obj+6),index=r(obj+0x34),
   times=[get_long(obj+0x1c),get_long(obj+0x20)],duration=get_long(obj+8),
   voiceEnd=get_long(base(130)+0x87a),savedDuration=get_long(base(130)+0x87e),events=events))
 result=dict(sourceSha256=SOURCE_HASHES['MISSION.AD'],controller='26:055f',values=values,
  qualifications=['Original two-cue objects initialized by26:081b; controlled scheduler/mode/timer states are restored before each tick.',
   'Source actor readiness is supplied as mode; Windows/audio services are trapped and no actor/render code executes.'])
elif options.pool_input:
 values=[]
 for request in json.loads(options.pool_input.read_text()):
  before,slots,count=request['seed'],request['slots'],request['count'];weights=request.get('weights',[1]*len(slots))
  if not 0<=before<=65535 or len(slots)!=len(weights) or not 1<=sum(weights)<=32 or not 1<=count<=128 or any(not isinstance(n,int) or not 0<=n<=65535 for n in slots+weights):
   raise ValueError('Bounded original pool needs a16-bit seed,1..32 weighted entries and1..128 draws')
  u.mem_write(pool,bytes(1024));u.mem_write(0x95000,struct.pack('<'+'H'*len(slots),*slots));u.mem_write(0x95100,struct.pack('<'+'H'*len(weights),*weights))
  w(base(130)+0x798,before);w(base(130)+0x79a,0)
  call(47,0x99,[*ptr(pool),*ptr(0x95000),*ptr(0x95100),len(slots)])
  initial=list(struct.unpack('<'+'H'*sum(weights),u.mem_read(pool+4,sum(weights)*2)))
  draws=[]
  for i in range(count):
   call(47,0x129,[*ptr(pool),*ptr(0x96000),*ptr(0x96002),*ptr(0x96004)])
   draws.append(r(0x96000)|r(0x96002)|r(0x96004))
  values.append(dict(seed=before,slots=slots,weights=weights,count=count,initialValues=initial,draws=draws,
   finalValues=list(struct.unpack('<'+'H'*sum(weights),u.mem_read(pool+4,sum(weights)*2))),
   index=r(pool+0x46),history=r(pool+0x48),seedAfter=r(base(130)+0x798)+r(base(130)+0x79a)*65536))
 result=dict(sourceSha256=SOURCE_HASHES['MISSION.AD'],controller='47:0099/0129/023e',values=values,
  qualification='Pool memory is explicitly zeroed before original initialization; this qualifies controlled pool behavior, not whole-module heap/random state.')
elif options.camera_input:
 for segment,offset in [(55,0),(55,0x40),(1,0xcdc)]:traps[base(segment)+offset]='exception'
 #Run the complete22:0ea2 stack frame, entering state5 with no live
 #encounter. Ambient22:304d is separately qualified and omitted here, so
 #these draws qualify the chooser, not whole-module random consumption.
 traps[base(22)+0x304d]='camera-service'
 for off in [0x44,0x48]:
  o,t=trap('camera-service');w(0x70000+off,o);w(0x70000+off+2,t)
 w(0x71000,0);w(0x71002,0x7000)
 u.mem_write(base(93),struct.pack('<HH',*ptr(0x71000)))
 values=[]
 for request in json.loads(options.camera_input.read_text()):
  before,previous=request['seed'],request['previous'];forced=bool(request.get('forcedReturn',False))
  if not 0<=before<=65535 or previous not in [0,2,3]:raise ValueError('Camera probe needs a16-bit seed and source camera0/2/3')
  w(base(130)+0x798,before);w(base(130)+0x79a,0);w(base(130)+0x86c,previous)
  w(obj+0x78,5);w(obj+6,int(forced));call(22,0xea2,[*ptr(obj)])
  values.append(dict(seed=before,previous=previous,forcedReturn=forced,nextCamera=r(obj+0x78),
   seedAfter=r(base(130)+0x798)+r(base(130)+0x79a)*65536,forcedReturnAfter=r(obj+6)))
 result=dict(sourceSha256=SOURCE_HASHES['MISSION.AD'],controller='22:0ea2;1361-13d5',values=values,
  qualification='Original camera selection executes with no active encounter; ambient random draws, rendering and heap operations are excluded.')
elif options.rect_input:
 values=[]
 for request in json.loads(options.rect_input.read_text()):
  start,end,count=request['start'],request['end'],request['count']
  if any(len(v)!=4 or any(not isinstance(n,int) or not -32768<=n<=32767 for n in v) for v in [start,end]) or not 2<=count<=64:
   raise ValueError('Rectangle probe needs signed16-bit rectangles and2..64 frames')
  u.mem_write(0x95000,struct.pack('<8h',*start,*end))
  call(37,0x541,[*ptr(0x96000),*ptr(0x95000),*ptr(0x95008),count])
  values.append(dict(start=start,end=end,count=count,rectangles=list(map(list,struct.iter_unpack('<4h',u.mem_read(0x96000,count*8))))))
 result=dict(sourceSha256=SOURCE_HASHES['MISSION.AD'],generator='37:0541',values=values,
  qualification='Original image-bank rectangle arithmetic only; Windows stretch rasterization is outside this probe.')
elif options.range_input:
 values=[]
 for request in json.loads(options.range_input.read_text()):
  before=request['seed'];bound=request['bound']
  if not 0<=before<=65535 or not -2147483648<=bound<=2147483647:raise ValueError('Original srand/range input out of bounds')
  w(base(130)+0x798,before);w(base(130)+0x79a,0)
  value=call(27,0x14,[bound&65535,(bound>>16)&65535])
  values.append(dict(seed=before,bound=bound,value=value,seedAfter=r(base(130)+0x798)+r(base(130)+0x79a)*65536))
 result=dict(sourceSha256=SOURCE_HASHES['MISSION.AD'],controller='27:0014',values=values)
elif options.curve_input:
 for segment,offset in [(55,0),(55,0x40),(1,0xcdc)]:traps[base(segment)+offset]='exception'
 for off in range(0,36,4):o,t=trap('handle-method-'+str(off));w(0x70000+off,o);w(0x70000+off+2,t)
 curves=[]
 for request in json.loads(options.curve_input.read_text()):
  controls=request['controls'];count=request.get('count',255)
  if len(controls)!=4 or any(len(point)!=2 for point in controls) or not 1<=count<=255:
   raise ValueError('Curve probe requires four points and count1..255')
  for i,point in enumerate(controls):u.mem_write(0x95000+i*4,struct.pack('<2h',*point))
  call(4,0,[*ptr(0x96000),count,*ptr(0x95000),*ptr(0x95004),*ptr(0x95008),*ptr(0x9500c)])
  #Original40:0320-033c writes this final endpoint after the shared helper.
  u.mem_write(0x96000+count*4,struct.pack('<2h',*controls[3]))
  curves.append(dict(count=count,controls=controls,points=list(map(list,struct.iter_unpack('<2h',u.mem_read(0x96000,(count+1)*4))))))
 result=dict(sourceSha256=SOURCE_HASHES['MISSION.AD'],generator='4:0000',curves=curves,
     qualifications=['Only original cubic-curve/arithmetic code executes in private memory.',
      'Scratch XHandle methods are trapped using inspected AD_MOD20:0a24 vtable.',
      'Final endpoint is copied exactly as the original caller40:0320-033c does.'])
elif encounter:
 # Reconstruct only the fields written by28:009a/33:014a and Sprite's
 # SetMoveByMiddle. Original28/24 code still determines every subsequent
 # position, phase, cue order, clip predicate and completion condition.
 # Sprite adapters implement the inspected AD_MOD51:0427/05c1/0665 protocol.
 width,height=(112,95) if options.encounter=='romulan' else (238,50) if options.encounter=='klingon' else (175,118) if options.station else (177,209) if options.balok else (213,53) if options.planet_killer else (194,59) if options.botany else (54,208)
 u.mem_write(obj+0x14,struct.pack('<4h',0,0,width,height))
 u.mem_write(obj+0x28,struct.pack('<4h',0,0,width,height))
 bounds=options.bounds or ([0,0,640,480] if options.nomad or options.plant else [106,75,536,268] if options.energy else [106,75,536,318])
 # Factory22:1974 passes the full fitted frame to Nomad/plant. Other
 # encounters use93:000c; using that inner rect for Nomad is incorrect.
 u.mem_write(obj+0x13c,struct.pack('<4h',*bounds))
 for offset,value in [(0xc,1),(0x50,width//2),(0x52,height//2),(0xc8,1),(0x114,2),
     (0x144,1 if options.nomad else 0),(0x148,15 if options.nomad else 150)]:w(obj+offset,value)
 w(base(130)+0x86a,1)
 if options.ship:
  u.mem_write(obj+0x556,struct.pack('<4h',0,0,width,height));w(obj+0x148,100);w(obj+0x50,0);w(obj+0x52,0)
  for segment,offset in [(55,0),(55,0x40),(1,0xcdc)]:traps[base(segment)+offset]='exception'
  for off in range(0,36,4):o,t=trap('handle-method-'+str(off));w(0x70000+off,o);w(0x70000+off+2,t)
  traps[base(33)+0x3cb]='sprite-flip'
 if options.planet_killer:
  w(obj+0x158,65535);w(obj+0x15c,0);traps[base(33)+0x3cb]='sprite-flip'
 pool_offset,pool_weights,pool_count=(0x50,0x58,4) if options.ship else (0x38,0x44,6)
 call(47,0x99,[*ptr(pool),pool_offset,sel(93),pool_weights,sel(93),pool_count])
 u.mem_write(base(93)+0x14,struct.pack('<HH',*ptr(pool)))
 if options.bank:
  for segment,offset in [(55,0),(55,0x40),(1,0xcdc)]:traps[base(segment)+offset]='exception'
  for off in range(0,36,4):o,t=trap('handle-method-'+str(off));w(0x72000+off,o);w(0x72000+off+2,t)
  for off in [0,0x44,0x48,0x4c,0x90]:
   o,t=trap('canvas-bounds' if off==0x4c else 'canvas-noop');w(0x70000+off,o);w(0x70000+off+2,t)
  o,t=trap('sprite-move-to');w(0x70004,o);w(0x70006,t);w(obj,0);w(obj+2,0x7000)
  w(0x71000,0);w(0x71002,0x7000);canvas_rects[0x71000]=[0,0,640,480]
  traps[base(33)+0x14a]='frame-init';u.mem_write(0x95000,struct.pack('<4h',*bounds))
  if options.tholian or options.cruiser or options.plant:
   traps[base(27)+0x1ed]='multi-image-load';traps[base(32)+0x49f]='multi-frame-bounds'
  if options.cruiser:
   traps[base(32)+0x49f]='projectile-bounds';traps[base(33)+0x3a8]='projectile-frame-count';traps[base(33)+0x26c]='projectile-set-frame';traps[base(52)+0x79]='projectile-dtor';w(base(93)+4,1)
  if options.plant:
   for i,color in enumerate([0xffffff,0x808080,0x008080,0x000080,0x800000,0]):u.mem_write(0x74000+4+i*4,struct.pack('<I',color))
   u.mem_write(0x74000,struct.pack('<I',0xffffff));w(0x75000,0);w(0x75002,0x7600)
   for off,name in [(4,'canvas-noop'),(8,'canvas-noop'),(0x2c,'pixel-set')]:
    o,t=trap(name);w(0x76000+off,o);w(0x76000+off+2,t)
   for off in [0x18,0x44,0x48,0x60]:
    o,t=trap('canvas-noop');w(0x70000+off,o);w(0x70000+off+2,t)
   traps[base(33)+0x3cb]='plant-flip';traps[base(33)+0x26c]='plant-frame'
  if options.enterprise:
   for off in [0,0x44,0x48]:
    o,t=trap('canvas-noop');w(0x70000+off,o);w(0x70000+off+2,t)
   o,t=trap('canvas-bounds');w(0x7004c,o);w(0x7004e,t)
  call(39 if options.enterprise else 12 if options.plant else 14 if options.cruiser else 13 if options.energy else 2 if options.red else 7 if options.tholian else 3 if options.amoeba else 50,0x2dc if options.enterprise else 0xdc if options.plant else 0x38b if options.cruiser else 0x300 if options.energy else 0x2dc if options.red else 0x258 if options.amoeba or options.tholian else 0x213,[*ptr(obj),*ptr(0x71000),*ptr(0x95000),1,0])
  rectangles=list(map(list,struct.iter_unpack('<4h',u.mem_read(obj+(0x176 if options.cruiser else 0x154 if options.energy else 0x186 if options.amoeba or options.tholian or options.red else 0x554),(8 if options.cruiser else 10 if options.energy else 12)*8))))
 if options.face:
  w(obj+0x148,2000);w(obj+0x15c,0x7100)
  for off in [0x44,0x48]:
   o,t=trap('canvas-lock');w(0x70000+off,o);w(0x70000+off+2,t)
  w(0x71000,0);w(0x71002,0x7000);traps[base(32)+0x49f]='face-bounds'
 if options.balok:
  #38:0121-01eb stores the image/mask canvas pointers and the2000ms tail.
  #Canvas lock/unlock have no arithmetic/state effects.32:049f is the
  #IFrame bounds accessor; bitmap4243 is177x209 in the original resource.
  w(obj+0x148,2000);w(obj+0x154,0);w(obj+0x156,0x7100)
  for off in [0x44,0x48]:
   o,t=trap('canvas-lock');w(0x70000+off,o);w(0x70000+off+2,t)
  w(0x71000,0);w(0x71002,0x7000)
  traps[base(32)+0x49f]='frame-bounds'
 traps[base(27)+0x544]='sound-state'
 if options.planet_killer:
  #9:0161-019b picks a target within this image-relative rectangle.
  #27:009b consumes both source random draws, including its zero-height Y.
  u.mem_write(0x95000,struct.pack('<4h',width//3,height//2,width-width//8,height//2))
  call(27,0x9b,[*ptr(obj+0x14c),*ptr(0x95000)])
 def plant_state():
  helper=r(obj+0x154)+r(obj+0x156)*16;field=r(helper+0x6a)+r(helper+0x6c)*16
  particles=[]
  for i in range(r(field+0x12)):
   at=r(field+0x14+i*4)+r(field+0x16+i*4)*16
   particles.append(list(struct.unpack('<10h',u.mem_read(at+4,20))))
  return dict(maskSha256=hashlib.sha256(plant_mask).hexdigest(),particlesSha256=hashlib.sha256(json.dumps(particles,separators=(',',':')).encode()).hexdigest(),active=r(field+0xe),previousActive=r(field+0x10),
    origin=list(struct.unpack('<2h',u.mem_read(base(97),4))),velocityRect=list(struct.unpack('<4h',u.mem_read(base(97)+4,8))),
    rect=list(struct.unpack('<4h',u.mem_read(helper+0x28,8))))
 initial_plant=plant_state() if options.plant else None
 if options.enterprise:
  rectangles=list(map(list,struct.iter_unpack('<4h',u.mem_read(obj+0x154,18*8))))
  initial_enterprise=dict(shrinking=bool(r(obj+0x5e8)),frameRects=rectangles,random=r(base(130)+0x798)+r(base(130)+0x79a)*65536)
 samples=[];beam_requests=[];previous_effect=False
 segment,offset=(39,0x913) if options.enterprise else (12,0x2ca) if options.plant else (14,0xa3a) if options.cruiser else (13,0xa56) if options.energy else (2,0xab1) if options.red else (7,0x803) if options.tholian else (3,0x7f9) if options.amoeba else (10,0x1db) if options.face else (40,0x18b) if options.encounter=='romulan' else (23,0x18b) if options.encounter=='klingon' else (50,0x6a2) if options.station else (38,0x1f2) if options.balok else (9,0x1dd) if options.planet_killer else (5,0x18c) if options.botany else (28,0x19e)
 for clock in range(0,120001 if options.planet_killer or options.ship or options.balok or options.station or options.face or options.amoeba or options.tholian or options.red or options.energy or options.cruiser or options.plant or options.enterprise else 30001,options.clock_step_ms):
  call(segment,offset,[*ptr(obj)])
  samples.append(dict(time=clock,phase=r(obj+(0x15e if options.face else 0x152)),
      rect=list(struct.unpack('<4h',u.mem_read(obj+0x28,8))),done=bool(r(obj+0x146))))
  if options.enterprise:
   samples[-1].update(imageFrame=enterprise_frame,starfieldDivisor=struct.unpack('<h',u.mem_read(obj+0x148,2))[0],phaseClock=struct.unpack('<I',u.mem_read(base(130)+0x8b4,4))[0],phaseDuration=struct.unpack('<I',u.mem_read(base(130)+0x8b8,4))[0],meltDuration=struct.unpack('<I',u.mem_read(base(130)+0x8bc,4))[0],random=r(base(130)+0x798)+r(base(130)+0x79a)*65536)
  if options.plant:
   samples[-1]['plant']=plant_state();samples[-1]['random']=r(base(130)+0x798)+r(base(130)+0x79a)*65536
   if clock==options.plant_raster_time:raster_requests.append(dict(time=clock,maskPixels=[i for i,value in enumerate(plant_mask) if value],rect=samples[-1]['plant']['rect'],bodyRect=samples[-1]['rect'],flipped=bool(flips)))
  if options.face:samples[-1].pop('rect') #10 paints canvas stamps; no visible Sprite rectangle.
  if options.red:samples[-1]['starfieldDivisor']=r(obj+0x148)
  if options.energy:samples[-1]['imageFrame']=energy_frame
  if options.cruiser:
   samples[-1]['imageFrame']=cruiser_frame;samples[-1]['flipped']=not bool(r(obj+0x1b6))
   samples[-1]['projectiles']=[dict(index=i,rect=list(struct.unpack('<4h',u.mem_read(item['pointer']+0x28,8))),phase=r(item['pointer']+0x7e),done=bool(r(item['pointer']+0x7c)),soundPhase=r(item['pointer']+0x92),frame=projectile_frames.get(item['pointer'],0)) for i,item in enumerate(projectiles)]
  if options.planet_killer or options.cruiser:
   active=bool(r(obj+0x14a))
   if active!=previous_effect:
    position=struct.unpack('<4h',u.mem_read(obj+0x28,8));target=struct.unpack('<2h',u.mem_read(obj+0x14c,4))
    beam_requests.append(dict(time=clock,active=active,target=[position[0]+target[0],position[1]+target[1]]))
    previous_effect=active
  if r(obj+0x146):break
 else:raise RuntimeError('Encounter controller did not finish within its bounded clock budget')
 result=dict(sourceSha256=SOURCE_HASHES['MISSION.AD'],controller=f'{segment}:{offset:04x}',soundController='24:055b/0859',
     seed=options.seed,bounds=bounds,boundsSource='caller-supplied' if options.bounds else '22:1974' if options.nomad else '22:19fb-1a12' if options.energy else '22:1ac4',asynchronousSoundDevice=True,
     clockStepMilliseconds=options.clock_step_ms,durationMilliseconds=clock,
     events=events,samples=samples,qualifications=[
     'Constructor object fields are copied from inspected source; original controller/arithmetic/shuffle/timeline code executes.',
     'Sprite rectangle and middle-coordinate adapters reproduce inspected AD_MOD51 methods; no original Windows APIs execute.',
     'Rendering, master-module beam effects, blinking lights and shared-module random consumption between updates are outside this phase probe.',
     'Sound identity/order and controller timestamps are not guest audiovisual synchronization.'])
 if options.ship:
  result['curveRequests']=curve_requests
  result['trajectory']=list(map(list,struct.iter_unpack('<2h',u.mem_read(obj+0x156,256*4))))
  result['flipped']=[bool(r(obj+0x6e)),bool(r(obj+0x70))]
 if options.balok or options.face:result['rasterRequests']=raster_requests
 if options.face:
  result['starfieldDivisor']=2000
  result['qualifications'].append('Stamp/cue geometry is exact for the supplied call times; complete original master/device callback cadence is not executed.')
 if options.enterprise:
  result['qualifications'][0]='Original39 initializer/bank preparation/path/voice/Done and AD_MOD46 Melt parameter/change/reset arithmetic execute; MakeMeltImage records its raster request, then executes original Reset without Windows APIs or library RNG advancement.'
  result['initialEnterprise']=initial_enterprise;result['trajectory']=list(map(list,struct.iter_unpack('<2h',u.mem_read(obj+0x1e4,256*4))))
  result['meltRequests']=aux_makes;result['finalRandom']=r(base(130)+0x798)+r(base(130)+0x79a)*65536
 if options.plant:
  result['qualifications'][0]='Original12 initializer/voice/Done,35 mask composer and36+49 particle initialization/motion/erasure execute; pixel adapters map source black/white values without native Windows APIs.'
  result['initialPlant']=initial_plant;result['flips']=flips
  if options.plant_raster_time is not None:result['rasterRequests']=raster_requests
  result['finalRandom']=r(base(130)+0x798)+r(base(130)+0x79a)*65536
 if options.cruiser:
  result['qualifications'][0]='Original14 initializer/37 banks/14+52 projectiles/6 motion/24 voice execute; Canvas adapters supply image bounds but no pixels.'
  result['beamRequests']=beam_requests;result['beamTargetRelative']=list(struct.unpack('<2h',u.mem_read(obj+0x14c,4)))
  result['projectileRequests']=projectiles
  result['frameRects']=rectangles;result['flips']=flips;result['finalRandom']=r(base(130)+0x798)+r(base(130)+0x79a)*65536
 if options.energy:
  result['qualifications'][0]='Original13 initializer,37 bank preparation,6 motion and13/24 controllers execute; canvas adapters supply original bounds but no pixels.'
  result['frameRects']=rectangles;result['finalRandom']=r(base(130)+0x798)+r(base(130)+0x79a)*65536
 if options.red:
  result['qualifications'][0]='Original2 initializer,37 bank preparation,6 motion and2/24 controllers execute; canvas adapters supply original bounds but no pixels.'
  result['frameRects']=rectangles;result['flips']=flips;result['finalRandom']=r(base(130)+0x798)+r(base(130)+0x79a)*65536
 if options.tholian:
  result['qualifications'][0]='Original7 initializer,37 banks,6 motion,33 frame selector and7/24 controllers execute; multi-image/Canvas adapters supply original sizes but no pixels.'
  result['frameRects']=rectangles;result['flips']=flips;result['finalRandom']=r(base(130)+0x798)+r(base(130)+0x79a)*65536
 if options.amoeba:
  result['qualifications'][0]='Original3 initializer,37 bank preparation,6 motion and3/24 controllers execute; canvas adapters record original bounds but no pixels.'
  result['frameRects']=rectangles;result['sourceFlip']=bool(flips)
  result['finalRandom']=r(base(130)+0x798)+r(base(130)+0x79a)*65536
 if options.station:
  result['qualifications'][0]='Original50 initializer,37 image-bank preparation and50 controller execute; raster adapters supply original bounds but no pixels.'
  result['path']=list(map(list,struct.iter_unpack('<2h',u.mem_read(obj+0x154,256*4))));result['frameRects']=rectangles
 if options.planet_killer:
  result['beamTargetRelative']=list(struct.unpack('<2h',u.mem_read(obj+0x14c,4)));result['beamRequests']=beam_requests
else:
 if not options.no_sound_device:w(obj+0x3e,1)
 offset,count=(0x28,4) if options.camera=='kirk' else (0x60,5)
 call(47,0x99,[*ptr(pool),offset,sel(93),offset+count*2,sel(93),count])
 events=[];call(26,0x81b,[*ptr(obj),*ptr(pool),int(options.forced_return)])
 def d(p):return r(p)+r(p+2)*65536
 count=r(obj+0x36)
 result=dict(sourceSha256=SOURCE_HASHES['MISSION.AD'],controller='26:081b',poolController='47:0099/0129',
  seed=options.seed,camera=options.camera,forcedReturn=options.forced_return,soundDevice=not options.no_sound_device,
  cues=[event['cue'] for event in events],initialCueTimesMilliseconds=[d(obj+0x1c+i*4) for i in range(count)],
  initialDurationMilliseconds=d(obj+8),
  seedAfter=r(base(130)+0x798)+r(base(130)+0x79a)*65536,
  qualifications=['Only original scheduler initialization/arithmetic/shuffling execute.',
  'Timer, sound allocation/loading and length queries are trapped; no host audio plays.',
  'Injected lengths are floor(original PCM sample count*1000/sample rate), as XSound.GetSoundLength computes.',
  'Pose/speech waits can subsequently shift cue times and extend the duration.',
  'Seed applies at pool initialization, not whole-module startup; it does not promise a particular native random scene.'])
options.output.parent.mkdir(parents=True,exist_ok=True)
options.output.write_text(json.dumps(result,indent=2)+'\n');print(options.output)
