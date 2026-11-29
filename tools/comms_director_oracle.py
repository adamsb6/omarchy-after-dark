#!/usr/bin/env python3
"""Execute original COMMS3 chooser, constructor and restart-latch code.

--director-mode selection: exhaustive style/message selection.
--director-mode bootstrap: actual constructor/Blank/frames with declared8-bit
monitor, resource-palette, font-stencil and successful heap/audio contracts.
--director-mode restart: original master with supplied thread results.
No Windows/host API is exposed; native palette/GDI, memory pressure and AV
cadence are outside this oracle's control-flow/RNG qualification.
"""
import argparse
import sys
extra_parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False,
 epilog='Shared arguments: SOURCE --output PATH --seed TIMER --ticks N --step MS --width W --height H --message CUSTOM.')
extra_parser.add_argument('--director-mode',choices=['selection','bootstrap','restart'],default='selection')
extra_parser.add_argument('--style-control',type=int,choices=range(7),default=0)
extra_parser.add_argument('--message-control',type=int,choices=range(10),default=0)
extra,remaining=extra_parser.parse_known_args();sys.argv=[sys.argv[0],*remaining]
from comms_beam_contracts import *

def call(si,off,args):
 p.u.reg_write(p.UC_X86_REG_SI,0x1234);p.u.reg_write(p.UC_X86_REG_DI,0x5678)
 addr=mapped.get(si,p.base(si));p.u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(args)),0,0xf000,*args));p.u.reg_write(p.UC_X86_REG_SP,0xff00);p.u.reg_write(p.UC_X86_REG_BP,0);p.u.reg_write(p.UC_X86_REG_CS,addr//16);p.u.reg_write(p.UC_X86_REG_IP,off)
 p.u.emu_start(addr+off,0xfffff,count=10000000,timeout=20000000)
 if p.u.reg_read(p.UC_X86_REG_CS)!=0xf000:raise RuntimeError(('Bounded original call',si,hex(off),p.clock,list(p.history)))
 if(p.u.reg_read(p.UC_X86_REG_SI),p.u.reg_read(p.UC_X86_REG_DI))!=(0x1234,0x5678):raise RuntimeError(('Source callee-save ABI',si,hex(off)))
 return p.u.reg_read(p.UC_X86_REG_AX)+16*p.u.reg_read(p.UC_X86_REG_DX)

def wordlist(address,n):return list(struct.unpack('<'+'h'*n,p.u.mem_read(address,2*n)))
def far(address):return p.lin(struct.unpack('<2H',p.u.mem_read(address,4)))
def dword(address):return struct.unpack('<I',p.u.mem_read(address,4))[0]

if extra.director_mode=='selection':
 selected=[];obj=p.alloc(0x236)
 p.traps[p.base(3)+0x8f8]='director-style'
 def selection(ar):
  if ar[2]:selected.append(ar[2]);p.ret()
 p.trap_handlers['director-style']=selection
 styles=[]
 for seed in range(4096):
  p.u.mem_write(p.ds+0x5fe,struct.pack('<I',seed));selected.clear();call(3,0x8f8,[*p.ptr(obj),0])
  if len(selected)!=1:raise RuntimeError('Unknown weighted chooser result')
  styles.append(dict(seed=seed,style=selected[0],after=struct.unpack('<I',p.u.mem_read(p.ds+0x5fe,4))[0]))
 # Message extraction runs only original constructor37b..466. The actual
 # preferences read is an explicit bounded input; imported strings stay exact.
 p.traps[p.base(3)+0x467]='director-message-done'
 p.traps[p.base(4)]='director-control'
 control=0
 p.trap_handlers['director-control']=lambda ar:p.ret(control)if ar[0]==2 else (_ for _ in()).throw(RuntimeError(('Unexpected control',ar[0])))
 p.trap_handlers['director-message-done']=lambda ar:p.u.emu_stop()
 if p.options.beam_hooks=='block':
  #467 is inside the basic block following the indexed-string call. A
  # narrow instruction hook stops before the unrelated canvas constructor.
  p.u.hook_add(p.UC_HOOK_CODE,p.hook,begin=p.base(3)+0x467,end=p.base(3)+0x467)
 def profile(ar):
  data=p.options.message.encode('cp1252','replace').split(b'\0',1)[0][:ar[2]-1];p.u.mem_write(p.lin(ar,3),data+b'\0');p.ret(len(data),cleanup=22)
 p.trap_handlers[str(('ordinal','KERNEL',128))]=profile
 messages=[]
 for control in range(10):
  for seed in range(100):
   p.u.mem_write(obj+0x36,b'\0'*512);p.u.mem_write(p.ds+0x5fe,struct.pack('<I',seed));bp=0xfe00;p.u.mem_write(0xe0000+bp+6,struct.pack('<2H',*p.ptr(obj)))
   p.u.reg_write(p.UC_X86_REG_SP,bp-0x34);p.u.reg_write(p.UC_X86_REG_BP,bp);p.u.reg_write(p.UC_X86_REG_CS,p.sel(3));p.u.reg_write(p.UC_X86_REG_IP,0x37b)
   p.u.emu_start(p.base(3)+0x37b,0xfffff,count=100000,timeout=1000000)
   if p.u.reg_read(p.UC_X86_REG_CS)!=p.sel(3)or p.u.reg_read(p.UC_X86_REG_IP)!=0x467 or p.u.reg_read(p.UC_X86_REG_SP)!=bp-0x34:raise RuntimeError('Source message ABI/bound')
   text=bytes(p.u.mem_read(obj+0x36,512)).split(b'\0',1)[0].decode('cp1252')
   messages.append(dict(control=control,seed=seed,text=text,after=struct.unpack('<I',p.u.mem_read(p.ds+0x5fe,4))[0]))
 write(dict(custom=p.options.message,styles=styles,messages=messages))
 raise SystemExit
settings={1:extra.style_control,2:extra.message_control}
resolved_message=None
def indexed_string(ar):
 global resolved_message
 if ar[0]==1701:resolved_message=ar[1]
 value=p.manifest['strings'][str(ar[0])][ar[1]-1].encode('cp1252')[:ar[4]-1]
 p.u.mem_write(p.lin(ar,2),value+b'\0');p.ret(len(value))
p.trap_handlers['_GetIndexedString']=indexed_string
p.traps[p.base(4)]='director-control'
p.trap_handlers['director-control']=lambda ar:p.ret(settings[ar[0]])
p.trap_handlers['@PortableModule@0$bctr$qv']=lambda ar:p.ret(p.farvalue(p.lin(ar)or p.alloc(0x236)))
p.trap_handlers['@PortableModule@0WantPalette$qv']=lambda ar:p.ret()
p.trap_handlers['@PortableModule@0DoBlankScreen$qv']=lambda ar:p.ret()
p.trap_handlers['@PortableModule@0GetDeepestMonitor$qv']=lambda ar:p.ret(1)
p.trap_handlers['@PortableModule@0GetMonitorInfo$qsn5XRectns']=lambda ar:(p.u.mem_write(p.lin(ar,1),struct.pack('<4h',0,0,p.options.width,p.options.height)),p.ww(p.lin(ar,3),8),p.ret())
p.trap_handlers['@PortableModule@0GetScreenCanvas$qs']=lambda ar:p.ret(p.farvalue(p.canvas))
p.trap_handlers['@PortableModule@0WantGetPixel$qn7XCanvas']=lambda ar:p.ret()
p.trap_handlers['canvas-36']=lambda ar:p.ret()
p.trap_handlers['@WinOffScreenCanvas@0CalcMemoryNeeded$qnx5XRects']=lambda ar:p.ret(1024)
def art_bounds(ar):
 rid=str(ar[2]+ar[3]);f=p.manifest['fonts'].get(rid)
 b=p.manifest['bitmaps'][f['bitmap']if f else rid];height=f['sourceHeight']if f else b['h']
 p.u.mem_write(p.lin(ar,4),struct.pack('<4h',0,0,b['w'],height));p.ret()
p.trap_handlers['@XArtDatabase@0GetBounds$qssn5XRect']=art_bounds
for name,address in p.vars.items():
 if 'theirSoundDatabase'in name:
  ob=p.lin(struct.unpack('<2H',p.u.mem_read(address,4)));v=p.lin(struct.unpack('<2H',p.u.mem_read(ob,4)));p.u.mem_write(v+16,struct.pack('<2H',*p.trap('director-sound-budget')))
p.trap_handlers['director-sound-budget']=lambda ar:p.ret(512)
p.trap_handlers['@XHeap@0$bctr$qv']=lambda ar:p.ret(p.farvalue(p.lin(ar)or p.alloc(128)))
p.trap_handlers['@XHeap@0IXHeap$ql']=lambda ar:p.ret()
p.trap_handlers['@XHeap@0UseHeap$qv']=lambda ar:p.ret()
def sound_device(ar):
 ob=p.lin(ar)or p.alloc(64);p.u.mem_write(ob,struct.pack('<2H',*p.ptr(p.vt)));p.ret(p.farvalue(ob))
p.trap_handlers['@XSoundDevice@0$bctr$qv']=sound_device
p.trap_handlers['@XSoundDevice@0Open$qv']=lambda ar:p.ret(1)
def load_palette(ar):
 name=string(p.lin(ar,2));bank={'Palette256':'3','Sub16':'4','Hort16':'1'}[name];ob=p.lin(ar);entries=p.manifest['palettes'][bank];p.ww(ob+8,len(entries))
 for i,rgb in enumerate(entries):p.u.mem_write(ob+10+6*i,struct.pack('<3H',*[v*257 for v in rgb]))
 p.ret()
p.trap_handlers['@XPalette@0LoadByName$qnxzc']=load_palette
p.trap_handlers['@XObject@0$bdtr$qv']=lambda ar:p.ret()
p.trap_handlers['@XObject@0$bdele$qnv']=lambda ar:p.ret()
p.trap_handlers['@XHeap@0RestoreHeap$qv']=lambda ar:p.ret()

def profile(ar):
 global resolved_message
 resolved_message=9
 data=p.options.message.encode('cp1252','replace').split(b'\0',1)[0][:ar[2]-1];p.u.mem_write(p.lin(ar,3),data+b'\0');p.ret(len(data),cleanup=22)
p.trap_handlers[str(('ordinal','KERNEL',128))]=profile
p.trap_handlers['@XSoundDevice@0AsynchCapable$qv']=lambda ar:p.ret(1)


if extra.director_mode=='restart':
 obj=p.alloc(0x236);thread=p.alloc(4);v=p.alloc(64)
 p.u.mem_write(thread,struct.pack('<2H',*p.ptr(v)))
 for off,name in [(12,'master-time'),(16,'master-empty'),(44,'master-draw'),(48,'master-idle')]:
  p.u.mem_write(v+off,struct.pack('<2H',*p.trap(name)))
 result=1;idle=3000;events=[]
 p.trap_handlers['master-time']=lambda ar:(events.append(['time',result]),p.ret(result))
 p.trap_handlers['master-draw']=lambda ar:(events.append(['draw',ar[2]]),p.ret())
 p.trap_handlers['master-empty']=lambda ar:(events.append(['empty']),p.ret())
 p.trap_handlers['master-idle']=lambda ar:(events.append(['idle',idle]),p.ret(idle))
 p.trap_handlers['@PortableModule@0WantRestart$qv']=lambda ar:(events.append(['restart']),p.ret())
 cases=[]
 for idle in [0,3000,4000,9000]:
  for origin in [0,0x12345678,0xfffffff0]:
   p.u.mem_write(obj,bytes(0x236));p.u.mem_write(obj+0x20,struct.pack('<4H',*p.ptr(thread),*p.ptr(thread)));frames=[]
   timeline=[(0,1),(1,2),(2,0),(3,1),(idle+2,2),(idle+3,0),(idle+4,1)]
   for delta,result in timeline:
    p.clock=(origin+delta)&0xffffffff;events=[];call(3,0xe2f,list(p.ptr(obj)))
    frames.append(dict(now=p.clock,threadState=result,latched=p.rw(obj+0x2a),latchedAt=dword(obj+0x2c),events=events))
   cases.append(dict(idle=idle,origin=origin,frames=frames))
 write(dict(cases=cases));raise SystemExit

chosen=[];last_thread_state=None

def observe(address):
 global last_thread_state
 if address==p.base(3)+0xe57:last_thread_state=p.u.reg_read(p.UC_X86_REG_AX)
 if address==p.base(3)+0x8f8:
  ar=p.args(3)
  if ar[2]:chosen.append(ar[2])
p.observer=observe
p.clock=p.options.seed
obj=call(3,0,[0,0]);call(3,0xda0,list(p.ptr(obj)))
message=bytes(p.u.mem_read(obj+0x36,512)).split(b'\0',1)[0].decode('cp1252')
thread=far(obj+0x24);canvas_names={p.canvas:'screen'}

def actor(address):
 return dict(image=wordlist(address+0x14,4),mask=wordlist(address+0x20,4),
             rect=wordlist(address+(0x30 if p.rw(address+0x48)else 0x28),4))

def snapshot():
 state=dict(main=p.rw(thread+4),char=p.rw(thread+0x1c),point=wordlist(thread+0x18,2));style=chosen[-1]
 if style==4:
  state.update(phase=p.rw(thread+0x5e),direction=p.rw(thread+0x52),gag=p.rw(thread+0x94),gagStarted=p.rw(thread+0x96),
   hortaFrame=p.rw(thread+0x60),redshirtFrame=p.rw(thread+0x62),horta=actor(far(thread+0x8c)),redshirt=actor(far(thread+0x90)),
   clocks=[dword(thread+off)for off in[0x68,0x6c,0x70,0x74,0x80,0x84]])
 elif style>4:state.update(phase=p.rw(thread+0x6e),clocks=[dword(thread+off)for off in[0x70,0x74,0x78]])
 else:state.update(clocks=[dword(thread+off)for off in[0x56,0x5a,0x5e,0x62]],headerPhase=p.rw(thread+0xb8))
 return dict(state=state,latched=p.rw(obj+0x2a),latchedAt=dword(obj+0x2c),rng=dword(p.ds+0x5fe))

def commands(source):
 result=[]
 for event in source:
  if event['kind']in['text-init','slow-init','sprite-init','sprite-add','screen-background','palette','pixel']:continue
  event={key:value for key,value in event.items()if key not in['object','rectAddress','args']}
  for key in['canvas','target','source']:
   if key in event:
    address=event[key]
    if address not in canvas_names:canvas_names[address]='canvas'+str(len(canvas_names))
    event[key]=canvas_names[address]
  result.append(event)
 return result

initial=snapshot();initial_commands=commands(p.events);p.events.clear();frames=[]
p.trap_handlers['@PortableModule@0WantRestart$qv']=lambda ar:(p.events.append(dict(kind='restart')),p.ret())
for tick in range(min(p.options.ticks,1000)):
 p.clock=(p.options.seed+tick*p.options.step)&0xffffffff;call(3,0xe2f,list(p.ptr(obj)))
 frames.append(dict(now=p.clock,threadState=last_thread_state,**snapshot(),commands=commands(p.events),
                    palettes=len(palettes(p.events)),paletteSHA256=digest(palettes(p.events))))
 p.events=[]
call(7,0xc4,list(p.ptr(thread)))
idle=p.u.reg_read(p.UC_X86_REG_AX)|(p.u.reg_read(p.UC_X86_REG_DX)<<16)
write(dict(seedTick=p.options.seed,size=[p.options.width,p.options.height],step=p.options.step,styleControl=extra.style_control,idleMilliseconds=idle,
 messageControl=extra.message_control,resolvedMessageControl=resolved_message,legacyChoice=p.rw(obj+0x34),custom=p.options.message,style=chosen[-1],message=message,initial=initial,
 bounds=wordlist(p.ds+0x9d6,4),initialCommands=initial_commands,frames=frames))
