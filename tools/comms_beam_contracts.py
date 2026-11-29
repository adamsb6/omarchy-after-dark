#!/usr/bin/env python3
"""Shared bounded memory, text, stencil and palette contracts for Communications oracles.

Usage: SCRIPT ORIGINAL_DIRECTORY --output FIXTURE.json --style STYLE.
See comms_canvas_oracle.py for the bounded memory/canvas/audio contracts.
Actual COMMS9/11, AD_MOD23 palette, and36/39/41 text code execute. Screen
palette, source-font stencil and8-bit/1-bit canvases are explicit memory
contracts. GDI rasterization, physical palette realization and AV timing are
not emulated. --beam-mode selects page, palette or arithmetic fixtures;
--beam-hooks instruction checks equivalence with the guarded block runner.
Output contains decoded commands and controller values, never original
executable bytes, image/audio assets or native captures.
"""
from pathlib import Path
import sys,struct,json
from ne16 import relocated_bytes
import comms_canvas_oracle as p
# Palette rotations execute many original instructions. Function-entry imports
# are basic-block boundaries; keep both instruction and complete-span guards.
if p.options.beam_hooks=='block':
 p.u.hook_del(p.code_hook)
 def guarded_block(u,address,size,data):
  if address not in p.traps and address!=0xf0000:
   ranges=p.allowed_code_ranges+[(p.base(i),p.base(i)+len(seg['data']))for i,seg in enumerate(p.m.segs,1)if not seg['flags']&1]
   if not any(lo<=address and address+size<=hi for lo,hi in ranges):raise RuntimeError(('Escaped original block',hex(address),size))
  p.hook(u,address,size,data)
 p.code_hook=p.u.hook_add(p.UC_HOOK_BLOCK,guarded_block)

mapped={36:0x1000,39:0x2000,41:0x3000,63:0x4000,1:0x6000,42:0xa000,51:0x50000,62:0x52000,49:0x53000,47:0x54000,50:0x56000,23:0x57000}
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
   p.u.mem_write(addr+at,relocated_bytes(w,d,s['data'][at:at+4],bool(kind&4)))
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
 if e and e[0]in[36,39,41,51,47,50,23]:p.trap_handlers[name]=redirect(*e)

