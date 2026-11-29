#!/usr/bin/env python3
"""Execute bounded original1992 Kirk pose/guard routines in private memory.

Optional Unicorn is needed only to regenerate the fixtures. Original NE inputs
are SHA-pinned. Windows is never loaded: image selection, screen invalidation,
clock and background effect calls are explicit traps; unknown calls, interrupts
and instruction limits fail. The actual15/16/18/19/21/26 controller instructions
and original1 arithmetic/RNG execute. trace_mission_tube reuses the sandbox for
original45, trapping46 drawing/palette calls. This does not qualify the whole camera or
its audio director. An input is a JSON array of method/state/clock dictionaries.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from ne16 import NE
from adstartrek_actors import SOURCE_HASHES


def suite_inputs():
    suites={}
    suites['next']=[dict(method='next',pose=p,previous=v,baseMode=m,chance=c,rawRandom=r)
        for p in range(1,22) for m in range(10) for v in range(22) for c in [0,1] for r in [0,8192,16384,24576]]
    suites['initialize']=[dict(method='initialize',pose=p,previous=v,baseMode=m,chance=c,rawRandom=16384)
        for p in range(1,22) for v in [0,1,2,4,10,12,13] for m in [0,2,7] for c in [0,1]]
    suites['effects']=[dict(method=method,pose=p,previous=2,baseMode=m,effect=e,nomadPresent=n,
        nomadStart=1000,nomadEnd=2000,now=t,rawRandom=0)
        for method in ['initialize','next'] for p in [1,10,12,13,15,21]
        for m in [0,2,7] for e in range(3) for n in [0,1] for t in [999,1000,1001,1999,2000,2001]]
    suites['headReady']=[dict(method='headReady',head=p) for p in range(15)]
    suites['blocked']=[dict(method='blocked',pose=p,baseMode=m,subphase=s,chance=c,blink=b)
        for p in range(22) for m in range(10) for s in range(3) for c in [0,1] for b in [0,1]]
    suites['done']=[dict(method='done',nomadPresent=n,nomadPointer=p,embeddedNomadDone=d,
        now=t,duration=500,nomadDeadline=1000,start=0)
        for n in [0,1] for p in [0,1] for d in [0,1] for t in [499,500,501,999,1000,1001]]
    suites['done'] += [dict(method='done',now=t,start=0xfffffff0,duration=d)
        for t in [0,15,16,17,0xffffffef,0xfffffff0,0xffffffff] for d in [0,31,32,0xffffffff]]
    # These isolate15's pose/voice/blink branch: all background timers are
    # in the future and embedded Nomad is absent. The complete director and
    # background display RNG are deliberately not claimed by this fixture.
    components=[[2,0,0],[1,0,0],[0,0,0],[3,0,0],[4,0,0],[5,0,0],
        [9,1,6],[9,1,7],[9,1,9],[7,1,3],[6,1,3],[8,1,3],[9,1,3],
        [9,1,8],[9,1,4],[9,1,5],[10,0,0],[11,1,1],[12,1,2],[13,1,3],[14,1,1]]
    suites['tick']=[dict(method='tick',pose=p,previous=v,baseMode=m,subphase=s,
        head=components[p-1][0],torso=components[p-1][1],arm=components[p-1][2],
        deadline=d,blinkDeadline=b,blink=blink,chance=chance,rawRandom=r)
        for p,v in [(1,0),(2,1),(4,1),(7,8),(10,2),(13,20),(17,4),(18,17),(19,18),(21,19),(20,21)]
        for m in [0,1,2,3,4,5,6,7,8,9] for s in range(3) for d,b in [(999,2000),(1000,2000),(1001,2000),(999,999),(999,1000)]
        for blink,chance in [(0,0),(1,1)] for r in [0,16384]]
    return suites


def summarize(result):
    method=result['rows'][0]['input']['method']
    fields=['head','torso','arm','effect','baseMode','pose','previous','subphase','chance','blink','deadline','blinkDeadline','eyesVisible','mouthVisible','randomCalls'] if method=='tick' else ['value','head','torso','arm','effect','baseMode','randomCalls'] if method in ['initialize','next'] else ['value']
    def normalized(row):
        value=row['output']
        if 'rejected' in value:return None
        return [value[name] for name in fields]
    values=[normalized(row) for row in result['rows']]
    return dict(cases=len(values),accepted=sum(value is not None for value in values),
        normalizedFields=fields,
        sha256=hashlib.sha256(json.dumps(values,separators=(',',':')).encode()).hexdigest())


def probe(source, inputs):
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_CODE, UC_HOOK_INTR
    from unicorn.x86_const import (UC_X86_REG_AX, UC_X86_REG_DX, UC_X86_REG_CS,
        UC_X86_REG_IP, UC_X86_REG_SP, UC_X86_REG_SS, UC_X86_REG_BP,
        UC_X86_REG_DS, UC_X86_REG_DI)
    for name, expected in [('MISSION.AD', SOURCE_HASHES['MISSION.AD']),
        ('AD_MOD.DLL', 'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306')]:
        if hashlib.sha256((source/name).read_bytes()).hexdigest() != expected:
            raise ValueError('Unqualified original ' + name)
    module, library = NE(source/'MISSION.AD'), NE(source/'AD_MOD.DLL')
    cpu = Uc(UC_ARCH_X86, UC_MODE_16); cpu.mem_map(0, 0x100000)
    bases=[]; address=0x10000
    for segment in module.segs:
        bases.append(address); cpu.mem_write(address, segment['data'])
        address += (len(segment['data'])+31)//16*16
    base=lambda n: bases[n-1]
    pointer=lambda p: (p&15, p>>4)
    word=lambda p,n: cpu.mem_write(p, struct.pack('<H', n&65535))
    dword=lambda p,n: cpu.mem_write(p, struct.pack('<I', n&0xffffffff))
    read=lambda p: struct.unpack('<H',cpu.mem_read(p,2))[0]
    traps={}; imported={}
    def trap(name):
        if name not in imported:
            imported[name]=0x100+len(imported)*8
            traps[0xf0000+imported[name]]=name
        return imported[name],0xf000
    for number,segment in enumerate(module.segs,1):
        if not segment['flags']&0x100: continue
        at=segment['offset']+segment['size']; count=module.u16(at)
        for i in range(count):
            width,kind,offset,_,_=struct.unpack_from('<BB3H',module.b,at+2+8*i)
            target=module.relocs[number-1][offset]
            if target[0]=='internal': resolved=(target[2],base(target[1])//16)
            elif target[0]=='entry':
                s,o=module.entries[target[1]]; resolved=(o,base(s)//16)
            elif target[0]=='ordinal':
                name=library.names.get(target[2],str(target)) if target[1]=='AD_MOD' else str(target)
                resolved=trap(name)
            elif target[0]=='osfixup': continue
            else: raise ValueError(target)
            visited=set()
            while offset!=65535:
                if offset in visited: raise ValueError('Relocation cycle')
                visited.add(offset)
                if width==2: word(base(number)+offset,resolved[1])
                elif width==3: cpu.mem_write(base(number)+offset,struct.pack('<2H',*resolved))
                elif width==5: word(base(number)+offset,resolved[0])
                else: raise ValueError(width)
                if kind&4: break
                offset=struct.unpack_from('<H',segment['data'],offset)[0]
    obj,head,torso,arm,mouth,eyes,nomad,vtable=range(0x90000,0x91000,0x200)
    labels={head:'head',torso:'torso',arm:'arm',mouth:'mouth',eyes:'eyes'}
    traps[base(20)+0x3da]='select'
    traps[base(20)+0x240]='initialize-part'
    for offset in [0x1a1c,0x1a3f]: traps[base(17)+offset]='background-'+hex(offset)
    for s,o in [(55,0),(55,0x40),(1,0xcdc)]:traps[base(s)+o]='exception-context'
    current={}; events=[]; rng_calls=0; window_end=None; window_stopped=False
    def args():
        p=cpu.reg_read(UC_X86_REG_SS)*16+cpu.reg_read(UC_X86_REG_SP)+4
        return struct.unpack('<14H',cpu.mem_read(p,28))
    def ret(value=0):
        sp=cpu.reg_read(UC_X86_REG_SP);p=cpu.reg_read(UC_X86_REG_SS)*16+sp
        off,seg=struct.unpack('<2H',cpu.mem_read(p,4))
        cpu.reg_write(UC_X86_REG_SP,sp+4);cpu.reg_write(UC_X86_REG_AX,value&65535)
        cpu.reg_write(UC_X86_REG_DX,(value>>16)&65535)
        cpu.reg_write(UC_X86_REG_CS,seg);cpu.reg_write(UC_X86_REG_IP,off)
    def hook(_,address,size,__):
        nonlocal rng_calls,window_stopped
        if address==window_end: window_stopped=True;cpu.emu_stop();return
        if address==0xf0000: cpu.emu_stop();return
        name=traps.get(address)
        if address==base(1)+0x41d:
            rng_calls+=1
            if 'randomValues' in current:
                values=current['randomValues']
                if rng_calls>len(values):raise RuntimeError('Declared random tape exhausted')
                ret(values[rng_calls-1]);return
            if 'rawRandom' in current: ret(current['rawRandom']);return
        if name is None:
            if not any(base(s)<=address<base(s)+len(module.segs[s-1]['data']) for s in [1,15,16,17,18,19,21,26,27,45]):
                raise RuntimeError(('Forbidden original code',hex(address)))
            return
        a=args();p=a[0]+a[1]*16
        if name=='select':
            events.append([labels[p],a[2]])
            # Base20 stores selected index separately from subclass+7c.
            word(p+0x7a,a[2]);ret()
        elif name=='initialize-part':events.append(['initialize',labels[p],a[6]]);word(p+0x7a,a[6]);ret()
        elif name.startswith('background-'): events.append([name]);ret()
        elif name=='tube-palette-swap':events.append(['paletteSwap']);ret()
        elif 'GetMilliseconds' in name: ret(current.get('now',1000))
        elif name=='nomad-done': ret(current.get('embeddedNomadDone',False))
        elif name=='nomad-time':events.append(['nomadTime']);ret()
        elif name=='nomad-inside':ret(current.get('nomadInside',False))
        elif name=='nomad-sound-gate':events.append(['soundGate',a[0]]);ret()
        elif name=='rare-console-ctor':ret(0x92000000+sum(e[0]=='console' for e in events)*0x4000000)
        elif name=='rare-console-initialize':
            # Replace only image/background registration. Execute the entire
            # original17:1a8e grid initialization, including discarded RNG.
            sp=cpu.reg_read(UC_X86_REG_SP);stack=cpu.reg_read(UC_X86_REG_SS)*16+sp+4
            cpu.mem_write(stack,struct.pack('<4H',*pointer(p+0x6a),a[6],a[7]))
            events.append(['console',p,a[6],a[7] if a[7]<32768 else a[7]-65536])
            cpu.reg_write(UC_X86_REG_CS,base(17)//16);cpu.reg_write(UC_X86_REG_IP,0x1a8e)
        elif name=='rare-nomad-ctor':ret(nomad//16*65536)
        elif name=='rare-nomad-initialize':
            events.append(['nomadBounds',*struct.unpack('<4h',cpu.mem_read(a[4]+a[5]*16,8))]);ret()
        elif 'GetSoundLength' in name:ret(current.get('quoteLength',1000))
        elif 'XSoundDevice@0Play' in name:events.append(['quote']);ret()
        elif name in ['exception-context','canvas-open','canvas-close','background-initialize','background-bounds','sound-state'] or 'FARCATCH' in name or 'Invalidate' in name or 'Validate' in name: ret()
        elif 'FARTHROW' in name: raise ValueError('Original rejected state: '+str(a[:2]))
        else: raise RuntimeError(('Untrapped original call',name,a[:6]))
    cpu.hook_add(UC_HOOK_CODE,hook)
    cpu.hook_add(UC_HOOK_INTR,lambda *a: (_ for _ in ()).throw(RuntimeError('Original interrupt')))
    def call(segment,offset,arguments):
        cpu.mem_write(0xeff00,struct.pack('<'+'H'*(len(arguments)+2),0,0xf000,*arguments))
        for reg,value in [(UC_X86_REG_SS,0xe000),(UC_X86_REG_SP,0xff00),(UC_X86_REG_BP,0),
            (UC_X86_REG_CS,base(segment)//16),(UC_X86_REG_IP,offset)]:cpu.reg_write(reg,value)
        cpu.emu_start(base(segment)+offset,0xfffff,count=300000,timeout=100000)
        if cpu.reg_read(UC_X86_REG_CS)!=0xf000: raise RuntimeError('Original instruction/time limit')
        return cpu.reg_read(UC_X86_REG_AX)+(cpu.reg_read(UC_X86_REG_DX)<<16)
    def window(segment,start,end):
        nonlocal window_end,window_stopped
        # Execute an explicitly bounded basic-block range inside the real
        # function's frame; branch targets and arithmetic remain original.
        window_end=base(segment)+end;window_stopped=False
        frame=0xef000
        cpu.mem_write(frame-0x100,bytes(0x200))
        cpu.mem_write(frame+6,struct.pack('<2H',*pointer(obj)))
        dword(frame-6,current.get('now',1000))
        word(frame+0xa,7);word(frame+0xc,0)
        for reg,value in [(UC_X86_REG_SS,0xe000),(UC_X86_REG_SP,0xef00),(UC_X86_REG_BP,0xf000),
            (UC_X86_REG_DS,base(130)//16),(UC_X86_REG_DI,0),
            (UC_X86_REG_CS,base(segment)//16),(UC_X86_REG_IP,start)]:cpu.reg_write(reg,value)
        cpu.emu_start(base(segment)+start,0xfffff,count=300000,timeout=100000)
        window_end=None
        if not window_stopped:raise RuntimeError('Original range instruction/time limit')
    rows=[]
    for current in inputs:
        cpu.mem_write(obj,bytes(0x1000));events=[];rng_calls=0
        for offset,p in [(0x52,torso),(0x56,head),(0x5a,arm)]:cpu.mem_write(obj+offset,struct.pack('<2H',*pointer(p)))
        for offset,p in [(0x7e,mouth),(0x82,eyes)]:cpu.mem_write(head+offset,struct.pack('<2H',*pointer(p)))
        word(head+0x7c,current.get('head',2));word(torso+0x7c,current.get('torso',0));word(arm+0x7c,current.get('arm',0))
        for name,offset in dict(baseMode=6,pose=0x62,previous=0x64,subphase=0x66,effect=0x68,
            blink=0x94,chance=0x96,nomadPresent=0x9a).items():word(obj+offset,current.get(name,0))
        for name,offset in dict(duration=8,start=0x38,nomadDeadline=0x86,nomadStart=0x8a,nomadEnd=0x8e).items():dword(obj+offset,current.get(name,0))
        if current['method']=='tubeTick':
            #45 selects base20 parts directly: track their requested logical
            #selector, not Kirk's subclass+7c pose fields.
            canvas,canvas_vtable=0x91000,0x91200
            cpu.mem_write(obj+0x52,struct.pack('<2H',*pointer(canvas)))
            cpu.mem_write(canvas,struct.pack('<2H',*pointer(canvas_vtable)))
            for offset,name in [(0x44,'canvas-open'),(0x48,'canvas-close')]:cpu.mem_write(canvas_vtable+offset,struct.pack('<2H',*trap(name)))
            background,background_vtable=0x91400,0x91600
            cpu.mem_write(obj+0x56,struct.pack('<2H',*pointer(background)))
            cpu.mem_write(background,struct.pack('<2H',*pointer(background_vtable)))
            cpu.mem_write(background_vtable+4,struct.pack('<2H',*trap('background-initialize')))
            cpu.mem_write(obj+0x4a,struct.pack('<4h',0,0,640,480))
            traps[base(29)+0x247]='background-bounds';traps[base(30)+0xd9]='sound-state'
            for offset,p in [(0x60,head),(0x64,arm),(0x5c,eyes),(0x68,torso)]:cpu.mem_write(obj+offset,struct.pack('<2H',*pointer(p)))
            word(obj+0x5a,current.get('initialized',1));word(head+0x7a,current.get('head',0));word(arm+0x7a,current.get('arm',0));word(eyes+0x7a,current.get('sleeve',0))
            for name,offset,default in [('headSteps',0x6c,0),('armSteps',0x6e,0),('flashSteps',0x70,0),('flashPhase',0x72,0),
                ('arm',0x74,0),('head',0x76,0),('armPhase',0x78,2),('headPhase',0x7a,2),('paletteSwapped',0x88,0)]:word(obj+offset,current.get(name,default))
            for name,offset in dict(headDeadline=0x7c,armDeadline=0x80,flashDeadline=0x84,paletteDeadline=0x8a).items():dword(obj+offset,current.get(name,2000))
            for offset in [0x1dad,0x22eb,0x1de1,0x22b9]:traps[base(46)+offset]='background-'+hex(offset)
            traps[base(45)+0x10cc]='tube-palette-swap'
        if current['method']=='tick':
            canvas,canvas_vtable=0x91000,0x91200
            cpu.mem_write(obj+0x4a,struct.pack('<2H',*pointer(canvas)))
            cpu.mem_write(canvas,struct.pack('<2H',*pointer(canvas_vtable)))
            for offset,name in [(0x44,'canvas-open'),(0x48,'canvas-close')]:cpu.mem_write(canvas_vtable+offset,struct.pack('<2H',*trap(name)))
            for offset in [0x6e,0x76,0x7a,0x7e,0x82]:dword(obj+offset,0x7fffffff)
            for name,offset in dict(deadline=0x6a,blinkDeadline=0x72).items():dword(obj+offset,current.get(name,2000))
            word(eyes+0x7c,current.get('eyesVisible',0));word(mouth+0x7c,current.get('mouthVisible',0))
        if current.get('nomadPointer'):
            cpu.mem_write(obj+0x5e,struct.pack('<2H',*pointer(nomad)))
            cpu.mem_write(nomad,struct.pack('<2H',*pointer(vtable)))
            cpu.mem_write(vtable+0x30,struct.pack('<2H',*trap('nomad-done')))
            cpu.mem_write(vtable+0x28,struct.pack('<2H',*trap('nomad-time')))
        dword(base(130)+0x798,current.get('seed',1992))
        method=current['method'];parameters=[*pointer(obj)]
        routines=dict(initialize=(21,0),next=(21,0x89a),blocked=(15,0x185b),done=(15,0x17d6),headReady=(19,0x309),tick=(15,0x990),tubeTick=(45,0x63a))
        if method in ['initialize','next']:parameters += [current.get('now',1000)&65535,current.get('now',1000)>>16]
        if method=='headReady':parameters=[*pointer(head)]
        try:
            if method.startswith('rare'):
                word(obj+0x98,current.get('backgroundEffect',0))
                word(obj+0x9c,current.get('quotePlayed',0));word(obj+0x9e,current.get('postQuoteGate',0))
                word(base(130)+0x86a,current.get('sound',1))
                cpu.mem_write(base(93)+4,struct.pack('<2H',1,0) if current.get('soundDevice',True) else bytes(4))
                traps[base(24)+0x469]='nomad-inside';traps[base(27)+0x544]='nomad-sound-gate'
                if method=='rareConstruct':
                    word(base(62)+2,170);window(15,0x490,0x501)
                    result=dict(nomadPresent=read(obj+0x9a),backgroundEffect=read(obj+0x98),scratchHeight=read(base(62)+2),randomCalls=rng_calls)
                elif method=='rareInitialize':
                    window(15,0xc06,0xcfe)
                    result={name:struct.unpack('<I',cpu.mem_read(obj+offset,4))[0]for name,offset in dict(nomadDeadline=0x86,nomadStart=0x8a,nomadEnd=0x8e).items()}
                    result.update(randomCalls=rng_calls,quotePlayed=read(obj+0x9c),postQuoteGate=read(obj+0x9e))
                elif method=='rareTick':
                    window(15,0x139f,0x1541)
                    result=dict(events=events,nomadEnd=struct.unpack('<I',cpu.mem_read(obj+0x8e,4))[0],quotePlayed=read(obj+0x9c),postQuoteGate=read(obj+0x9e),randomCalls=rng_calls)
                elif method=='rareConsoles':
                    for offset in [0x1471,0x1ca2]:traps[base(17)+offset]='rare-console-ctor'
                    traps[base(17)+0x155c]='rare-console-initialize'
                    window(17,0x94a,0xa34)
                    result=dict(randomCalls=rng_calls,consoles=[dict(rows=e[2],color=e[3],grid=list(struct.unpack('<42h',cpu.mem_read(e[1]+0x6a,84))))for e in events if e[0]=='console'])
                elif method=='rareBounds':
                    cpu.mem_write(obj+0xa0,struct.pack('<4h',*current.get('bounds',[0,0,640,480])))
                    cpu.mem_write(nomad,struct.pack('<2H',*pointer(vtable)))
                    cpu.mem_write(vtable+0x24,struct.pack('<2H',*trap('rare-nomad-initialize')))
                    traps[base(28)]='rare-nomad-ctor'
                    window(15,0x5fb,0x67c);result=dict(events=events,randomCalls=rng_calls)
                elif method=='rareDisplay':
                    window(17,0xd0f,0xda2)
                    result=dict(randomCalls=rng_calls,slots=list(struct.unpack('<12h',cpu.mem_read(obj+0x94,24))))
                else:raise ValueError('Unknown bounded original range')
                rows.append(dict(input=current,output=result));continue
            value=call(*routines[method],parameters)
            if method!='initialize':value&=65535
            result=dict(value=value,head=read(head+0x7c),torso=read(torso+0x7c),arm=read(arm+0x7c),
                effect=read(obj+0x68),baseMode=read(obj+6),events=events,randomCalls=rng_calls)
            if method=='tick':
                for name,offset in dict(pose=0x62,previous=0x64,subphase=0x66,chance=0x96,blink=0x94).items():result[name]=read(obj+offset)
                for name,offset in dict(deadline=0x6a,blinkDeadline=0x72).items():result[name]=struct.unpack('<I',cpu.mem_read(obj+offset,4))[0]
                result['eyesVisible']=read(eyes+0x7c);result['mouthVisible']=read(mouth+0x7c)
            if method=='tubeTick':
                result={'baseMode':read(obj+6),'events':events,'randomCalls':rng_calls,'sleeve':read(eyes+0x7a)}
                for name,offset in dict(initialized=0x5a,headSteps=0x6c,armSteps=0x6e,flashSteps=0x70,flashPhase=0x72,
                    arm=0x74,head=0x76,armPhase=0x78,headPhase=0x7a,paletteSwapped=0x88).items():result[name]=read(obj+offset)
                for name,offset in dict(headDeadline=0x7c,armDeadline=0x80,flashDeadline=0x84,paletteDeadline=0x8a).items():result[name]=struct.unpack('<I',cpu.mem_read(obj+offset,4))[0]
        except ValueError as error:result=dict(rejected=str(error))
        rows.append(dict(input=current,output=result))
    references=dict(initialize='21:0000',next='21:089a',blocked='15:185b',done='15:17d6',headReady='19:0309',tick='15:0990',tubeTick='45:063a')
    references.update(rareConstruct='15:0490-0501',rareInitialize='15:0c06-0cfe',rareTick='15:139f-1541',rareConsoles='17:094a-0a34/1a8e',rareBounds='15:05fb-067c',rareDisplay='17:0d0f-0da2')
    return dict(sourceSha256=SOURCE_HASHES['MISSION.AD'],routines=sorted({references[row['input']['method']] for row in rows}),rows=rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path);parser.add_argument('input',type=Path,nargs='?')
    parser.add_argument('--suite',action='store_true',help='Regenerate compact hashes of every qualified controller/guard input')
    parser.add_argument('--output',type=Path,required=True);options=parser.parse_args()
    if options.suite:
        if options.input:parser.error('Choose an input file or the fixed suite')
        result=dict(sourceSha256=SOURCE_HASHES['MISSION.AD'],
            suites={name:summarize(probe(options.source,rows)) for name,rows in suite_inputs().items()})
    else:
        if not options.input:parser.error('An input file or --suite is required')
        result=probe(options.source,json.loads(options.input.read_text()))
    options.output.write_text(json.dumps(result,indent=2)+'\n')
