#!/usr/bin/env python3
"""Original Lyre7 + flying prop4 inline, under explicit undefined-stack policy.

The source Start's uninitialized comparison is a supplied compatibility input.
All later source path/clock/pass and shared RNG instructions execute inline.
Drawing, look, sound and transport remain recorded services, not GDI pixels.
"""
import argparse
import copy
import json
from pathlib import Path
import struct
from spock_lyre_oracle import SpockLyreOracle,HASHES
from spock_lyre_prop_oracle import SpockLyrePropOracle
from spock_scan_oracle import SpockScanOracle
from spock_nomad_oracle import SpockNomadOracle

class SpockLyreGraphOracle(SpockLyreOracle,SpockLyrePropOracle):
    def __init__(self,source):
        SpockScanOracle.__init__(self,source,(1,4,5,7,13,15));self.execute_segments=[1,4,7]
        self.traps[self.bases[5]+0x232b]='part-center'
        self.traps[self.bases[4]]='internal:4:0000'
        for off in [0x10c2,0x11c0,0x13af]:self.traps.pop(self.bases[4]+off,None)
        from unicorn import UC_HOOK_MEM_WRITE
        self.u.hook_add(UC_HOOK_MEM_WRITE,self.sprite_write)
    def hook(self,u,address,size,extra):
        for off,label in [(0x11c0,'prop-step'),(0x13af,'prop-update'),(0x10c2,'prop-start')]:
            if address!=self.bases[4]+off:continue
            if label=='prop-start':
                a=self.args(7);points=[list(struct.unpack('<2h',self.u.mem_read(a[i]+16*a[i+1],4)))for i in [2,4]]
                self.events.append([label,*points,a[6]])
                direction=self.input['legacyDirection']
                if direction=='toward-target':direction=1 if points[1][0]>points[0][0]else -1
                if direction not in [-1,1]:raise ValueError('Explicit legacy comparison policy required')
                sp=u.reg_read(self.reg.UC_X86_REG_SP);self.word(0xe0000+sp-6,0 if direction==1 else 1);self.word(0xe0000+sp-10,1 if direction==1 else 0)
                self.startDirections.append(direction)
            else:self.events.append([label])
            return
        name=self.traps.get(address)
        if name in ['_ZeroBaseXRect','_SetXRect','move-sprite']or(name=='_OffsetXRect'and (self.args(2)[0]+16*self.args(2)[1])!=0x90096):
            SpockNomadOracle.hook(self,u,address,size,extra)
        else:SpockLyreOracle.hook(self,u,address,size,extra)
    def run(self,state):
        self.input=state;self.events=[];self.startDirections=[]
        for segment,contents in self.initial.items():self.u.mem_write(self.bases[segment],contents)
        self.u.mem_write(0xe0000,bytes(65536))
        for obj in [0x90000,0xa0000,0xb0000]:self.u.mem_write(obj,bytes(2048))
        p=self.bases[13];ds=self.bases[15];obj=0xa0000
        for offset,value in {0x7a:state['current'],0x80:state['x'],0x82:state['y'],0x84:state['present'],0x86:state['direction'],0x88:1,0x8c:int(state['blocked']),0x8e:int(state['drawingBlocked']),0x28:state['sounds'][0],0x2c:state['sounds'][1],0x30:state['sounds'][2],0x58:0,0x5a:0x9000}.items():self.word(p+offset,value)
        self.u.mem_write(p+0x7c,struct.pack('<I',state['deadline']));self.u.mem_write(ds+0x14f2,struct.pack('<I',state['seed']));self.u.mem_write(ds+0x16fa,struct.pack('<4h',0,0,state['width'],480))
        for destination,source,n in [(8,0x690,24),(0x20,0x6a8,24),(0x38,0x6c0,48),(0x68,0x6f0,28),(0x84,0x70c,14),(0x92,0x71a,80)]:self.u.mem_write(obj+destination,self.ne.segs[14]['data'][source:source+n])
        for offset,key in [(4,'frame'),(6,'phase'),(0xe2,'phraseRow'),(0xe4,'phraseIndex'),(0xe6,'armSwung'),(0xe8,'headTurn'),(0xee,'propActive')]:self.word(obj+offset,state[key])
        self.u.mem_write(obj+0xea,struct.pack('<HH',0,0xb000));self.u.mem_write(obj+0xf0,struct.pack('<3h',*state['lengths']));self.u.mem_write(0xb0062,struct.pack('<2h',*state['propPoint']))
        prop=state['prop'];self.put_rect(0xb0028,prop['rect']);self.u.mem_write(0xb0000,struct.pack('<HH',0,0x9300));self.u.mem_write(0xb008a,struct.pack('<HH',0,0x9400))
        self.u.mem_write(0x91000,struct.pack('<2h',*prop['path']['start']));self.u.mem_write(0x91010,struct.pack('<2h',*prop['path']['end']));self.u.mem_write(0x91020,struct.pack('<4h',*prop['viewport']))
        self.call(0x29d9,[0,0x9400,0,0x9100,0,0x9101,10,75,prop['path']['waves'],0,0x9102])
        for off,key in [(0x62,'x'),(0x64,'y'),(0x88,'remaining'),(0x8e,'direction')]:self.word(0xb0000+off,prop[key])
        for off,key in [(0x66,'deadline'),(0x84,'index')]:self.u.mem_write(0xb0000+off,struct.pack('<I',prop[key]))
        self.u.mem_write(0xb0090,struct.pack('<2h',*prop['start']));self.u.mem_write(0xb0094,struct.pack('<2h',*prop['target']))
        self.u.mem_write(0x90096,struct.pack('<4h',*state['armRect']))
        for offset,key in [(0x66,'headFrame'),(0xd8,'heldBank'),(0x74,'heldFrame')]:self.word(0x90000+offset,state[key])
        for register,value in [(self.reg.UC_X86_REG_DS,ds//16),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x4321),(self.reg.UC_X86_REG_DI,0x5678),(self.reg.UC_X86_REG_CS,self.bases[7]//16),(self.reg.UC_X86_REG_IP,0x1f11)]:self.u.reg_write(register,value)
        self.u.mem_write(0xeff00,struct.pack('<4H',0,0xf000,0,0xa000));self.u.emu_start(self.bases[7]+0x1f11,0xfffff,count=500000,timeout=1000000)
        if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000 or self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x4321 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x5678:raise RuntimeError('Original lyre execution/ABI limit')
        signed=lambda address:struct.unpack('<h',self.u.mem_read(address,2))[0];dword=lambda address:struct.unpack('<I',self.u.mem_read(address,4))[0]
        output=dict(result=self.u.reg_read(self.reg.UC_X86_REG_AX),current=self.read(p+0x7a),present=self.read(p+0x84),deadline=dword(p+0x7c),seed=dword(ds+0x14f2),events=self.events,armRect=list(struct.unpack('<4h',self.u.mem_read(0x90096,8))))
        for offset,key in [(4,'frame'),(6,'phase'),(0xe4,'phraseIndex'),(0xe6,'armSwung'),(0xe8,'headTurn'),(0xee,'propActive')]:output[key]=signed(obj+offset)
        for offset,key in [(0x66,'headFrame'),(0xd8,'heldBank'),(0x74,'heldFrame')]:output[key]=signed(0x90000+offset)
        s=signed;d=dword
        output['prop']=dict(x=s(0xb0062),y=s(0xb0064),remaining=s(0xb0088),direction=s(0xb008e),deadline=d(0xb0066),index=d(0xb0084),start=list(struct.unpack('<2h',self.u.mem_read(0xb0090,4))),target=list(struct.unpack('<2h',self.u.mem_read(0xb0094,4))),rect=self.rect(0xb0028),path=dict(start=list(struct.unpack('<2h',self.u.mem_read(0x94004,4))),end=list(struct.unpack('<2h',self.u.mem_read(0x94008,4))),waves=s(0x9401c)//128,steps=d(0x94014)))
        return output


def fixture(source):
    oracle=SpockLyreGraphOracle(source);starter=SpockLyrePropOracle(source);trajectories=[]
    base=dict(seed=1992,now=0,deadline=0,blocked=False,drawingBlocked=False,current=4,present=1,direction=-1,x=320,y=120,width=640,sounds=[1506,1507,1508],lengths=[3010,1580,940],phase=0,frame=0,phraseRow=0,phraseIndex=0,armSwung=0,headTurn=0,propActive=1,propPoint=[0,0],armRect=[-10,-10,10,10],headFrame=0,heldBank=-1,heldFrame=0)
    for seed in [0,42,1992]:
        for direction in [-1,1,'toward-target']:
            for passes in [1,3]:
                state=copy.deepcopy(base)|dict(seed=seed,legacyDirection=direction,phraseRow=seed%5)
                sd=direction if isinstance(direction,int)else -1
                prop=dict(operation='start',seed=seed,now=0,passes=passes,stackWords=[0,1]if sd==1 else[1,0],path=dict(start=[690,120],end=[314,205],waves=1),start=[690,120],target=[314,205],x=0,y=0,remaining=0,direction=0,deadline=0,index=0,rect=[640,480,666,535],viewport=[0,0,640,480])
                out=starter.run(prop);state['seed']=out.pop('seed');out.pop('events');state['prop']=out|dict(viewport=prop['viewport']);initial=copy.deepcopy(state);callbacks=[]
                for index in range(5000):
                    result=oracle.run(state);callbacks.append(result)
                    if result['current']==13:break
                    state=state|{k:v for k,v in result.items()if k not in ['result','events']}|dict(now=state['now']+25)
                    state['prop']['viewport']=[0,0,640,480];state['propPoint']=[state['prop']['x'],state['prop']['y']]
                else:raise RuntimeError('Original Lyre+prop graph did not complete within callback budget')
                trajectories.append(dict(initial=initial,callbacks=callbacks))
    return dict(sourceHashes=HASHES,contracts=['Original7 Lyre and4 flying-prop/path/sine run inline, sharing RNG','Source Start compares uninitialized stack words: supplied fixed/toward-target policy, not native selector evidence','Explicit post-constructor state, declared Sprite/sound/look/transport; no native pixels or idle cadence claim'],trajectories=trajectories)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.write_text(json.dumps(fixture(a.source),separators=(',',':'))+'\n')
