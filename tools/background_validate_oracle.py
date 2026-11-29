#!/usr/bin/env python3
"""Bounded original AD_MOD47 dirty-rectangle/list scheduling oracle.

Executes original47 Validate/ValidateRect,49 list traversal,51 dirty bookkeeping,
42 rectangle arithmetic and1 memcpy. Canvas and sprite virtual drawing calls are
recorded, not executed. This qualifies ordered draw dispatch and state changes,
not Windows raster output. The original file is never modified or executed by
the host OS. Requires optional Unicorn and the user's original1992 AD_MOD.DLL.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from ne16 import NE

SOURCE_SHA256='dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'


class BackgroundOracle:
    def __init__(self, source):
        from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_BLOCK, UC_HOOK_INTR
        from unicorn import x86_const
        self.reg=x86_const
        source=Path(source)
        if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA256:
            raise ValueError('Unqualified original AD_MOD.DLL')
        self.ne=NE(source); self.u=Uc(UC_ARCH_X86,UC_MODE_16)
        self.u.mem_map(0,0x100000)
        self.bases={segment:0x10000+i*0x10000 for i,segment in enumerate([1,42,47,49,51,63])}
        self.traps={}; self.services={}; self.heap=0x80000; self.events=[]; self.ids={}
        for segment,address in self.bases.items():self.u.mem_write(address,self.ne.segs[segment-1]['data'])
        for segment,address in self.bases.items():
            s=self.ne.segs[segment-1]
            if not s['flags']&0x100:continue
            table=s['offset']+s['size']
            for k in range(self.ne.u16(table)):
                width,kind,off,_,_=struct.unpack_from('<BB3H',self.ne.b,table+2+8*k)
                target=self.ne.relocs[segment-1][off]
                if target[0]=='entry':target=('internal',*self.ne.entries[target[1]])
                if target[0]=='internal':
                    destination=(target[2],self.bases[target[1]]//16) if target[1] in self.bases else self.trap(str(target))
                elif target[0]=='ordinal':destination=self.trap(str(target))
                elif target[0]=='osfixup':continue
                else:raise ValueError(target)
                at=off;visited=set()
                while at!=65535:
                    if at in visited:raise ValueError('Relocation cycle')
                    visited.add(at)
                    data={2:struct.pack('<H',destination[1]),3:struct.pack('<HH',*destination),5:struct.pack('<H',destination[0])}.get(width)
                    if data is None:raise ValueError(width)
                    self.u.mem_write(address+at,data)
                    if kind&4:break
                    at=struct.unpack_from('<H',s['data'],at)[0]
        self.canvas=self.alloc(4);self.canvas_table=self.alloc(256)
        self.putptr(self.canvas,self.canvas_table)
        for slot in range(0,256,4):self.u.mem_write(self.canvas_table+slot,struct.pack('<HH',*self.trap('canvas:'+str(slot))))
        self.sprite_table=self.alloc(36)
        for slot in range(0,36,4):self.u.mem_write(self.sprite_table+slot,struct.pack('<HH',*self.trap('sprite:'+str(slot))))
        self.u.mem_write(self.sprite_table+4,struct.pack('<HH',0x79c,self.bases[51]//16))
        self.background_table=self.alloc(16)
        for slot in range(0,16,4):self.u.mem_write(self.background_table+slot,struct.pack('<HH',*self.trap('background:'+str(slot))))
        self.bg=self.alloc(64);self.lst=self.alloc(16);self.region=self.alloc(8)
        self.putptr(self.bg,self.background_table);self.putptr(self.bg+4,self.canvas)
        self.putptr(self.bg+0x10,self.canvas);self.putptr(self.bg+0x20,self.region);self.putptr(self.bg+0x24,self.lst)
        self.sprite_ptrs=[self.alloc(96) for _ in range(8)]
        self.ids={p:i for i,p in enumerate(self.sprite_ptrs)}
        self.template=bytes(self.u.mem_read(0x80000,self.heap-0x80000))
        self.u.hook_add(UC_HOOK_BLOCK,self.hook)
        self.u.hook_add(UC_HOOK_INTR,lambda *_: (_ for _ in ()).throw(RuntimeError('Forbidden interrupt')))

    def alloc(self,size):
        p=self.heap;self.heap+=(size+15)//16*16
        if self.heap>=0xd0000:raise RuntimeError('Bounded heap exhausted')
        return p

    @staticmethod
    def pointer(p):return (p&15,p>>4) if p else (0,0)

    def putptr(self,p,value):self.u.mem_write(p,struct.pack('<HH',*self.pointer(value)))
    def word(self,p,value):self.u.mem_write(p,struct.pack('<H',value&65535))
    def rect(self,p):return list(struct.unpack('<4h',self.u.mem_read(p,8)))
    def putrect(self,p,value):self.u.mem_write(p,struct.pack('<4h',*value))
    def trap(self,name):
        if name not in self.services:
            offset=0x100+len(self.services)*8;self.services[name]=offset;self.traps[0xf0000+offset]=name
        return self.services[name],0xf000

    def args(self,n=10):
        return list(struct.unpack('<'+'H'*n,self.u.mem_read(self.u.reg_read(self.reg.UC_X86_REG_SS)*16+self.u.reg_read(self.reg.UC_X86_REG_SP)+4,n*2)))

    @staticmethod
    def linear(words,i=0):return words[i]+16*words[i+1]

    def ret(self):
        sp=self.u.reg_read(self.reg.UC_X86_REG_SP);base=self.u.reg_read(self.reg.UC_X86_REG_SS)*16
        off,seg=struct.unpack('<HH',self.u.mem_read(base+sp,4))
        for register,value in [(self.reg.UC_X86_REG_SP,sp+4),(self.reg.UC_X86_REG_AX,0),(self.reg.UC_X86_REG_DX,0),(self.reg.UC_X86_REG_CS,seg),(self.reg.UC_X86_REG_IP,off)]:self.u.reg_write(register,value)

    def hook(self,_,address,size,__):
        if address==0xf0000:self.u.emu_stop();return
        name=self.traps.get(address)
        if not name:
            if not any(base<=address<base+len(self.ne.segs[segment-1]['data']) for segment,base in self.bases.items()):raise RuntimeError(('Forbidden code',hex(address)))
            return
        ar=self.args()
        if name.startswith('canvas:'):pass
        elif name.startswith('sprite:'):
            slot=int(name.split(':')[1]);event=dict(kind='sprite',slot=slot,id=self.ids[self.linear(ar)])
            if slot in [12,24,32]:event['rect']=self.rect(self.linear(ar,4))
            self.events.append(event)
            if slot in [24,32]:
                # Preserve base Sprite restore/save flag side effects, while
                # the nested CopyPixels calls remain declared raster sinks.
                self.u.reg_write(self.reg.UC_X86_REG_CS,self.bases[51]//16)
                self.u.reg_write(self.reg.UC_X86_REG_IP,0xbda if slot==24 else 0xa7c)
                return
        elif name=='background:8':self.events.append(dict(kind='background',rect=self.rect(self.linear(ar,4))))
        elif name=='background:12':self.events.append(dict(kind='finish',rect=self.rect(self.linear(ar,4))))
        elif name=="('internal', 29, 329)":pass # XRegion.RectRegion has no scheduling side effects.
        elif name=="('internal', 31, 2018)":pass # CopyPixels: scheduling is already settled.
        else:raise RuntimeError(('Undeclared service',name))
        self.ret()

    def run(self,case):
        self.u.mem_write(0x80000,self.template);self.events=[]
        sprites=case['sprites'];count=len(sprites)
        if count>8:raise ValueError('At most8 bounded sprites')
        self.word(self.bg+0x1c,case['maximum'][0]);self.word(self.bg+0x1e,case['maximum'][1])
        self.word(self.bg+0x30,case.get('pending',1));self.word(self.bg+0x32,case.get('restore',0))
        self.putptr(self.lst+4,self.sprite_ptrs[0] if count else 0);self.putptr(self.lst+8,self.sprite_ptrs[count-1] if count else 0)
        for i,sprite in enumerate(sprites):
            p=self.sprite_ptrs[i];self.putptr(p,self.sprite_table)
            self.putptr(p+0x0c,self.bg)
            self.putptr(p+4,self.sprite_ptrs[i+1] if i+1<count else 0);self.putptr(p+8,self.sprite_ptrs[i-1] if i else 0)
            self.putrect(p+0x28,sprite['rect']);self.putrect(p+0x30,sprite.get('next',sprite['rect']))
            self.word(p+0x40,sprite['rect'][2]-sprite['rect'][0]);self.word(p+0x42,sprite['rect'][3]-sprite['rect'][1])
            self.putptr(p+0x38,self.canvas if sprite.get('saved',False) else 0)
            for field,offset in [('resize',0x44),('image',0x46),('move',0x48),('selected',0x4a),('hidden',0x4c),('restore',0x4e)]:self.word(p+offset,sprite.get(field,0))
        temporary=self.region
        for operation in case.get('operations',[]):
            p=self.sprite_ptrs[operation['id']];kind=operation['kind'];value=operation.get('value')
            functions={'move':0x5f8,'moveTo':0x79c,'image':0x465,'imageRect':0x48d,'mask':0x4f3,'maskRect':0x51b,'invalidate':0xe6b}
            if kind not in functions:raise ValueError('Unknown bounded sprite operation')
            words=list(self.pointer(p))
            if kind=='move':words.extend(value)
            elif kind in ['moveTo','imageRect','maskRect']:self.putrect(temporary,value);words.extend(self.pointer(temporary))
            elif kind in ['image','mask']:words.extend(self.pointer(self.canvas))
            self.call(51,functions[kind],words)
        if 'request' in case:
            request=case['request'];self.putrect(temporary,request['rect'])
            excluded=self.sprite_ptrs[request['exclude']] if request.get('exclude') is not None else 0
            self.call(47,0x701,[*self.pointer(self.bg),*self.pointer(temporary),*self.pointer(excluded),request.get('drawExcluded',0)])
        else:self.call(47,0xb23,list(self.pointer(self.bg)))
        result=[]
        for i in range(count):
            p=self.sprite_ptrs[i]
            result.append(dict(rect=self.rect(p+0x28),next=self.rect(p+0x30),size=list(struct.unpack('<2h',self.u.mem_read(p+0x40,4))),flags=list(struct.unpack('<6H',self.u.mem_read(p+0x44,12)))))
        return dict(events=self.events,sprites=result,pending=struct.unpack('<H',self.u.mem_read(self.bg+0x30,2))[0])

    def call(self,segment,offset,words):
        stack=struct.pack('<HH',0,0xf000)+struct.pack('<'+'H'*len(words),*(word&65535 for word in words))
        self.u.mem_write(0xeff00,stack)
        for register,value in [(self.reg.UC_X86_REG_CS,self.bases[segment]//16),(self.reg.UC_X86_REG_IP,offset),(self.reg.UC_X86_REG_SS,0xe000),(self.reg.UC_X86_REG_SP,0xff00),(self.reg.UC_X86_REG_BP,0),(self.reg.UC_X86_REG_SI,0x1357),(self.reg.UC_X86_REG_DI,0x2468),(self.reg.UC_X86_REG_EFLAGS,0x202)]:self.u.reg_write(register,value)
        self.u.emu_start(self.bases[segment]+offset,0,timeout=1000000,count=1000000)
        if self.u.reg_read(self.reg.UC_X86_REG_CS)!=0xf000:raise RuntimeError('Instruction/time bound reached')
        if self.u.reg_read(self.reg.UC_X86_REG_SP)!=0xff04 or self.u.reg_read(self.reg.UC_X86_REG_SI)!=0x1357 or self.u.reg_read(self.reg.UC_X86_REG_DI)!=0x2468:raise RuntimeError('Original ABI/callee-save violation')


def cases():
    """Fixed adversarial layouts plus deterministic valid/inert dirty flag mixtures."""
    import random
    rng=random.Random(1992)
    result=[]
    for maximum in [[64,64],[180,82],[640,480]]:
        for restore in [0,1]:
            for index in range(180):
                sprites=[]
                for i in range(index%7):
                    x=rng.randrange(-100,650);y=rng.randrange(-100,500);w=rng.choice([0,1,22,46,62,82,180]);h=rng.choice([0,1,22,46,82])
                    rect=[x,y,x+w,y+h];dx=rng.choice([-300,-2,0,1,30,250]);dy=rng.choice([-100,0,1,80])
                    sprites.append(dict(rect=rect,next=[x+dx,y+dy,x+w+dx,y+h+dy],move=rng.randrange(2),resize=rng.randrange(2),image=rng.randrange(2),hidden=int(index%23==0),restore=rng.randrange(2),saved=rng.randrange(2)))
                result.append(dict(maximum=maximum,restore=restore,pending=int(index%17!=0),sprites=sprites))
    # Adjacent-small dirty objects must merge; separated middle object prevents
    # the outer cursor from skipping another candidate that fits the first box.
    for positions in [[0,30,60],[0,500,20],[0,20,500],[0,500,600],[0,0,0]]:
        result.append(dict(maximum=[100,100],sprites=[dict(rect=[x,10,x+20,30],image=1) for x in positions]))
    for i in range(240):
        sprites=[dict(rect=[x,100,x+62,122]) for x in [10,80,500]];operations=[]
        for j in range(i%8+1):
            index=rng.randrange(3);kind=rng.choice(['move','moveTo','image','imageRect','mask','maskRect','invalidate'])
            operation=dict(id=index,kind=kind)
            if kind=='move':operation['value']=rng.choice([[0,0],[1,0],[-100,2],[0,200]])
            elif kind in ['moveTo','imageRect','maskRect']:operation['value']=rng.choice([[10,100,72,122],[60,200,115,255],[500,-50,562,-28]])
            operations.append(operation)
        result.append(dict(maximum=[180,82],pending=0,restore=i%2,sprites=sprites,operations=operations))
    for i in range(192):
        sprites=[dict(rect=[x,100,x+62,122],next=[x+10,101,x+72,123],move=i%2,image=int(i%3==0),selected=int((i>>j)&1),restore=int(i%5==0)) for j,x in enumerate([10,40,80])]
        result.append(dict(maximum=[180,82],pending=i%2,restore=int(i%3==0),sprites=sprites,
                           request=dict(rect=[[0,0,640,480],[25,100,90,120],[1000,1000,1010,1010]][i%3],exclude=(i//3)%4 if (i//3)%4<3 else None,drawExcluded=(i//12)%2)))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
    options=parser.parse_args();oracle=BackgroundOracle(options.source)
    rows=[dict(input=case,output=oracle.run(case)) for case in cases()]
    options.output.write_text(json.dumps(dict(schema=1,sourceSha256=SOURCE_SHA256,contract='Original AD_MOD47/49/51/42 dirty scheduling; virtual drawing recorded only.',cases=rows),separators=(',',':'))+'\n')


if __name__=='__main__':main()
