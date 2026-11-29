#!/usr/bin/env python3
"""Execute original ArtDatabase selection; resource IO is a read-only service.

Actual6 GetArtResource/CacheImageInfo choose paths/types, with original AINF
metadata supplied at the resolved-class boundary. This does not emulate Windows
bitmap realization or qualify cached native pixels.
"""
from pathlib import Path
import argparse,hashlib,json,struct
from ne16 import NE,relocated_bytes
from spock_director_oracle import SpockDirectorOracle,HASHES
from adextract import extract
from adstartrek import bitmap_data,resource_classes
class SpockArtSelectorOracle(SpockDirectorOracle):
 def __init__(self,source,local_file='SPOCK.AD'):
  super().__init__(source);self.local_file=local_file;self.shared=NE(Path(source)/'AD_MOD.DLL');self.sb={6:0x60000,52:0x70000,54:0x71000,63:0x72000}
  for s,b in self.sb.items():self.u.mem_write(b,self.shared.segs[s-1]['data'])
  for s,b in self.sb.items():
   r=self.shared.segs[s-1];p=r['offset']+r['size']
   if not r['flags']&0x100:continue
   for i in range(self.shared.u16(p)):
    w,f,o,_,_=struct.unpack_from('<BB3H',self.shared.b,p+2+i*8);t=self.shared.relocs[s-1][o]
    if t[0]=='osfixup':continue
    if t[0]=='entry':t=('internal',*self.shared.entries[t[1]])
    dest=(t[2],self.sb[t[1]]//16)if t[0]=='internal'and t[1]in self.sb else self.trap('art:'+':'.join(map(str,t)))
    seen=set();at=o
    while at!=65535:
     if at in seen:raise RuntimeError('cycle')
     seen.add(at);self.u.mem_write(b+at,relocated_bytes(w,dest,r['data'][at:at+4],bool(f&4)))
     if f&4:break
     at=struct.unpack_from('<H',r['data'],at)[0]
  self.traps[self.sb[6]+0x7b1]='tryfile';self.resources={};self.groups={};self.files=dict(HASHES)
  for file in ['ST_RESDB.DLL','ST_MASKS.DLL','ST_VGA.DLL','ST_SVGA.DLL',local_file]:
   path=Path(source)/file;_,rs=extract(path);classes=resource_classes(rs);self.files[file]=hashlib.sha256(path.read_bytes()).hexdigest()
   for resource in rs:
    kind=classes.get(resource.type)
    if kind=='AINF':
     header=struct.unpack_from('<7H',resource.data);self.groups[file,resource.id]=header
    if resource.data[:2]==b'BM':
     header=struct.unpack_from('<ii',resource.data,18);self.resources[file,(kind or'SICT').upper(),resource.id]=dict(type=resource.type,width=header[0],height=abs(header[1]),sha256=hashlib.sha256(resource.data).hexdigest())
  self.external={1:'ST_MASKS.DLL',3:'ST_VGA.DLL',5:'ST_SVGA.DLL'}
 def text(self,p):return bytes(self.u.mem_read(p,16)).split(b'\0')[0].decode()
 def hook(self,u,address,size,extra):
  n=self.traps.get(address)
  if not n and self.sb[6]<=address<self.sb[6]+len(self.shared.segs[5]['data']):return
  if n=='art:internal:27:4737':self.ret(self.case['model'])
  elif n=='art:internal:31:2240':self.ret(self.case['depth'])
  elif n=='tryfile':
   kind=self.args(3)[2];self.events.append(['fileKind',kind]);self.file=self.external[kind];self.u.mem_write(0x90012,struct.pack('<HH',0,0x9300));self.ret(1)
  elif n=='art:internal:1:3721':
   a=self.args(4);self.u.mem_write(a[2]+16*a[3],bytes(self.u.mem_read(a[0]+16*a[1],self.u.reg_read(self.reg.UC_X86_REG_CX))));self.ret(0,8)
  elif n=='art:internal:1:8886':
   a=self.args(4);dst=a[0]+16*a[1];src=a[2]+16*a[3];self.u.mem_write(dst,self.text(src).encode()+b'\0');self.ret()
  elif n in ['exists','get']:
   a=self.args(5);kind=self.text(a[2]+16*a[3]);self.events.append([n,kind,a[4]]);resource=self.resources.get((self.file,kind.upper(),a[4]))
   if n=='get':
    if not resource:raise RuntimeError(('Original selected missing resource',self.file,kind,a[4]))
    self.selected=dict(file=self.file,kind=kind,id=a[4],**resource);self.ret(0x95000000)
   else:self.ret(int(resource is not None))
  else:super().hook(u,address,size,extra)
 def run(self,c):
  self.case=c;self.events=[];self.selected=None;self.file=self.local_file;self.u.mem_write(0x90000,bytes(0x10000));self.u.mem_write(0xe0000,bytes(65536))
  def ptr(at,p):self.u.mem_write(at,struct.pack('<HH',p&15,p//16))
  ptr(0x90008,0x92000);ptr(0x9000c,0x91000);self.word(0x90010,c['base']);self.word(0x90016,-1);self.word(0x90024,c['local']);self.word(0x90034,c['vga']);self.word(0x91014,c['flags']);ptr(self.sb[54]+0x18,0x93000);ptr(0x93000,0x94000)
  for off,n in[(8,'get'),(32,'exists')]:self.u.mem_write(0x94000+off,struct.pack('<HH',*self.trap(n)))
  for i in range(6):self.word(0x90026+i*2,int(i+1 in self.external))
  args=[0,0x9000,c['base'],c['index'],c['mono']];self.u.mem_write(0xeff00,struct.pack('<'+'H'*(len(args)+2),0,0xf000,*args))
  for r,v in[(self.reg.UC_X86_REG_CS,self.sb[6]//16),(self.reg.UC_X86_REG_IP,0xe0c),(self.reg.UC_X86_REG_DS,self.bases[15]//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678)]:self.u.reg_write(r,v)
  self.u.emu_start(self.sb[6]+0xe0c,0xfffff,count=100000,timeout=1000000)
  assert self.u.reg_read(self.reg.UC_X86_REG_CS)==0xf000 and self.u.reg_read(self.reg.UC_X86_REG_SP)==0xff04 and self.u.reg_read(self.reg.UC_X86_REG_SI)==0x4321 and self.u.reg_read(self.reg.UC_X86_REG_DI)==0x5678,self.events
  return dict(events=self.events,depth=self.read(0x90016),kind=self.text(0x90018),selected=self.selected)

def fixture(source):
 o=SpockArtSelectorOracle(source);rows=[]
 for depth in[1,4,8]:
  for model in[2,3]:
   for vga in[0,1]:
    for mono in[0,1]:
     for file,base,index in [('SPOCK.AD',3270,6),('SPOCK.AD',3300,1),('ST_RESDB.DLL',3000,6)]:
      header=o.groups[file,base];case=dict(depth=depth,model=model,mono=mono,local=header[0],flags=header[6],base=base,index=index,vga=vga);rows.append(dict(input=case,output=o.run(case)))
 return dict(sourceHashes=o.files,routines=['AD_MOD6:094c cached-class lookup,0bb1 CacheImageInfo,0e0c GetArtResource','Original52 search paths and63 type/mask tables'],
  contracts=['Resolved original AINF header supplies class/local flags; actual6 chooses paths and resource request','Local resource Exists/Get use actual original availability and return original byte hashes/dimensions','External TryLoadFile is a declared existing-file service keyed to original AFIL1/3/5; no native DIB realization'],rows=rows)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
