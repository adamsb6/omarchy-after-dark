#!/usr/bin/env python3
"""Execute pinned original Communications Beam code; see comms_beam_contracts.py."""
from comms_beam_contracts import *

if p.options.beam_mode=='arithmetic':
 obj=call(11,0,[0,0]);point=p.alloc(4)
 p.u.mem_write(obj+0x12,struct.pack('<4h',3,5,11,11))
 p.u.mem_write(obj+0x3a,struct.pack('<I',232));p.u.mem_write(obj+0x2e,struct.pack('<I',4));p.u.mem_write(obj+0x36,struct.pack('<I',10));p.ww(obj+0x4e,1)
 rows=[]
 for n in [4,16,17,31,232]:
  p.u.mem_write(obj+0x3a,struct.pack('<I',n))
  for y in range(5,11):
   for x in range(3,11):
    p.u.mem_write(point,struct.pack('<2h',x,y));before=struct.unpack('<I',p.u.mem_read(p.ds+0x5fe,4))[0]
    got=call(11,0xdc,[*p.ptr(obj),*p.ptr(point),0,0]);after=struct.unpack('<I',p.u.mem_read(p.ds+0x5fe,4))[0]
    rows.append(dict(n=n,point=[x,y],before=before,after=after,value=p.u.reg_read(p.UC_X86_REG_AX)+65536*p.u.reg_read(p.UC_X86_REG_DX)))
 biased=[]
 for bias in [0,1,2,17,16383,32766,32767]:
  for i in range(40):
   before=struct.unpack('<I',p.u.mem_read(p.ds+0x5fe,4))[0];call(11,0xc8b,[*p.ptr(obj),bias,0]);after=struct.unpack('<I',p.u.mem_read(p.ds+0x5fe,4))[0]
   biased.append(dict(bias=bias,before=before,after=after,value=p.u.reg_read(p.UC_X86_REG_AX)))
 write(dict(stencil=rows,biased=biased))
 raise SystemExit
if p.options.beam_mode=='palette':
 pen=(39321,39321,65535);p.colour=list(pen)
 cases=[]
 for number,(width,height,seed,reveal)in enumerate([(8,8,1,1),(17,13,0x80000001,1),(8,8,65535,0),(17,13,0xffffffff,0)]):
  source=p.alloc(4);p.u.mem_write(source,struct.pack('<2H',*p.ptr(p.vt)));p.canvas_bounds[source]=[0,0,width,height];depths[source]=1;raster[source]=Image.new('I',(width,height),1)
  target_rect=p.alloc(8);source_rect=p.alloc(8);p.u.mem_write(target_rect,struct.pack('<4h',3,5,3+width,5+height));p.u.mem_write(source_rect,struct.pack('<4h',0,0,width,height))
  ob=call(11,0,[0,0]);p.clock=0;p.u.mem_write(p.ds+0x5fe,struct.pack('<I',seed));p.events.clear()
  call(11,0x231,[*p.ptr(ob),*p.ptr(p.canvas),*p.ptr(source),*p.ptr(source),*p.ptr(target_rect),*p.ptr(source_rect),*p.ptr(source_rect),3000,0,20,0,0,240,0,reveal,1])
  def state():return beam_state(ob)
  initial=dict(state=state(),palette=palettes(p.events)[0],pixels=[[*e['xy'],e['index']]for e in p.events if e['kind']=='pixel']);p.events=[];frames=[]
  for tick in range(120):
   p.clock=tick*40;call(11,0xd90,list(p.ptr(ob)));result=p.u.reg_read(p.UC_X86_REG_AX);frames.append(dict(now=p.clock,result=result,state=state(),palettes=len(palettes(p.events)),paletteSHA256=digest(palettes(p.events))));p.events=[]
   if result==2:break
  cases.append(dict(size=[width,height],seed=seed,reveal=reveal,initial=initial,frames=frames))
 write(dict(cases=cases))
 raise SystemExit
horta=False
klingon=False
segment=9
font='104' if horta else '101' if p.options.style=='beam10' else '103'
obj=call(segment,0,[0,0])
rect=p.alloc(8)
p.u.mem_write(rect,struct.pack('<4h',0,0,p.options.width,p.options.height))
text=p.alloc(4096)
p.u.mem_write(text,p.options.message.encode('cp1252')+b'\0')
if horta:call(5,0x481,[*p.ptr(obj),100,0,6,*p.ptr(p.canvas),4])
else:call(9,0x2c0,[*p.ptr(obj),*p.ptr(p.canvas),int(font)-100])

