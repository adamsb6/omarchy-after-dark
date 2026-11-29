#!/usr/bin/env python3
"""Execute original MME flags and Windows memory-sound replacement prefixes.

Optional dependency: Unicorn. The supplied driver and optional Windows3.11 DLL
are SHA-256 pinned. Original code runs only in declared bounded ranges in private
1MiB memory; no original OS, driver or host API is called. Logging, locked sample
memory and WinMM calls have explicit in-memory contracts. The original compiler
stack allocator runs unmodified. Windows replacement stops before loading or
playing the next sample and records reset/close/free calls. Unknown code,
interrupts and instruction/time limits abort. Output contains command metadata,
never original executable bytes, recordings, sample data or guest framebuffers.
"""
import sys,json,struct,hashlib
from pathlib import Path
from ne16 import NE
from unicorn import Uc,UC_ARCH_X86,UC_MODE_16,UC_HOOK_CODE,UC_HOOK_INTR
from unicorn.x86_const import *
DRIVER_SHA='bc9716e190c5ced9fb4b2f36a82f813f9348303a58e3c185c02e2b634a30244b'
WINDOWS_SHA='4ba0b19b64b3de4e8c86a4412a8829741f25367d235f363e57508d9579094c86'

def engine(code,data):
 u=Uc(UC_ARCH_X86,UC_MODE_16);u.mem_map(0,0x100000);u.mem_write(0x10000,code);u.mem_write(0x80000,data)
 u.reg_write(UC_X86_REG_CS,0x1000);u.reg_write(UC_X86_REG_DS,0x8000);u.reg_write(UC_X86_REG_SS,0xe000);u.reg_write(UC_X86_REG_SP,0xff00)
 return u

def ar(u,n=8):return struct.unpack('<'+'H'*n,u.mem_read(0xe0000+u.reg_read(UC_X86_REG_SP)+4,n*2))
def ret(u,value=0,cleanup=0):
 sp=u.reg_read(UC_X86_REG_SP);ip,cs=struct.unpack('<HH',u.mem_read(0xe0000+sp,4));u.reg_write(UC_X86_REG_SP,sp+4+cleanup);u.reg_write(UC_X86_REG_AX,value&65535);u.reg_write(UC_X86_REG_DX,value>>16);u.reg_write(UC_X86_REG_CS,cs);u.reg_write(UC_X86_REG_IP,ip)
def word(u,address,value):u.mem_write(address,struct.pack('<H',value))
def call(u,offset,arguments,stop=None):
 u.reg_write(UC_X86_REG_IP,offset);u.mem_write(0xeff00,struct.pack('<'+'H'*(2+len(arguments)),0,0xf000,*arguments));u.emu_start(0x10000+offset,0xfffff,count=20000,timeout=1000000)
 if stop is None and u.reg_read(UC_X86_REG_CS)!=0xf000:raise RuntimeError('Original routine escaped or exceeded its bound')
 if stop is not None and u.reg_read(UC_X86_REG_IP)!=stop:raise RuntimeError('Original prefix did not reach its declared stop')

def driver(source,flags):
 p=source/'AD_MME.DRV'
 if hashlib.sha256(p.read_bytes()).hexdigest()!=DRIVER_SHA:raise ValueError('Unqualified original driver')
 m=NE(p);code=bytearray(m.segs[0]['data'])
 struct.pack_into('<HH',code,0x338,0xe2c,0x1000)
 for at,target in [(0x375,0x20),(0x392,0x30),(0x3a5,0x40)]:struct.pack_into('<HH',code,at,target,0xf000)
 u=engine(bytes(code),m.segs[1]['data']);word(u,0x80dd8,1);plays=[]
 def hook(_u,address,size,_):
  if address==0xf0000:u.emu_stop();return
  if address==0x10000:ret(u);return # logging contract
  if address==0xf0020:ret(u,0x90000000,2);return # GlobalLock of declared memory handle
  if address==0xf0030:plays.append(list(ar(u,3)));ret(u,1,6);return # dynamic sndPlaySound callback
  if address==0xf0040:ret(u,1,2);return # GlobalUnlock
  if not(0x1032a<=address<0x103b6 or 0x10e2c<=address<0x10e4e):raise RuntimeError(('Forbidden driver code',hex(address)))
 u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *args:(_ for _ in ()).throw(RuntimeError('Forbidden interrupt')))
 call(u,0x32a,[flags,1]);return dict(inputFlags=flags,sndPlaySoundCalls=plays,result=u.reg_read(UC_X86_REG_AX))

def reset(p,active,done,flags):
 if hashlib.sha256(p.read_bytes()).hexdigest()!=WINDOWS_SHA:raise ValueError('Unqualified original Windows sound system')
 m=NE(p);code=bytearray(m.segs[2]['data'])
 for at,target in[(0x3f0,0x10),(0x403,0x20),(0x40c,0x30),(0x415,0x40),(0x452,0x50)]:struct.pack_into('<HH',code,at,target,0xf000)
 u=engine(bytes(code),bytes(8192));word(u,0x8006e,2 if active else 0);word(u,0x80070,1 if active else 0)
 u.mem_write(0x801f6,struct.pack('<HH',0,0x9000 if active else 0));word(u,0x90010,int(done));events=[]
 def hook(_u,address,size,_):
  if address==0x1025b:u.emu_stop();return
  services={0xf0010:('waveOutReset',2),0xf0020:('waveOutUnprepareHeader',8),0xf0030:('waveOutClose',2),0xf0040:('header-free',2),0xf0050:('sound-free',2)}
  if address in services:
   name,cleanup=services[address];events.append(name);ret(u,0,cleanup);return
  if not(0x10229<=address<0x1025b or 0x103d0<=address<0x10458):raise RuntimeError(('Forbidden Windows prefix code',hex(address)))
 u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_INTR,lambda *args:(_ for _ in ()).throw(RuntimeError('Forbidden interrupt')))
 call(u,0x229,[flags,0,0x9a00],0x25b);return dict(active=active,done=done,flags=flags,events=events,waveHandle=struct.unpack('<H',u.mem_read(0x80070,2))[0])
def generate(source,mmsystem=None):
 out=dict(driverSha256=DRIVER_SHA,qualification='Bounded original driver flag construction; explicit locked-memory/logging/WinMM callback contracts, no OS calls or audio output.',
  driverCases=[driver(source,f)for f in[0,1,0x10,0x20,0x80,0x100,0x200,0x210,0x220,0xffff]])
 if mmsystem is not None:
  out.update(windowsSha256=WINDOWS_SHA,windowsCases=[reset(mmsystem,active,done,flags)for active,done in[(False,False),(True,False),(True,True)]for flags in[6,7]])
 return out


if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--mmsystem',type=Path);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
 result=generate(args.source,args.mmsystem);args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
 print(len(result['driverCases']),'original MME flag cases;',len(result.get('windowsCases',[])),'original Windows replacement prefixes')
