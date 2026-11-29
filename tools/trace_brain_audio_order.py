#!/usr/bin/env python3
"""Execute original Brain Cells ambient/arrival call order in private memory.

Usage: SCRIPT ORIGINAL_DIRECTORY OUTPUT.json. Optional dependency: Unicorn.
Inputs are SHA-256 pinned. A manually preset cell reaches its last travel
command in the same frame that ambient audio is due. Original DrawFrame and
CellSprite.Time execute; drawing, rectangle computation, background validation,
WAV lengths, fixed RNG words and sound playback are explicit in-memory contracts.
Unknown calls, interrupts, escaped/data code and execution bounds abort. This
qualifies call order rather than natural RNG seeds, pixels or native AV clocks.
"""
import sys,json,struct,hashlib
from pathlib import Path
from ne16 import NE
from admission import sound_lengths
from unicorn import *
from unicorn.x86_const import *
root=Path(sys.argv[1]);m=NE(root/'BRAINCEL.AD');a=NE(root/'AD_MOD.DLL')
HASHES={'BRAINCEL.AD':'010ed3eab534fc10b05190e163fd4aad88acd5aa3c9bdfb3b288958e851501d8','AD_MOD.DLL':'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306','ST_SND.DLL':'127044f4e7c86ed7b6a024061f80bbd7b153235ded34465ba6b46b095908cd17'}
for name,expected in HASHES.items():
 if hashlib.sha256((root/name).read_bytes()).hexdigest()!=expected:raise ValueError('Unqualified original '+name)
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000)
base=lambda s:s*0x10000
ptr=lambda p:(p&15,p>>4)
lin=lambda ar,i=0:ar[i]+16*ar[i+1]
traps={};names={};events=[];clock=1000;stop_prefix=False;randwords=iter([0,123,1,456]);lengths=sound_lengths(root/'ST_SND.DLL')['milliseconds']
def trap(n):
 if n not in names:names[n]=0x100+8*len(names);traps[0xf0000+names[n]]=n
 return names[n],0xf000
