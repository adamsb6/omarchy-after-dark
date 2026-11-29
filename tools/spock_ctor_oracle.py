#!/usr/bin/env python3
"""Execute original Spock constructors with explicit subordinate-object services.

Original table copying, placement, resource selection and RNG execute in bounded
private memory. Original constructors never load into the host operating system.
Sound loading, SpriteTree clearing and Flower construction are recorded contracts.
"""
import argparse
import json
from pathlib import Path
import struct
from spock_scan_oracle import SpockScanOracle,HASHES
from spock_horta_oracle import SpockHortaOracle

class SpockCtorOracle(SpockScanOracle,SpockHortaOracle):
    def __init__(self,source):
        super().__init__(source,(1,4,5,7,13,15));self.execute_segments=[1,4,5,7]
        for offset,name in [(0,'internal:4:0000'),(0x140a,'internal:4:140a'),(0xd49,'internal:4:0d49'),(0x10c2,'internal:4:10c2')]:self.traps[self.bases[4]+offset]=name
        del self.traps[self.bases[5]+0x2286]
        del self.traps[self.bases[5]+0x2985]
        pointer=self.trap('constructor-load-sound')
        self.u.mem_write(0x9a000,struct.pack('<HH',0,0x9b00));self.u.mem_write(0x9b000,struct.pack('<HH',0,0x9c00))
        for offset in [8,16]:self.u.mem_write(0x9c000+offset,struct.pack('<HH',*pointer))
    def hook(self,u,address,size,extra):
        name=self.traps.get(address)
        if name=='constructor-load-sound':
            args=self.args(4);cue=args[2]+args[3];self.events.append(['load-sound',cue]);self.ret(cue if self.input['soundAvailable'] else 0)
        elif name and '@XObject@0$bnew$qui' in name:
            size=self.args(1)[0];p=self.next_object;self.next_object+=(size+15)//16*16;self.u.mem_write(p,bytes(size));self.ret((p//16)<<16)
        elif name and '@Sprite@0$bctr$qv' in name:self.ret()
        elif name=='internal:3:0000':self.ret(0xd1000000)
        elif name=='internal:3:0166':
            a=self.args(11);self.set_rectangle(self.point(*a[9:11]),[0,0,50,24]);self.ret()
        elif name=='internal:3:0372':
            a=self.args(11);word=lambda v:(v+32768)%65536-32768;ix,iy=map(word,a[9:11]);self.horta_frames=[[w-2*ix,24-2*iy]for w in [50,46,48]];self.ret()
        elif name=='internal:3:0a96':
            a=self.args(5);w,h=self.horta_frames[a[4]];self.set_rectangle(self.point(*a[2:4]),[0,0,w,h]);self.ret()
        elif name in ['internal:3:0a6e','internal:3:0a82']:self.ret(0xd3000000 if name.endswith('a6e')else 0xd4000000)
        elif name and '@Sprite@0ISprite$' in name:self.ret()
        elif name and '@Background@0AddSprite$' in name:
            a=self.args(8);rect=self.rectangle(self.point(*a[6:8]));self.set_rectangle(self.point(*a[2:4])+0x28,rect);self.events.append(['add-horta',rect]);self.ret()
        elif name=='internal:3:0b0b':self.events.append(['mirror-bank',self.args(2)[0]-1000]);self.ret()
        elif name=='internal:4:0d49':self.events.append(['construct-prop']);self.ret(0xb0000000)
        elif name=='internal:4:10c2':
            args=self.args(7);points=[list(struct.unpack('<2h',self.u.mem_read(args[i]+16*args[i+1],4)))for i in [2,4]];self.events.append(['prop-start',*points,args[6]]);self.ret()
        elif name and '@XObject@0$bctr$qv' in name:self.ret()
        elif name=='_MoveData':
            a=self.args(6);self.u.mem_write(a[2]+16*a[3],bytes(self.u.mem_read(a[0]+16*a[1],a[4]+65536*a[5])));self.ret()
        elif name=='internal:4:140a':self.events.append(['construct-flower']);self.ret(0xb0000000)
        else:super().hook(u,address,size,extra)
    def run(self,state):
        self.input=state;self.events=[];self.next_object=0xb0000;self.horta_frames=[[50,24],[46,24],[48,24]]
        for segment,contents in self.initial.items():self.u.mem_write(self.bases[segment],contents)
        self.u.mem_write(0xe0000,bytes(65536));self.u.mem_write(0xa0000,bytes(2048));p=self.bases[13];ds=self.bases[15];obj=0xa0000
        for offset,value in {0x7a:state['current'],0x86:state.get('direction',0),0x80:state['x'],0x82:state['y'],0x84:state['present'],0x88:state['asyncCapable'],0x70:state['marginX'],0x72:state['marginY'],0x58:0,0x5a:0x9000}.items():self.word(p+offset,value)
        self.u.mem_write(ds+0x16fa,struct.pack('<4h',*state['viewport']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']))
        for i in range(7):self.word(p+i*4,1000+i)
        offset={'lyre':0x19a5,'meld':0xf56}.get(state.get('kind'),0)
        for register,value in [(self.reg.UC_X86_REG_DS,ds//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[7]//16),(self.reg.UC_X86_REG_IP,offset)]:self.u.reg_write(register,value)
        self.u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,0,0xa000));self.u.emu_start(self.bases[7]+offset,0xfffff,count=500000,timeout=1000000)
        if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original constructor execution/ABI limit')
        signed=lambda address:struct.unpack('<h',self.u.mem_read(address,2))[0];dword=lambda address:struct.unpack('<I',self.u.mem_read(address,4))[0]
        if state.get('kind')=='meld':
            child=self.read(obj+0x126)+16*self.read(obj+0x128);horta=self.read(obj+0x120)+16*self.read(obj+0x122)
            output=dict(seed=dword(ds+0x14f2),x=signed(p+0x80),y=signed(p+0x82),deadline=dword(p+0x7c),meldSound=self.read(p+0x34),scanSound=self.read(p+0x28),quoteSound=self.read(p+0x2c),events=self.events,
                phase=signed(obj+6),frame=signed(obj+4),departing=signed(obj+0x124),remaining=signed(obj+0x12a),scanActive=signed(obj+0x130),scanDeadline=dword(obj+0x12c))
            output['scan']={key:signed(child+off)for off,key in [(4,'pose'),(0x18e,'phase'),(0x190,'frame'),(0x192,'pulse'),(0x194,'remaining'),(0x19e,'quote'),(0x1a8,'propReturning'),(0x1aa,'propActive')]};output['scan'].update(scanDeadline=dword(child+0x196),propDeadline=dword(child+0x1a4))
            output['horta']={key:signed(horta+off)for off,key in [(0x62,'x'),(0x64,'y'),(0x66,'direction'),(0x68,'mode'),(0x6a,'frame'),(0x7a,'moving')]};output['horta'].update(rect=self.rectangle(horta+0x28),deadline=dword(horta+0x6e),motionDeadline=dword(horta+0x76))
            return output
        if state.get('kind')=='lyre':
            output=dict(seed=dword(ds+0x14f2),x=signed(p+0x80),y=signed(p+0x82),direction=signed(p+0x86),deadline=dword(p+0x7c),events=self.events,
                sounds=[self.read(p+0x28+i*4)for i in range(3)],lengths=[signed(obj+0xf0+i*2)for i in range(3)])
            for offset,key in [(4,'frame'),(6,'phase'),(0xe2,'phraseRow'),(0xe4,'phraseIndex'),(0xe6,'armSwung'),(0xe8,'headTurn'),(0xee,'propActive')]:output[key]=signed(obj+offset)
            return output
        output=dict(seed=dword(ds+0x14f2),x=signed(p+0x80),y=signed(p+0x82),deadline=dword(p+0x7c),scanSound=self.read(p+0x28),quoteSound=self.read(p+0x2c),events=self.events)
        for offset,key in [(4,'pose'),(0x18e,'phase'),(0x190,'frame'),(0x192,'pulse'),(0x194,'remaining'),(0x19e,'quote'),(0x1a8,'propReturning'),(0x1aa,'propActive')]:output[key]=signed(obj+offset)
        for offset,key in [(0x196,'scanDeadline'),(0x1a4,'propDeadline')]:output[key]=dword(obj+offset)
        output['tables']=[list(struct.unpack('<'+str(n//2)+'h',self.u.mem_read(obj+offset,n)))for offset,n in [(6,98),(0x68,98),(0xca,196)]]
        return output


def fixture(source):
    oracle=SpockCtorOracle(source);rows=[]
    for seed in [0,1,2,3,42,1992,65535,0x12345678]:
        for present in [0,1]:
            for current in [2,3,8,12]:
                for soundAvailable in [False,True]:
                    state=dict(seed=seed,present=present,current=current,soundAvailable=soundAvailable,asyncCapable=1,x=320,y=120,viewport=[0,0,640,480],marginX=88,marginY=123,now=10000);rows.append(dict(input=state,output=oracle.run(state)))
    for viewport in [[10,20,650,500],[-100,-50,540,430],[0,0,192,160]]:
        for seed in [0,42,1992,65535]:
            state=dict(seed=seed,present=0,current=2,soundAvailable=True,asyncCapable=1,x=320,y=120,viewport=viewport,marginX=88,marginY=123,now=10000);rows.append(dict(input=state,output=oracle.run(state)))
    for seed in [0,1,2,42,1992,65535]:
        for present in [0,1]:
            for direction in [-1,0,1]:
                for soundAvailable in [False,True]:
                    state=dict(kind='lyre',seed=seed,present=present,current=4,direction=direction,soundAvailable=soundAvailable,asyncCapable=1,x=320,y=120,viewport=[0,0,640,480],marginX=88,marginY=123,now=10000);rows.append(dict(input=state,output=oracle.run(state)))
    for seed in [0,1,2,3,42,1992,65535,0x12345678]:
        for present in [0,1]:
            for soundAvailable in [False,True]:
                state=dict(kind='meld',seed=seed,present=present,current=3,direction=0,soundAvailable=soundAvailable,asyncCapable=1,x=320,y=120,viewport=[0,0,640,480],marginX=88,marginY=123,now=10000);rows.append(dict(input=state,output=oracle.run(state)))
    return dict(sourceHashes=HASHES,routine='SPOCK7:0000 scan,19a5 lyre and0f56 mind-meld constructors with original5:2286 placement and4:038b Horta; declared prop/raster/Sound services',rows=rows)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.write_text(json.dumps(fixture(args.source),separators=(',',':'))+'\n')
