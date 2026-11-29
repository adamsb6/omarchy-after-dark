"""Read NE segments, imports, exports and relocation chains without loading code.

The bounded research probes hash-check their original inputs before using this
reader. It never resolves a Windows import or executes an original instruction.
"""
import struct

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