for s,segment in enumerate(m.segs,1):u.mem_write(base(s),segment['data'])
for si,s in enumerate(m.segs,1):
 if not s['flags']&0x100:continue
 rb=s['offset']+s['size']
 for k in range(m.u16(rb)):
  width,kind,off,x,y=struct.unpack_from('<BB3H',m.b,rb+2+8*k);target=m.relocs[si-1][off]
  if target[0]=='internal':dest=(target[2],base(target[1])//16)
  elif target[0]=='entry':d=m.entries[target[1]];dest=(d[1],base(d[0])//16)
  elif target[0]=='ordinal':dest=trap(a.names.get(target[2],str(target))if target[1]=='AD_MOD'else str(target))
  elif target[0]=='osfixup':continue
  else:raise ValueError(target)
  at=off;seen=set()
  while at!=65535:
   if at in seen:raise ValueError('reloccycle')
   seen.add(at)
   if width==2:u.mem_write(base(si)+at,struct.pack('<H',dest[1]))
   elif width==3:u.mem_write(base(si)+at,struct.pack('<HH',*dest))
   elif width==5:u.mem_write(base(si)+at,struct.pack('<H',dest[0]))
   else:raise ValueError(width)
   if kind&4:break
   at=struct.unpack_from('<H',s['data'],at)[0]
def w(p,v):u.mem_write(p,struct.pack('<H',v&65535))
def rw(p):return struct.unpack('<H',u.mem_read(p,2))[0]
def arg(n=16):return struct.unpack('<'+'H'*n,u.mem_read(0xe0000+u.reg_read(UC_X86_REG_SP)+4,n*2))
def ret(v=0,cleanup=0):
 sp=u.reg_read(UC_X86_REG_SP);ip,cs=struct.unpack('<HH',u.mem_read(0xe0000+sp,4));u.reg_write(UC_X86_REG_SP,sp+4+cleanup);u.reg_write(UC_X86_REG_AX,v&65535);u.reg_write(UC_X86_REG_DX,v>>16);u.reg_write(UC_X86_REG_CS,cs);u.reg_write(UC_X86_REG_IP,ip)
def far(p):return(p&15)|((p>>4)<<16)
obj=0xb0000;cell=0xb0400;array=0xb0300;canvas=0xb0600;vt=0xb0700;commands=0xb0800;color=0xb0900
sounds={0xb0100:1800,0xb0120:1801,0xb0140:1802,0xb0160:1902,0xb0180:1803}
u.mem_write(obj+0xc,b''.join(struct.pack('<HH',*ptr(p))for p in[0xb0100,0xb0120,0xb0140,0xb0160]));w(obj+0x1c,-1);w(obj+0x22,1);w(obj+0x24,1);w(obj+0x3e,-1)
u.mem_write(0x80002,struct.pack('<HH',*ptr(0xb0200)));u.mem_write(0x90004,struct.pack('<HH',*ptr(array)));u.mem_write(array,struct.pack('<HH',*ptr(cell)));w(0x900e0,1);w(0x900ea,1);u.mem_write(0x900ee,struct.pack('<HH',*ptr(0xb0180)))
u.mem_write(0xa0054,struct.pack('<HH',*ptr(canvas)));u.mem_write(canvas,struct.pack('<HH',*ptr(vt)));u.mem_write(0xa0734,struct.pack('<4h',0,0,640,480))
for slot in range(0,256,4):u.mem_write(vt+slot,struct.pack('<HH',*trap('canvas-'+str(slot))))
u.mem_write(cell,struct.pack('<HH',*ptr(vt)));w(cell+0x6e,1);w(cell+0xe8,1);u.mem_write(cell+0xe4,struct.pack('<HH',*ptr(commands)));u.mem_write(commands,struct.pack('<6h',3,300,200,3,300,200))
traps[base(1)+0x1305]='random';traps[base(4)+0x2377]='rect';traps[base(4)+0x4916]='draw-state'
def hook(_u,address,size,_):
 if address==0xf0000 or(stop_prefix and address==0x313f6):u.emu_stop();return
 n=traps.get(address)
 if n is None:
  if not any(not s['flags']&1 and base(i)<=address<base(i)+len(s['data'])for i,s in enumerate(m.segs,1)):raise RuntimeError(('Bad code',hex(address)))
  return
 ar=arg()
 if n=='random':v=next(randwords);events.append(['random',v]);ret(v)
 elif 'GetMilliseconds'in n or 'GetTicks'in n:ret(clock)
 elif 'AsynchCapable'in n:ret(1)
 elif 'GetSoundLength'in n:ret(lengths[str(sounds[lin(ar)])])
 elif 'XSoundDevice@0Play'in n:events.append(['cue',sounds[lin(ar,2)]]);ret(1)
 elif 'GetControlValue'in n:ret(0 if ar[0]==0 else 100)
 elif n=="('ordinal', 'USER', 106)":ret(0,2)
 elif n in ['canvas-68','canvas-72','canvas-24','canvas-4','draw-state','@Background@0Validate$qv']:ret()
 elif 'GetPenColor'in n:ret(far(color))
 elif n=='rect':u.mem_write(lin(ar,2),struct.pack('<4h',0,0,85,81));ret()
 else:raise RuntimeError((n,ar[:8],hex(address)))
u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *args:(_ for _ in ()).throw(RuntimeError('Forbidden interrupt')))
initial=bytes(u.mem_read(0,0x100000))
def run_case(inputs):
 global clock,events,randwords,stop_prefix
 u.mem_write(0,initial);clock=inputs.get('now',1000);events=[];randwords=iter(inputs.get('random',[0,123]));stop_prefix=inputs.get('purgeAtEntry',False)
 w(obj+0x1c,inputs.get('previous',-1));w(obj+0x3e,0 if stop_prefix else -1)
 u.mem_write(0x80006,struct.pack('<I',inputs.get('deadline',0)));u.mem_write(cell+0xea,struct.pack('<I',inputs.get('cellDeadline',0)))
 w(cell+0xe8,inputs.get('commandIndex',1));x,y=inputs.get('point',[300,200]);u.mem_write(commands,struct.pack('<9h',*([3,x,y]*3)))
 for reg in [UC_X86_REG_AX,UC_X86_REG_BX,UC_X86_REG_CX,UC_X86_REG_DX,UC_X86_REG_SI,UC_X86_REG_DI,UC_X86_REG_BP]:u.reg_write(reg,0)
 u.reg_write(UC_X86_REG_CS,0x3000);u.reg_write(UC_X86_REG_IP,0x127c);u.reg_write(UC_X86_REG_DS,0xa000);u.reg_write(UC_X86_REG_SS,0xe000);u.reg_write(UC_X86_REG_SP,0xff00);u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,*ptr(obj)))
 u.emu_start(0x3127c,0xfffff,count=100000,timeout=1000000)
 expected=(u.reg_read(UC_X86_REG_CS),u.reg_read(UC_X86_REG_IP))
 if expected!=((0x3000,0x13f6)if stop_prefix else(0xf000,0)):raise RuntimeError('Original Brain frame did not reach its declared boundary')
 return dict(input=inputs,events=events,nextSound=struct.unpack('<I',u.mem_read(0x80006,4))[0],lastAmbient=rw(obj+0x1c),stoppedAt='3:13f6'if stop_prefix else'return')


if __name__=='__main__':
 cases=[run_case(inputs)for inputs in [{},{'previous':0,'random':[0,1,123]},{'deadline':1000,'random':[]},{'cellDeadline':1001},{'point':[0,200]},{'commandIndex':2},{'purgeAtEntry':True,'random':[]}]]
 result=dict(sourceSha256=hashlib.sha256(m.b).hexdigest(),sharedSha256=hashlib.sha256(a.b).hexdigest(),soundSha256=hashlib.sha256((root/'ST_SND.DLL').read_bytes()).hexdigest(),
  qualification='Original whole DrawFrame with manually preset one-cell arrival state; fixed random words, original WAV lengths, asynchronous-capable sound and explicit drawing/rectangle/background contracts. Purge-at-entry case stops at13f6 before cell updates. No graphics, original OS/audio callbacks, recordings or binary bytes are exported.',cases=cases)
 Path(sys.argv[2]).write_text(json.dumps(result,separators=(',',':'))+'\n');print(len(cases),'original Brain audio-order scenarios')
