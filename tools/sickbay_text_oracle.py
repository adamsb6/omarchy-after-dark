#!/usr/bin/env python3
"""Run the pinned original Sickbay text engine in bounded private memory.

Usage: SCRIPT ORIGINAL_DIRECTORY OUTPUT.json [programs|controllers|all].
Optional research dependency: Unicorn. Executes original SICKBAY.AD and the
AD_MOD36 LineBreaker /39 SlowText /41 TextThread routines. Buffer allocation,
base-object initialization, original STFT font metrics, canvas and clock are
explicit in-memory contracts. Audio is empty. No Windows/host calls are made.
Unknown calls, interrupts, escaped code, memory/instruction/time bounds abort.
The output contains text/drawing commands, never executable bytes or native
framebuffers. This is source arithmetic/timing parity at declared caller-clock
inputs, not a qualification of native raster or historical CPU speed.
"""
import sys,struct,json,hashlib
from pathlib import Path
import sickbay_layout_oracle as p
ROOT=Path(sys.argv[1])
RESOURCE_SHA='6d877ba1d72b901e1f97ad1d3c95bfb42a4edb7653f0b26539fa4b20a5907656'
if hashlib.sha256((ROOT/'ST_RESDB.DLL').read_bytes()).hexdigest()!=RESOURCE_SHA:
 raise ValueError('Unqualified original ST_RESDB.DLL')
mapped={36:0x1000,39:0x2000,41:0x3000,63:0x4000,1:0x6000,42:0xa000}
for si,addr in mapped.items():
 segment=p.a.segs[si-1]
 if not segment['flags']&1:
  end=addr+len(segment['data'])
  if not 0<addr<end<=0x10000:raise ValueError('Shared code outside private library region')
  p.allowed_code_ranges.append((addr,end))
