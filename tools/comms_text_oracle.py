#!/usr/bin/env python3
"""Execute original Communications text and Horta actor controllers.

Usage: SCRIPT ORIGINAL_DIRECTORY --output FIXTURE.json --style STYLE.
See comms_canvas_oracle.py for the bounded memory/canvas/audio contracts.
Actual AD_MOD36/39/41 line-breaking and slow-text code, original Sprite51,
DList49 and Background47/50 constructors execute. The background Validate
contract executes COMMS8 DrawToBackground to copy/clear a pending glyph, but
opaque dirty-region objects do not rasterize. Caller clock is an explicit
input; no claim is made about native CPU callback cadence or AV sync.
Output contains decoded commands and controller values, never original
executable bytes, image/audio assets or native captures.
"""
from pathlib import Path
import sys,struct,json
import comms_canvas_oracle as p
mapped={36:0x1000,39:0x2000,41:0x3000,63:0x4000,1:0x6000,42:0xa000,51:0x50000,62:0x52000,49:0x53000,47:0x54000,50:0x56000}
for si,addr in mapped.items():
 segment=p.a.segs[si-1]
 if not segment['flags']&1:p.allowed_code_ranges.append((addr,addr+len(segment['data'])))
 p.u.mem_write(addr,segment['data'])
exports={entry:name for ordinal,name in p.a.names.items() if (entry:=p.a.entries.get(ordinal))}
for si,addr in mapped.items():
 s=p.a.segs[si-1]
 if not s['flags']&0x100:continue
 rb=s['offset']+s['size']
 for k in range(p.a.u16(rb)):
  w,kind,off,x,y=struct.unpack_from('<BB3H',p.a.b,rb+2+8*k);t=p.a.relocs[si-1][off]
  if t[0]=='internal':d=(t[2],mapped[t[1]]//16)if t[1]in mapped else p.trap(exports.get((t[1],t[2]),'lib:'+str(t[1])+':'+str(t[2])))
  elif t[0]=='entry':
   e=p.a.entries[t[1]];d=(e[1],mapped[e[0]]//16)if e[0]in mapped else p.trap('lib:'+str(e[0])+':'+str(e[1]))
  elif t[0]=='ordinal':d=p.trap(str(t))
  elif t[0]=='osfixup':continue
  else:raise RuntimeError(t)
  at=off;seen=set()
  while at!=65535:
   if at in seen:raise RuntimeError('cyclelib')
   seen.add(at)
   if w==2:p.u.mem_write(addr+at,struct.pack('<H',d[1]))
   elif w==3:p.u.mem_write(addr+at,struct.pack('<HH',*d))
   elif w==5:p.u.mem_write(addr+at,struct.pack('<H',d[0]))
   else:raise RuntimeError(w)
   if kind&4:break
   at=struct.unpack_from('<H',s['data'],at)[0]
arrays={};threadStates={};states={};fid='101'
def string(addr):
 data=bytes(p.u.mem_read(addr,4096));end=data.find(b'\0')
 if end<0:raise RuntimeError('stringbound')
 return data[:end].decode('cp1252')
def fontwidth(text):
 f=p.manifest['fonts'][p.fontmap.get(p.fontCurrent,fid)];b=p.manifest['bitmaps'][f['bitmap']];total=0
 for c in text:
  i=ord(c)-33;total+=(f['offsets'][i+1]if i+1<len(f['offsets'])else b['w'])-f['offsets'][i] if 0<=i<len(f['offsets'])else f['space']
 return total

def newarray():
 obj=p.alloc(32);v=p.alloc(32);buffer=p.alloc(8192);p.u.mem_write(obj,struct.pack('<HH',*p.ptr(v)));arrays[obj]=buffer
 for slot in range(0,32,4):p.u.mem_write(v+slot,struct.pack('<HH',*p.trap('array-'+str(slot))))
 return obj

def baseinit(ar):
 obj=p.lin(ar)or p.alloc(128);p.u.mem_write(obj,bytes(128));arr=newarray();gs=p.alloc(64);p.u.mem_write(gs,struct.pack('<HH',*p.ptr(p.vt)));p.u.mem_write(obj+0x1e,struct.pack('<HH',*p.ptr(arr)));p.u.mem_write(obj+6,struct.pack('<HH',*p.ptr(p.canvas)));p.u.mem_write(obj+0xa,struct.pack('<HH',*p.ptr(gs)));p.u.mem_write(obj+0x22,struct.pack('<HH',*p.ptr(arrays[arr])));p.ww(obj+4,2);p.ret(p.farvalue(obj))
for slot in range(0,32,4):p.trap_handlers['array-'+str(slot)]=lambda ar,slot=slot:p.ret(p.farvalue(arrays[p.lin(ar)])if slot==16 else 0)
p.trap_handlers['lib:41:0']=baseinit
p.trap_handlers['lib:37:123']=lambda ar:p.ret(p.farvalue(p.alloc(ar[0])))
p.trap_handlers['lib:37:0']=lambda ar:p.ret(p.farvalue(p.lin(ar)))
p.trap_handlers['lib:1:3721']=lambda ar:(p.u.mem_write(p.lin(ar,2),bytes(p.u.mem_read(p.lin(ar),p.u.reg_read(p.UC_X86_REG_CX)))),p.ret(cleanup=8))
p.trap_handlers['lib:1:8930']=lambda ar:p.ret(len(string(p.lin(ar))))
p.trap_handlers['lib:1:8886']=lambda ar:(p.u.mem_write(p.lin(ar),string(p.lin(ar,2)).encode('cp1252')+b'\0'),p.ret())
p.trap_handlers['lib:20:1467']=lambda ar:p.ret()


def apply(ar):
 p.fontCurrent,p.colour=states.get(p.lin(ar,2),(p.fontCurrent,p.colour));p.ret()
p.trap_handlers['lib:17:1392']=apply
black=p.alloc(6);p.trap_handlers['lib:17:3376']=lambda ar:p.ret(p.farvalue(black))
p.trap_handlers['lib:40:0']=lambda ar:p.ret(p.clock)
p.trap_handlers['canvas-140']=lambda ar:(p.u.mem_write(p.lin(ar,2),struct.pack('<4H',*[p.manifest['fonts'][p.fontmap.get(p.fontCurrent,fid)][v]for v in['ascent','descent','maxWidth']]+[1])),p.ret())
p.trap_handlers['canvas-132']=lambda ar:p.ret(fontwidth(bytes(p.u.mem_read(p.lin(ar,2),ar[4]+ar[5]*65536)).decode('cp1252')))
p.trap_handlers['lib:41:532']=lambda ar:p.ret()
def gs_copy(ar):
 states[p.lin(ar)]=states.get(p.lin(ar,2),(p.fontCurrent,p.colour));p.ret()
p.trap_handlers['canvas-8']=gs_copy
stack=[]
def save(ar):stack.append((p.fontCurrent,p.colour));p.ret()
def restore(ar):p.fontCurrent,p.colour=stack.pop();p.ret()
p.trap_handlers['lib:31:793']=save;p.trap_handlers['lib:31:887']=restore
p.trap_handlers['@XCanvas@0GSave$qv']=save;p.trap_handlers['@XCanvas@0GRestore$qv']=restore
for si,off in[(41,0),(1,3721),(1,8886),(1,8930),(41,532)]:p.traps[mapped[si]+off]='lib:'+str(si)+':'+str(off)
# Redirect imported shared methods to their actual original library code.
def redirect(seg,off):
 def handler(ar):p.u.reg_write(p.UC_X86_REG_CS,mapped[seg]//16);p.u.reg_write(p.UC_X86_REG_IP,off)
 return handler
for ordinal,name in p.a.names.items():
 e=p.a.entries.get(ordinal)
 if e and e[0]in[36,39,41,51,47,50]:p.trap_handlers[name]=redirect(*e)

def call(si,off,args):
 if si not in mapped:return p.call(si,off,args)
 p.u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(args)),0,0xf000,*args));p.u.reg_write(p.UC_X86_REG_SP,0xff00);p.u.reg_write(p.UC_X86_REG_BP,0);p.u.reg_write(p.UC_X86_REG_CS,mapped[si]//16);p.u.reg_write(p.UC_X86_REG_IP,off)
 p.u.emu_start(mapped[si]+off,0xfffff,count=1000000,timeout=1000000)
 if p.u.reg_read(p.UC_X86_REG_CS)!=0xf000:raise RuntimeError('bound')
 return p.u.reg_read(p.UC_X86_REG_AX)+16*p.u.reg_read(p.UC_X86_REG_DX)

p.trap_handlers['lib:47:1399']=lambda ar:p.ret()
p.trap_handlers['@Background@0Validate$qv']=lambda ar:p.ret()
for ordinal,name in p.a.names.items():
 e=p.a.entries.get(ordinal);key='lib:'+str(e[0])+':'+str(e[1]) if e else''
 if key in p.trap_handlers:p.trap_handlers[name]=p.trap_handlers[key]
for ordinal,name in p.a.names.items():
 if name.startswith('_') and any(key in name for key in ['XRect','XPoint','XRGBColor']):
  e=p.a.entries[ordinal]
  if e[0]in mapped:p.trap_handlers[name]=redirect(*e)
regionvt=p.alloc(128)
for slot in range(0,128,4):
 name='opaque-region-'+str(slot);p.u.mem_write(regionvt+slot,struct.pack('<HH',*p.trap(name)));p.trap_handlers[name]=lambda ar:p.ret()
def region(ar):
 ob=p.lin(ar)or p.alloc(128);p.u.mem_write(ob,struct.pack('<HH',*p.ptr(regionvt)));p.ret(p.farvalue(ob))
p.trap_handlers['lib:29:0']=region
p.trap_handlers['@XRegion@0$bctr$qv']=region

horta=p.options.style=='horta22'
klingon=p.options.style=='klingon30'
segment=5 if horta else 6
font='104' if horta else '101' if p.options.style=='subspace10' else '103'
obj=call(segment,0,[0,0])
rect=p.alloc(8)
p.u.mem_write(rect,struct.pack('<4h',0,0,p.options.width,p.options.height))
text=p.alloc(4096)
p.u.mem_write(text,p.options.message.encode('cp1252')+b'\0')
if horta:call(5,0x481,[*p.ptr(obj),100,0,6,*p.ptr(p.canvas),4])
else:call(6,0x2c9,[*p.ptr(obj),*p.ptr(p.canvas),*p.ptr(rect),int(font)-100,*p.ptr(text),int(klingon)])

def words(address,count):return list(struct.unpack('<'+'h'*count,p.u.mem_read(address,2*count)))
def dword(address):return struct.unpack('<I',p.u.mem_read(address,4))[0]
def farptr(address):return p.lin(struct.unpack('<2H',p.u.mem_read(address,4)))
def actor(address):
 # Sprite51:0427..0464 returns the pending rect while MoveSpriteTo's
 # dirty flag is set, before Background commits it to the previous rect.
 return dict(image=words(address+0x14,4),mask=words(address+0x20,4),
             rect=words(address+(0x30 if p.rw(address+0x48) else 0x28),4))
def snapshot():
 result=dict(main=p.rw(obj+4),char=p.rw(obj+0x1c),point=words(obj+0x18,2))
 if horta:
  result.update(phase=p.rw(obj+0x5e),direction=p.rw(obj+0x52),gag=p.rw(obj+0x94),gagStarted=p.rw(obj+0x96),
   hortaFrame=p.rw(obj+0x60),redshirtFrame=p.rw(obj+0x62),horta=actor(farptr(obj+0x8c)),
   redshirt=actor(farptr(obj+0x90)),clocks=[dword(obj+off)for off in(0x68,0x6c,0x70,0x74,0x80,0x84)])
 else:result.update(clocks=[dword(obj+off)for off in(0x56,0x5a,0x5e,0x62)],headerPhase=p.rw(obj+0xb8))
 return result

# Region rasterization remains an explicit contract. The pending-letter copy
# itself executes the actual COMMS8 method through a safe emulator trampoline.
resume=p.trap('background-resume')
saved_return=None
def validate_background(ar):
 global saved_return
 if saved_return is not None:raise RuntimeError('Nested background contract')
 sp=p.u.reg_read(p.UC_X86_REG_SP)
 ip,cs=struct.unpack('<HH',p.u.mem_read(0xe0000+sp,4))
 saved_return=(ip,cs,sp+4)
 sprite=farptr(obj+0x8c)
 p.u.mem_write(0xe0000+sp-4,struct.pack('<6H',*resume,*p.ptr(sprite),*p.ptr(p.canvas)))
 p.u.reg_write(p.UC_X86_REG_SP,sp-4)
 p.u.reg_write(p.UC_X86_REG_CS,p.sel(8));p.u.reg_write(p.UC_X86_REG_IP,0xf0)
def background_resume(ar):
 global saved_return
 ip,cs,sp=saved_return;saved_return=None
 p.u.reg_write(p.UC_X86_REG_SP,sp);p.u.reg_write(p.UC_X86_REG_CS,cs);p.u.reg_write(p.UC_X86_REG_IP,ip)
p.trap_handlers['background-resume']=background_resume
if horta:p.trap_handlers['@Background@0Validate$qv']=validate_background
p.trap_handlers['@XSoundDevice@0AsynchCapable$qv']=lambda ar:p.ret(1)

# Strip process-local addresses and raw ABI arguments from portable commands.
canvas_names={p.canvas:'screen'}
def commands(events):
 result=[]
 for event in events:
  if event['kind']in('text-init','slow-init','sprite-init','sprite-add','screen-background'):continue
  event={key:value for key,value in event.items()if key not in('object','rectAddress','args')}
  for key in('canvas','target','source'):
   if key in event:
    address=event[key]
    if address not in canvas_names:canvas_names[address]='canvas'+str(len(canvas_names))
    event[key]=canvas_names[address]
  result.append(event)
 return result

constructor=commands(p.events)
p.events.clear()
line=call(36,0,[0,0]);bounds=p.alloc(8);point=p.alloc(4)
p.u.mem_write(bounds,bytes(p.u.mem_read(p.ds+0x9d6,8)))
call(36,0xcc,[*p.ptr(line),*p.ptr(bounds),*p.ptr(obj)])
call(36,0x117,[*p.ptr(line),1]);call(36,0xff,[*p.ptr(line),10 if horta else 0])
p.u.mem_write(point,struct.pack('<2h',0,p.manifest['fonts'][font]['ascent']))
if not horta:
 widthout=p.alloc(2);heightout=p.alloc(2)
 call(36,0x1df,[*p.ptr(line),*p.ptr(p.canvas),*p.ptr(point),*p.ptr(text),*p.ptr(widthout),*p.ptr(heightout)])
 p.ww(bounds+6,p.rw(bounds+2)+p.rw(heightout))
 # COMMS3:0a4b..0aa7 measures before DoBlankScreen and updates the
 # global bottom, which constrains Klingon random-glyph placement.
 p.ww(p.ds+0x9dc,p.rw(bounds+6))
 call(36,0x12f,[*p.ptr(line),*p.ptr(bounds)])
p.events.clear()
if not horta:call(6,0x107e,list(p.ptr(obj)))
blank=commands(p.events)
p.events.clear()
call(36,0x23e,[*p.ptr(line),*p.ptr(p.canvas),*p.ptr(point),*p.ptr(text)])
cue=commands(p.events);p.events.clear()
frames=[]
for tick in range(p.options.ticks):
 now=tick*p.options.step;p.clock=now
 call(36,0x86b,list(p.ptr(line)))
 state=p.u.reg_read(p.UC_X86_REG_AX)
 call(segment,0x2438 if horta else 0x19eb,[*p.ptr(obj),state])
 frames.append(dict(now=now,threadState=state,controller=snapshot(),commands=commands(p.events)))
 p.events.clear()
result=dict(schemaVersion=1,sourceHashes=p.SOURCE_HASHES,style=p.options.style,
 message=p.options.message,size=[p.options.width,p.options.height],step=p.options.step,bounds=words(bounds,4),
 constructor=constructor,blank=blank,cue=cue,frames=frames)
result['contracts']=sorted(p.contract_calls)
p.options.output.write_text(json.dumps(result,indent=2)+'\n')