def call(si,off,args):
 p.u.reg_write(p.UC_X86_REG_SI,0x1234);p.u.reg_write(p.UC_X86_REG_DI,0x5678)
 if si not in mapped:result=p.call(si,off,args)
 else:
  p.u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(args)),0,0xf000,*args));p.u.reg_write(p.UC_X86_REG_SP,0xff00);p.u.reg_write(p.UC_X86_REG_BP,0);p.u.reg_write(p.UC_X86_REG_CS,mapped[si]//16);p.u.reg_write(p.UC_X86_REG_IP,off)
  p.u.emu_start(mapped[si]+off,0xfffff,count=10000000,timeout=20000000)
  if p.u.reg_read(p.UC_X86_REG_CS)!=0xf000:raise RuntimeError(('Bounded original call',si,hex(off),p.clock,list(p.history)))
  result=p.u.reg_read(p.UC_X86_REG_AX)+16*p.u.reg_read(p.UC_X86_REG_DX)
 if (p.u.reg_read(p.UC_X86_REG_SI),p.u.reg_read(p.UC_X86_REG_DI))!=(0x1234,0x5678):
  raise RuntimeError(('Original callee-save ABI',si,hex(off)))
 return result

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

palette=call(23,0,[0,0])
# Explicit screen palette input: original Palette256 entries. The actual
# XPalette constructor initializes the remaining entries before the copy.
call(23,0x106,[*p.ptr(palette),8])
for index,rgb in enumerate(p.manifest['palettes']['3']):
 p.u.mem_write(palette+10+6*index,struct.pack('<3H',*[n*257 for n in rgb]))
p.trap_handlers['canvas-160']=lambda ar:p.ret(p.farvalue(palette))
p.trap_handlers['canvas-152']=lambda ar:p.ret(1)
def set_palette(ar):
 ob=p.lin(ar,2);size=p.rw(ob+8);values=list(struct.unpack('<'+'H'*(3*size),p.u.mem_read(ob+10,6*size)))
 p.events.append(dict(kind='palette',canvas=p.lin(ar),values=values));p.ret()
p.trap_handlers['canvas-156']=set_palette
def colour_index(ar):
 rgb=struct.unpack('<3H',p.u.mem_read(p.lin(ar,2),6))
 # Original black stencil index input; nonblack conversion is not yet qualified.
 if rgb!=(0,0,0):raise RuntimeError(('Unqualified palette index',rgb))
 p.u.mem_write(p.lin(ar,4),struct.pack('<I',0));p.ret()
p.trap_handlers['canvas-168']=colour_index
from PIL import Image
raster={};pixel_owners={};pixel_objects={};depths={}
pixel_vt=p.alloc(64)
for slot in range(0,64,4):p.u.mem_write(pixel_vt+slot,struct.pack('<2H',*p.trap('beam-pixels-'+str(slot))))
def get_pixels(ar):
 canvas=p.lin(ar)
 if canvas not in pixel_objects:
  ob=p.alloc(4);p.u.mem_write(ob,struct.pack('<2H',*p.ptr(pixel_vt)));pixel_objects[canvas]=ob;pixel_owners[ob]=canvas
 p.ret(p.farvalue(pixel_objects[canvas]))
def get_pixel(ar):
 canvas=pixel_owners[p.lin(ar)];x,y=struct.unpack('<2h',p.u.mem_read(p.lin(ar,2),4));im=raster.get(canvas)
 p.ret(int(im.getpixel((x,y)))if im and 0<=x<im.width and 0<=y<im.height else 0)
def set_pixel(ar):
 canvas=pixel_owners[p.lin(ar)];x,y=struct.unpack('<2h',p.u.mem_read(p.lin(ar,2),4));im=raster.get(canvas)
 if im and 0<=x<im.width and 0<=y<im.height:im.putpixel((x,y),ar[4]+65536*ar[5])
 p.events.append(dict(kind='pixel',canvas=canvas,xy=[x,y],index=ar[4]+65536*ar[5]));p.ret()
def offscreen(ar):
 canvas=p.lin(ar);bounds=list(struct.unpack('<4h',p.u.mem_read(p.lin(ar,2),8)));p.canvas_bounds[canvas]=bounds
 raster[canvas]=Image.new('I',(bounds[2]-bounds[0],bounds[3]-bounds[1]));depths[canvas]=ar[6];p.ret()
def fill_text(ar):
 canvas=p.lin(ar);text=bytes(p.u.mem_read(p.lin(ar,2),ar[4]+65536*ar[5])).decode('cp1252');x,y=struct.unpack('<2h',p.u.mem_read(p.lin(ar,6),4));font=p.fontmap.get(p.fontCurrent,fid)
 p.events.append(dict(kind='text',canvas=canvas,text=text,xy=[x,y],font=font,colour=p.colour))
 if canvas in raster:
  f=p.manifest['fonts'][font];bm=p.manifest['bitmaps'][f['bitmap']];atlas=Image.open(p.REPO/'all/art/startrek/communications'/bm['file']).getchannel('A');im=raster[canvas]
  for c in text:
   i=ord(c)-33
   if 0<=i<len(f['offsets']):
    left=f['offsets'][i];right=f['offsets'][i+1]if i+1<len(f['offsets'])else bm['w'];mask=atlas.crop((left,0,right,atlas.height));im.paste(1,(x,y-f['ascent'],x+right-left,y-f['ascent']+atlas.height),mask);x+=right-left
   else:x+=f['space']
 p.ret()
pen_ref=p.alloc(6)
def pen_color(ar):
 p.u.mem_write(pen_ref,struct.pack('<3H',*(p.colour or [0,0,0])));p.ret(p.farvalue(pen_ref))
p.trap_handlers['@GraphicsState@0GetPenColor$qv']=pen_color
p.trap_handlers['@XCanvas@0GetPixels$qv']=get_pixels
p.trap_handlers['@XCanvas@0GetDepth$qv']=lambda ar:p.ret(depths.get(p.lin(ar),8))
p.trap_handlers['beam-pixels-48']=get_pixel;p.trap_handlers['beam-pixels-44']=set_pixel
p.trap_handlers['@WinOffScreenCanvas@0IOffScreenCanvas$qnx5XRectnx7XCanvass']=offscreen
p.trap_handlers['canvas-124']=fill_text

import hashlib
def digest(value):return hashlib.sha256(json.dumps(value,separators=(',',':')).encode()).hexdigest()
def beam_state(ob):
 def d(off):return struct.unpack('<I',p.u.mem_read(ob+off,4))[0]
 return dict(rng=struct.unpack('<I',p.u.mem_read(p.ds+0x5fe,4))[0],pending=struct.unpack('<i',p.u.mem_read(ob+0x4a,4))[0],clock=d(0x40),threshold=d(0x44),count=d(0x3a),start=d(0x2e),offset=d(0x36),perGroup=p.rw(ob+0x48),groups=p.rw(ob+0x4e),reveal=p.rw(ob+0x52),frames=p.rw(ob+0x3e))
def palettes(events):return[e['values']for e in events if e['kind']=='palette']
def write(result):
 result.update(schemaVersion=1,sourceHashes=p.SOURCE_HASHES)
 p.options.output.write_text(json.dumps(result,indent=2)+'\n')
