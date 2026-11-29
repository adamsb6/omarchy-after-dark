#!/usr/bin/env python3
"""Regenerate compact rare-Kirk fixtures by executing original NE branches.

The underlying sandbox hash-pins the user's binaries. Nomad motion/readiness,
sound length/play and bitmap registration are explicit contracts; the actual
15 choice/timer/guard instructions and17 grid RNG instructions execute. This
does not establish a complete background timer clock or native rare-scene RGB.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
from trace_mission_kirk import probe


def tape(seed):
    values=[]
    for _ in range(200):
        seed=(seed*1103515245+12345)&0xffffffff
        values.append((seed>>16)&32767)
    return values


def suites():
    result={}
    result['construct']=[dict(method='rareConstruct',randomValues=[a,b]) for a,b in itertools.product([0,1310,1311,32767],repeat=2)]
    result['consoles']=[dict(method='rareConsoles',randomValues=tape(seed)) for seed in [0,1,2,7,19,42,1992,65535]]
    result['display']=[dict(method='rareDisplay',randomValues=tape(seed)) for seed in [0,1,2,7,19,42,1992,65535]]
    result['bounds']=[dict(method='rareBounds',bounds=bounds)for bounds in [[0,0,640,480],[0,0,640,360],[10,20,810,620],[-640,0,0,480]]]
    result['initialize']=[dict(method='rareInitialize',randomValues=[a,b],sound=sound,quoteLength=length,now=1000)
        for a,b,sound,length in itertools.product([0,8192,16384,32767],[0,8192,16384,32767],[0,1],[0,1234,2700])]
    result['tick']=[dict(method='rareTick',nomadPresent=1,nomadPointer=1,embeddedNomadDone=done,
        quotePlayed=played,postQuoteGate=gate,backgroundEffect=effect,nomadInside=inside,soundDevice=device,
        baseMode=mode,pose=pose,blink=0,chance=0,subphase=1,nomadDeadline=1000,nomadStart=2000,nomadEnd=3000,now=now)
        for done,played,gate,effect,inside,device in itertools.product([0,1],repeat=6)
        for mode in [0,3,4,8] for pose in [1,13,14] for now in [999,1000,1001,1999,2000,2001,3000,3001]]
    return result


FIELDS=dict(construct=['nomadPresent','backgroundEffect','scratchHeight','randomCalls'],
    consoles=['consoles','randomCalls'],display=['slots','randomCalls'],bounds=['events','randomCalls'],
    initialize=['nomadDeadline','nomadStart','nomadEnd','quotePlayed','postQuoteGate','randomCalls'],
    tick=['events','nomadEnd','quotePlayed','postQuoteGate','randomCalls'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    result={}
    for name,inputs in suites().items():
        traced=probe(args.source,inputs)
        values=[[row['output'][field]for field in FIELDS[name]]for row in traced['rows']]
        result[name]=dict(cases=len(values),fields=FIELDS[name],sha256=hashlib.sha256(json.dumps(values,separators=(',',':')).encode()).hexdigest())
    args.output.write_text(json.dumps(dict(sourceSha256=traced['sourceSha256'],suites=result),indent=2)+'\n')