def words(address,count):return list(struct.unpack('<'+'h'*count,p.u.mem_read(address,2*count)))
def dword(address):return struct.unpack('<I',p.u.mem_read(address,4))[0]
def farptr(address):return p.lin(struct.unpack('<2H',p.u.mem_read(address,4)))
def actor(address):
 # Sprite51:0427..0464 returns the pending rect while MoveSpriteTo's
 # dirty flag is set, before Background commits it to the previous rect.
 return dict(image=words(address+0x14,4),mask=words(address+0x20,4),
             rect=words(address+(0x30 if p.rw(address+0x48) else 0x28),4))
def snapshot():
 return dict(rng=dword(p.ds+0x5fe),main=p.rw(obj+4),char=p.rw(obj+0x1c),point=words(obj+0x18,2),phase=p.rw(obj+0x6e),clocks=[dword(obj+off)for off in[0x70,0x74,0x78]])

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
call(36,0x117,[*p.ptr(line),1]);call(36,0xff,[*p.ptr(line),2]);call(36,0x168,[*p.ptr(line),1])
p.u.mem_write(point,struct.pack('<2h',(p.rw(bounds+4)-p.rw(bounds))//2,p.manifest['fonts'][font]['ascent']))
if not horta:
 widthout=p.alloc(2);heightout=p.alloc(2)
 call(36,0x1df,[*p.ptr(line),*p.ptr(p.canvas),*p.ptr(point),*p.ptr(text),*p.ptr(widthout),*p.ptr(heightout)])
 p.ww(bounds+6,p.rw(bounds+2)+p.rw(heightout))
 # COMMS3:0a4b..0aa7 measures before DoBlankScreen and updates the
 # global bottom, which constrains Klingon random-glyph placement.
 p.ww(p.ds+0x9dc,p.rw(bounds+6))
 call(36,0x12f,[*p.ptr(line),*p.ptr(bounds)])
p.events.clear()
if not horta:
 call(9,0x72f,[*p.ptr(obj),*p.ptr(bounds)])
 call(9,0x1927,list(p.ptr(obj)))
blank=commands(p.events)
p.events.clear()
call(36,0x23e,[*p.ptr(line),*p.ptr(p.canvas),*p.ptr(point),*p.ptr(text)])
cue=commands(p.events)
texture=[[*e['xy'],e['index']]for e in p.events if e['kind']=='pixel']
lines=[e['text']for e in p.events if e['kind']=='text'];p.events.clear()
frames=[];raster_proof=None
for tick in range(p.options.ticks):
 now=tick*p.options.step;p.clock=now
 call(36,0x86b,list(p.ptr(line)))
 state=p.u.reg_read(p.UC_X86_REG_AX)
 call(segment,0x2438 if horta else 0x1935,[*p.ptr(obj),state])
 if not texture:texture=[[*e['xy'],e['index']]for e in p.events if e['kind']=='pixel']
 lines.extend(e['text']for e in p.events if e['kind']=='text')
 if now==1200 and palettes(p.events):
  values=palettes(p.events)[-1]
  raster_proof=dict(kind='beam',width=p.options.width,height=p.options.height,bounds=words(bounds,4),fontId=font,
    lines=lines.copy(),texturePixels=texture,beam=dict(offset=10,palette=[values[i:i+3]for i in range(0,len(values),3)]))
 frames.append(dict(now=now,threadState=state,controller=snapshot(),commands=[e for e in commands(p.events)if e['kind']in['text','cue']],palettes=len(palettes(p.events)),paletteSHA256=digest(palettes(p.events))))
 p.events.clear()
result=dict(schemaVersion=1,sourceHashes=p.SOURCE_HASHES,style=p.options.style,
 message=p.options.message,size=[p.options.width,p.options.height],step=p.options.step,bounds=words(bounds,4),
 constructor=constructor,blank=blank,cue=cue,frames=frames)
result['contracts']=sorted(p.contract_calls)
result['idleMilliseconds']=call(7,0xc4,list(p.ptr(obj)))
result['rasterProof']=raster_proof
write(result)
