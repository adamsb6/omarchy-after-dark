"""Regenerate arithmetic fixtures from the supplied original BRAINCEL.AD.

Optional development dependency: unicorn. This executes only the original path
coordinate routine and its math helpers with fixed input points/random words;
collision/target selection are explicit stubs and any OS call aborts the audit.
It is not a replacement for running Windows. Native Windows frames independently
match15 positions in the last2 fixtures. Original executable bytes, screenshots
and disk images are never included in fixture output or the repository.
"""
import sys,struct,math,json,hashlib
from pathlib import Path
from ne16 import relocated_bytes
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
  self.relocs=[];self.relocation_types=[]
  for si,s in enumerate(self.segs,1):
   rs={};types={}
   if s['flags']&0x100:
    p=s['offset']+s['size'];cnt=self.u16(p);p+=2
    for j in range(cnt):
     src,flags,off,a,b=struct.unpack_from('<BB3H',self.b,p+8*j);kind=flags&3
     if kind==0:target=('entry',b) if a&255==255 else ('internal',a&255,b)
     elif kind==1:target=('ordinal',self.imports[a-1],b)
     elif kind==2:
      q=it+b;target=('name',self.imports[a-1],self.b[q+1:q+1+self.b[q]].decode('ascii'))
     else:target=('osfixup',a,b)
     rs[off]=target;types[off]=(src,flags)
     if not flags&4:
      seen={off}
      while off+2<=s['size']:
       off=self.u16(s['offset']+off)
       if off==65535 or off in seen:break
       seen.add(off);rs[off]=target;types[off]=(src,flags)
   self.relocs.append(rs);self.relocation_types.append(types)
 def label(self,target):return str(target)

from unicorn import Uc,UC_ARCH_X86,UC_MODE_16,UC_HOOK_CODE
from unicorn.x86_const import *
SOURCE_SHA256='010ed3eab534fc10b05190e163fd4aad88acd5aa3c9bdfb3b288958e851501d8'
if len(sys.argv)<2:raise SystemExit('Usage: python tools/brain_controller_oracle.py ORIGINAL/BRAINCEL.AD [OUTPUT.json]')
source=Path(sys.argv[1])
if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA256:raise ValueError('Unqualified original module version')
m=NE(source)
u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x200000);stubs={};stubid=0
for seg in [1,4]:
 c=bytearray(m.segs[seg-1]['data'])
 for off,target in m.relocs[seg-1].items():
  if target[0]=='osfixup':continue
  width,flags=m.relocation_types[seg-1][off]
  if target[0]=='internal' and target[1] in [1,4,8,9,10]:
   tseg={1:0x1000,4:0x4000,8:0x8800,9:0x9000,10:0x8000}[target[1]]
   resolved=(target[2],tseg)
  else:
   addr=0xf0000+stubid*16;stubid+=1;stubs[addr]=target;resolved=(addr-0xf0000,0xf000);u.mem_write(addr,b'\xcb')
  c[off:off+(4 if width==3 else 2)]=relocated_bytes(width,resolved,m.segs[seg-1]['data'][off:],bool(flags&4))
 u.mem_write(seg*0x10000,bytes(c))
u.mem_write(0x80000,m.segs[9]['data']);u.mem_write(0xf1000,b'\xf4');u.mem_write(0x4458f,b'\xcb');u.mem_write(0x447db,b'\xcb');u.mem_write(0x11305,b'\xcb')
def word(p):return struct.unpack('<H',u.mem_read(p,2))[0]
def put(p,n):u.mem_write(p,struct.pack('<H',n&65535))
randvalues=[];target=[300,200];orientation=4;randomcalls=[]
def hook(u,address,size,data):
 if address==0xf1000:u.emu_stop();return
 sp=u.reg_read(UC_X86_REG_SS)*16+u.reg_read(UC_X86_REG_SP)
 def arg(i):return word(sp+4+i*2)
 if address==0x4458f:
  p=arg(2)+arg(3)*16;put(p,target[0]);put(p+2,target[1]);u.reg_write(UC_X86_REG_AX,orientation)
 elif address==0x447db:u.reg_write(UC_X86_REG_AX,1)
 elif address==0x11305:
  v=randvalues.pop(0) if randvalues else 0;randomcalls.append(v);u.reg_write(UC_X86_REG_AX,v)
 elif address in stubs:raise RuntimeError((hex(address),stubs[address]))
u.hook_add(UC_HOOK_CODE,hook)
def path(start=(100,100),end=(300,200),old=4,new=4,values=None,step=20,purge=False):
 global target,orientation,randvalues,randomcalls
 target=end;orientation=new;randvalues=list(values or [0,0,0,0]);randomcalls=[]
 u.mem_write(0x61000,b'\0'*0x200);put(0x61070,old);u.mem_write(0x610e4,struct.pack('<HH',0x1000,0x7000));u.mem_write(0x62000,struct.pack('<2h',*start));u.mem_write(0x71000,b'\0'*12000)
 u.mem_write(0x80734,struct.pack('<4h',0,0,640,480));put(0x80746,step);put(0x900ec,int(purge));u.reg_write(UC_X86_REG_FPCW,0x37f)
 u.reg_write(UC_X86_REG_CS,0x4000);u.reg_write(UC_X86_REG_IP,0x3c83);u.reg_write(UC_X86_REG_DS,0x8000);u.reg_write(UC_X86_REG_SS,0xa000);u.reg_write(UC_X86_REG_SP,0xff00);u.reg_write(UC_X86_REG_BP,0)
 u.mem_write(0xaff00,struct.pack('<7H',0,0xf100,0x1000,0x6000,0x2000,0x6000,0))
 try:u.emu_start(0x43c83,0xf1001,count=1000000)
 except Exception:print('failed at',hex(u.reg_read(UC_X86_REG_CS)),hex(u.reg_read(UC_X86_REG_IP)));raise
 n=word(0x610e8)+1;commands=[list(struct.unpack('<3h',u.mem_read(0x71000+i*6,6))) for i in range(n)]
 return dict(start=start,end=end,old=old,new=new,values=randomcalls,step=step,purge=purge,poseA=word(0x61072),poseB=word(0x61074),commands=commands)
if __name__=='__main__':
 cases=[]
 for old in range(5):
  for new in range(5):
   for choice in range(4):
    start=[(100,100),(500,370),(7,212),(90,410)][choice];end=[(300,200),(100,50),(486,7),(550,25)][choice]
    cases.append(path(start,end,old,new,[choice,7+choice*11,choice%2,3],step=30,purge=(old+new)%3==0))
 cases.append(path((7,212),(486,7),1,0,[2,10,0,0],step=30))
 cases.append(path((486,7),(496,472),0,0,[1,38,0,0],step=30,purge=True))
 result=dict(sourceSha256=SOURCE_SHA256,routine='BRAINCEL4:3c83..44dc',method='Execute only the original isolated command-builder arithmetic and original x87/math helpers; fixed input points and raw random values, target/collision selection stubbed. Native Windows paths independently qualify the last2 cases. No OS code or original code bytes included.',cases=cases)
 output=json.dumps(result,separators=(',',':'))+'\n'
 if len(sys.argv)>2:Path(sys.argv[2]).write_text(output)
 else:print(output,end='')
