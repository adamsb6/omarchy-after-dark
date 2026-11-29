#!/usr/bin/env python3
"""Execute original Spock initialization regions with declared sound services.

The two bounded regions load the original transporter cue and initialize scene
fields/history/figure clearing. Surrounding allocation/palette/canvas setup and
Windows host seed initialization are excluded, not silently emulated.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_director_oracle import SpockDirectorOracle,HASHES

class SpockInitializeOracle(SpockDirectorOracle):
 def __init__(self,source):
  super().__init__(source,(1,4,5,13,15));self.execute_segments=[1,4,5]
  self.u.mem_write(0x9a000,struct.pack('<HH',0,0x9b00));self.u.mem_write(0x9b000,struct.pack('<HH',0,0x9c00));self.u.mem_write(0x9c008,struct.pack('<HH',*self.trap('initialize-load-sound')))
 def hook(self,u,address,size,extra):
  if address==self.stop_at:self.u.emu_stop();return
  name=self.traps.get(address)
  if name=='initialize-load-sound':
   a=self.args(4);self.cue=a[2]+a[3];self.events.append(['load-sound',self.cue]);self.ret(self.cue if self.input['soundAvailable']else 0)
  elif name and 'AsynchCapable' in name:self.ret(self.input['asyncCapable'])
  else:super().hook(u,address,size,extra)
 def region(self,start,end):
  self.stop_at=self.bases[5]+end
  for r,v in[(self.reg.UC_X86_REG_CS,self.bases[5]//16),(self.reg.UC_X86_REG_IP,start),(self.reg.UC_X86_REG_DS,self.bases[15]//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00)]:self.u.reg_write(r,v)
  self.u.emu_start(self.bases[5]+start,0xfffff,count=10000,timeout=1000000)
  if self.u.reg_read(self.reg.UC_X86_REG_CS)!=self.bases[5]//16 or self.u.reg_read(self.reg.UC_X86_REG_IP)!=end or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff00:raise RuntimeError('Initialization region instruction/ABI limit')
 def run(self,state):
  self.input=state;self.events=[];self.stop_at=-1;p=self.bases[13]
  for seg,blob in self.initial.items():self.u.mem_write(self.bases[seg],blob)
  self.u.mem_write(0xe0000,bytes([state['fill']])*65536);self.u.mem_write(0x90000,bytes([state['fill']])*1024);self.u.mem_write(p,bytes([state['fill']])*len(self.initial[13]));self.u.mem_write(p+0x58,struct.pack('<HH',0,0x9000));self.u.mem_write(p+0x50,struct.pack('<HH',0,0x9700));self.u.mem_write(self.bases[15]+0x14f2,struct.pack('<I',state['seed']))
  self.region(0x622,0x658);self.region(0xa73,0xb48)
  s=lambda a:struct.unpack('<h',self.u.mem_read(a,2))[0];d=lambda a:struct.unpack('<I',self.u.mem_read(a,4))[0]
  return dict(transportSound=self.read(p+0x22),asyncCapable=s(p+0x88),current=s(p+0x7a),previous=s(p+0x78),x=s(p+0x80),y=s(p+0x82),deadline=d(p+0x7c),suppress=s(0x900da),direction=s(p+0x86),present=s(p+0x84),blocked=s(p+0x8c),drawingBlocked=s(p+0x8e),history=list(struct.unpack('<20h',self.u.mem_read(p+0xc4,40))),banks=list(struct.unpack('<10h',self.u.mem_read(0x900c6,20))),seed=d(self.bases[15]+0x14f2),events=self.events)

def fixture(source):
 o=SpockInitializeOracle(source);rows=[]
 for fill in[0,0x55,0xa5,0xff]:
  for asyncCapable in[0,1]:
   for soundAvailable in[False,True]:
    for seed in[0,42,1992,0xffffffff]:
     state=dict(fill=fill,asyncCapable=asyncCapable,soundAvailable=soundAvailable,seed=seed);rows.append(dict(input=state,output=o.run(state)))
 return dict(sourceHashes=HASHES,regions=['SPOCK5:0622–0658 original1900+0 sound load','SPOCK5:0a73–0b48 capability/current/previous/clear/position/clock/facing/flags/history, including actual4:0000'],contracts=['Sound handle represented by cueID iff loading succeeds; not a native pointer identity','Explicit incoming memory fills and caller seed; no surrounding allocator/palette/canvas or Windows seed-initialization proof'],rows=rows)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
