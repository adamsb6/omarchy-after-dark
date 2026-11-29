#!/usr/bin/env python3
"""Execute original Spock8:1640 phaser-position admission predicate only."""
import argparse
import json
from pathlib import Path
import struct
from spock_director_oracle import SpockDirectorOracle,HASHES

class SpockPhaserReadyOracle(SpockDirectorOracle):
 def __init__(self,source):
  super().__init__(source,(1,5,8,13,14,15));self.execute_segments=[8]
 def run(self,state):
  self.input=state;self.events=[]
  for seg,data in self.initial.items():self.u.mem_write(self.bases[seg],data)
  self.u.mem_write(0xe0000,bytes(65536));p=self.bases[13];ds=self.bases[15]
  for off,key in [(0x80,'x'),(0x82,'y'),(0x84,'present'),(0x86,'facing')]:self.word(p+off,state[key])
  self.u.mem_write(self.bases[14],struct.pack('<2h',*state['lastPhaserPoint']));self.u.mem_write(ds+0x16fa,struct.pack('<4h',*state['viewport']))
  for r,v in [(self.reg.UC_X86_REG_DS,ds//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[8]//16),(self.reg.UC_X86_REG_IP,0x1640)]:self.u.reg_write(r,v)
  self.u.mem_write(0xeff00,struct.pack('<2H',0,0xf000));self.u.emu_start(self.bases[8]+0x1640,0xfffff,count=50000,timeout=1000000)
  if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original phaser predicate execution/ABI limit')
  return self.u.reg_read(self.reg.UC_X86_REG_AX)

def fixture(source):
 o=SpockPhaserReadyOracle(source);rows=[]
 for viewport in [[0,0,640,480],[-100,-20,540,460],[10,20,650,500],[-32768,-32768,32767,32767]]:
  for x in [-32768,-100,0,49,50,149,150,151,489,490,491,640,32767]:
   for facing in [-1,0,1]:
    for present in [0,1]:
     for last in [[0,0],[x,120],[x,121]]:
      s=dict(x=x,y=120,facing=facing,present=present,lastPhaserPoint=last,viewport=viewport);rows.append(dict(input=s,output=o.run(s)))
 return dict(sourceHashes=HASHES,routine='SPOCK8:1640; source14 point is written by phaser constructor8:19eb–1a02',initialLastPhaserPoint=[0,0],rows=rows)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