p.stop_at=None
for si,addr in mapped.items():p.u.mem_write(addr,p.a.segs[si-1]['data'])
for si,addr in mapped.items():
 s=p.a.segs[si-1]
 if not s['flags']&0x100:continue
 offbase=s['offset']+s['size']
 for k in range(p.a.u16(offbase)):
  width,kind,off,x,y=struct.unpack_from('<BB3H',p.a.b,offbase+2+8*k);t=p.a.relocs[si-1][off]
  if t[0]=='internal':
   target=(t[2],mapped[t[1]]//16) if t[1] in mapped else p.trap('lib:'+str(t[1])+':'+str(t[2]))
  elif t[0]=='ordinal':target=p.trap(str(t))
  elif t[0]=='entry':
   entry=p.a.entries[t[1]];target=(entry[1],mapped[entry[0]]//16) if entry[0] in mapped else p.trap('lib:'+str(entry[0])+':'+str(entry[1]))
  elif t[0]=='osfixup':continue
  else:raise RuntimeError(t)
  at=off;seen=set()
  while at!=65535:
   if at in seen:raise RuntimeError('reloccycle')
   seen.add(at)
   if width==2:p.u.mem_write(addr+at,struct.pack('<H',target[1]))
   elif width==3:p.u.mem_write(addr+at,struct.pack('<HH',*target))
   elif width==5:p.u.mem_write(addr+at,struct.pack('<H',target[0]))
   else:raise RuntimeError(width)
   if kind&4:break
   at=struct.unpack_from('<H',s['data'],at)[0]
arrays={};fid='101'
def cstr(addr):
 raw=bytes(p.u.mem_read(addr,4096));end=raw.find(b'\0')
 if end<0:raise RuntimeError('String exceeds private4096-byte bound')
 return raw[:end].decode('cp1252')
def fontwidth(text):
 f=p.manifest['fonts'][fid];b=p.manifest['bitmaps'][f['bitmap']];total=0
 for c in text:
  i=ord(c)-33;total+=(f['offsets'][i+1] if i+1<len(f['offsets']) else b['w'])-f['offsets'][i] if 0<=i<len(f['offsets']) else f['space']
 return total

def newarray():
 obj=p.alloc(32);vt=p.alloc(32);buffer=p.alloc(8192);p.u.mem_write(obj,struct.pack('<HH',*p.ptr(vt)));arrays[obj]=buffer
 for slot in range(0,32,4):p.u.mem_write(vt+slot,struct.pack('<HH',*p.trap('array-'+str(slot))))
 return obj

def baseinit(ar):
 obj=p.lin(ar) or p.alloc(128);p.u.mem_write(obj,bytes(128));arr=newarray();p.u.mem_write(obj+0x1e,struct.pack('<HH',*p.ptr(arr)));p.u.mem_write(obj+6,struct.pack('<HH',*p.ptr(p.canvas)));p.u.mem_write(obj+0xa,struct.pack('<HH',*p.ptr(p.canvas)));p.u.mem_write(obj+0x22,struct.pack('<HH',*p.ptr(arrays[arr])));p.ww(obj+4,2);p.ret(p.farvalue(obj))
for slot in range(0,32,4):p.trap_handlers['array-'+str(slot)]=lambda ar,slot=slot:p.ret(p.farvalue(arrays[p.lin(ar)]) if slot==16 else 0)
p.trap_handlers['lib:41:0']=baseinit
p.trap_handlers['lib:37:123']=lambda ar:p.ret(p.farvalue(p.alloc(ar[0])))
p.trap_handlers['lib:1:3721']=lambda ar:(p.u.mem_write(p.lin(ar,2),bytes(p.u.mem_read(p.lin(ar),p.u.reg_read(p.UC_X86_REG_CX)))),p.ret(cleanup=8))
p.trap_handlers['lib:1:8930']=lambda ar:p.ret(len(cstr(p.lin(ar))))
p.trap_handlers['lib:1:8886']=lambda ar:(p.u.mem_write(p.lin(ar),cstr(p.lin(ar,2)).encode('cp1252')+b'\0'),p.ret())
p.trap_handlers['lib:20:1467']=lambda ar:p.ret()
p.trap_handlers['lib:41:803']=lambda ar:p.ret(0)
p.trap_handlers['lib:41:874']=lambda ar:p.ret(p.farvalue(p.canvas))
p.trap_handlers['lib:17:1392']=lambda ar:p.ret()
p.trap_handlers['canvas-140']=lambda ar:(p.u.mem_write(p.lin(ar,2),struct.pack('<4H',*[p.manifest['fonts'][fid][v] for v in ['ascent','descent','maxWidth']]+[1])),p.ret())
p.trap_handlers['canvas-132']=lambda ar:p.ret(fontwidth(bytes(p.u.mem_read(p.lin(ar,2),ar[4]+ar[5]*65536)).decode('cp1252')))
p.trap_handlers['lib:41:532']=lambda ar:p.ret()
for si,off in [(41,0),(1,3721),(1,8886),(1,8930),(41,532)]:p.traps[mapped[si]+off]='lib:'+str(si)+':'+str(off)
# Actual clock and graphics-state helpers stay declared in-memory contracts.
p.trap_handlers['lib:40:0']=lambda ar:p.ret(p.clock)
p.trap_handlers['canvas-32']=lambda ar:p.ret()
def call(off,ar,segment=36):
 p.u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(ar)),0,0xf000,*ar));p.u.reg_write(p.UC_X86_REG_SP,0xff00);p.u.reg_write(p.UC_X86_REG_BP,0);p.u.reg_write(p.UC_X86_REG_CS,mapped[segment]//16);p.u.reg_write(p.UC_X86_REG_IP,off)
 p.u.emu_start(mapped[segment]+off,0xfffff,count=1000000,timeout=1000000)
 if p.u.reg_read(p.UC_X86_REG_CS)!=0xf000:raise RuntimeError('limit')
 return p.u.reg_read(p.UC_X86_REG_AX)+16*p.u.reg_read(p.UC_X86_REG_DX)
state_stack=[]
p.colour=[65535,65535,0]
p.trap_handlers['lib:31:793']=lambda ar:(state_stack.append(p.colour),p.ret())
p.trap_handlers['lib:31:887']=lambda ar:(setattr(p,'colour',state_stack.pop()),p.ret())
initial_memory=bytes(p.u.mem_read(0,0x100000));initial_heap=p.newptr

def program(text_value,font='101',width=512,bottom=3000):
 global fid
 if font not in {'100','101'} or not 128<=width<=1024 or not 0<=bottom<=3000 or len(text_value.encode('cp1252'))>=4096:raise ValueError('Text/font/bounds exceed private audit inputs')
 fid=font;p.u.mem_write(0,initial_memory);p.newptr=initial_heap;p.clock=0;state_stack.clear();p.colour=[65535,65535,0];p.events.clear()
 slowobj=call(0,[0,0],39);call(0xd2,[*p.ptr(slowobj),50,0,500,0,0],39)
 obj=call(0,[0,0]);rect=p.alloc(8);point=p.alloc(4);text=p.alloc(4096)
 p.u.mem_write(rect,struct.pack('<4h',0,0,width,bottom));call(0xcc,[*p.ptr(obj),*p.ptr(rect),*p.ptr(slowobj)]);call(0x117,[*p.ptr(obj),1]);p.u.mem_write(point,struct.pack('<2h',120,20));p.u.mem_write(text,text_value.encode('cp1252')+b'\0')
 lines=[];glyphs=[]
 def observer(addr):
  if addr==mapped[39]+0x13b:
   ar=p.args();lines.append(dict(text=cstr(p.lin(ar,6)),xy=list(struct.unpack('<2h',p.u.mem_read(p.lin(ar,4),4))),time=p.clock))
 p.code_observer=observer
 call(0x23e,[*p.ptr(obj),*p.ptr(p.canvas),*p.ptr(point),*p.ptr(text)])
 for t in range(0,(len(text_value)+50)*50,50):
  p.clock=t;p.events.clear();call(0x86b,list(p.ptr(obj)))
  glyphs.extend(dict(text=e['text'],xy=e['xy'],time=t) for e in p.events if e['kind']=='text')
  if p.rw(obj+0x2e)==0 and p.rw(obj+0x30)==0 and p.rw(slowobj+4)==0:break
 else:raise RuntimeError('Unfinished line program')
 p.code_observer=None
 return dict(text=text_value,font=font,width=width,lines=lines,glyphs=glyphs,finished=p.clock)

def controller(profile, viewport=(640,480), cadence=20):
 global fid
 p.u.mem_write(0,initial_memory);p.newptr=initial_heap;p.clock=0;p.viewport=viewport
 p.events.clear();state_stack.clear();p.colour=[65535,65535,0]
 fid='100' if viewport[1]<390 or viewport[0]<600 else '101'
 def redirect(segment,offset):
  def handler(ar):p.u.reg_write(p.UC_X86_REG_CS,mapped[segment]//16);p.u.reg_write(p.UC_X86_REG_IP,offset)
  return handler
 for ordinal,name in p.a.names.items():
  if p.a.entries.get(ordinal) in {(39,0),(39,0xd2),(36,0),(36,0xcc),(36,0x117)}:
   p.trap_handlers[name]=redirect(*p.a.entries[ordinal])
 p.trap_handlers['@XCanvas@0GSave$qv']=lambda ar:(state_stack.append(p.colour),p.ret())
 p.trap_handlers['@XCanvas@0GRestore$qv']=lambda ar:(setattr(p,'colour',state_stack.pop()),p.ret())
 p.trap_handlers['@PortableModule@0GetControlValue$qs']=lambda ar:p.ret(int(ar[0]==1))
 p.trap_handlers['random']=lambda ar:p.ret(profile-106 if ar[0]==22 else 0)
 obj=p.call(3,0x6f,[0,0]);p.call(3,0x146e,list(p.ptr(obj)))
 glyphs=[];start=None
 def observer(address):
  nonlocal start
  if address==mapped[39]+0x13b and start is None:start=p.clock
 p.code_observer=observer
 for now in range(0,22001,cadence):
  p.clock=now;p.events.clear();p.call(3,0x146e,list(p.ptr(obj)))
  glyphs.extend([now,e['text'],*e['xy']] for e in p.events if e['kind']=='text')
 p.code_observer=None
 return dict(viewport=list(viewport),font=fid,profile=str(profile),diagnostic=p.manifest['medicalProfiles'][str(profile)]['diagnosticId'],
  rect=list(struct.unpack('<4h',p.u.mem_read(obj+0x10,8))),start=start,cadence=cadence,glyphs=glyphs)


def generate(mode='all'):
 if mode not in {'programs','controllers','all'}:raise ValueError('Unknown text audit mode')
 result=dict(sourceSha256=p.HASHES['SICKBAY.AD'],sharedSha256=p.HASHES['AD_MOD.DLL'],resourceSha256=RESOURCE_SHA,
  routines=['SICKBAY3:29db..3114','AD_MOD36:023e/03c8/086b','AD_MOD39:013b/03d1/06f9','AD_MOD41:TextThread'],
  qualification='Bounded original text instruction traces; explicit canvas/font/buffer/clock and empty-audio contracts. Caller-clock times do not establish historical CPU rates or native audio/video synchronization.')
 if mode in {'programs','all'}:
  cases=[]
  for font,width in [('101',512),('100',462)]:
   for rid,item in p.manifest['diagnosticCases'].items():
    for field in ['name','symptoms','treatment','notes']:
     text=item[field]
     if field=='notes' and ':' in text:text=text.split(':',1)[1].lstrip()
     if font=='100':text=text.upper()
     if not text:continue
     case=program(text,font,width);case.update(diagnostic=rid,field=field);cases.append(case)
   for text in ['ONE  TWO   THREE FOUR','M-113 WORD-WRAP LONG-HYPHEN-CHAIN','A! B? C; D: END.','W'*100,'A\r\nB\nC\tD']:
    case=program(text,font,width);case['field']='edge';cases.append(case)
  for font,width in [('101',512),('100',462)]:
   for text in ['','\r','\n','\r\n','a\r','a\n','a\r\n','\r\r\r','a\r\rb','\na','a\n\nb','a\r\n\r\n','   ','a   ','\r   ']:
    case=program(text,font,width);case['field']='edge';cases.append(case)
  result['programs']=[dict(text=c['text'],font=c['font'],width=c['width'],diagnostic=c.get('diagnostic'),field=c['field'],
   lines=[line['text'] for line in c['lines']],glyphs=[[g['time'],g['text'],*g['xy']] for g in c['glyphs']],finished=c['finished']) for c in cases]
  result['boundsCases']=[]
  for font in ('100','101'):
   for bottom in (20,28,29,30,31,38,39,42):
    case=program('W'*100,font,462,bottom)
    result['boundsCases'].append(dict(text=case['text'],font=font,width=462,bottom=bottom,
     lines=[line['text'] for line in case['lines']],glyphs=[[g['time'],g['text'],*g['xy']] for g in case['glyphs']],finished=case['finished']))
 if mode in {'controllers','all'}:
  result['controllers']=[controller(profile,viewport) for viewport in [(640,480),(512,384)] for profile in range(106,128)]
  result['cadenceCases']=[controller(122,cadence=cadence) for cadence in (10,100)]
 return result

if __name__=='__main__':
 if len(sys.argv)<3:raise SystemExit(__doc__)
 output=generate(sys.argv[3] if len(sys.argv)>3 else 'all')
 Path(sys.argv[2]).write_text(json.dumps(output,separators=(',',':'))+'\n')
 print('original text programs',len(output.get('programs',[])),'whole diagnoses',len(output.get('controllers',[])))
