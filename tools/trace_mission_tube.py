#!/usr/bin/env python3
"""Qualify original45 Scotty pose/flash timers with bounded private execution.

Uses the same hash-pinned NE sandbox as trace_mission_kirk. Original45 and1
instructions execute. GDI and46's deterministic background toggles are trapped;
there are no RNG calls in46. This qualifies logical controller/selector/timer
state, not the electrical-effect raster, palette manager or the master timeline.
"""
import argparse
import hashlib
import json
from pathlib import Path
from trace_mission_kirk import probe
from adstartrek_actors import SOURCE_HASHES

FIELDS=['baseMode','initialized','head','arm','sleeve','headPhase','armPhase','headSteps','armSteps',
    'headDeadline','armDeadline','flashPhase','flashSteps','flashDeadline','paletteSwapped','paletteDeadline','randomCalls']


def suite_inputs():
    randoms=[0,8192,16384,24576,32767]
    suites={}
    suites['initialize']=[dict(method='tubeTick',initialized=i,baseMode=m,rawRandom=r)
        for i in [0,1] for m in range(10) for r in randoms]
    suites['head']=[dict(method='tubeTick',headPhase=p,head=h,headSteps=s,headDeadline=d,rawRandom=r)
        for p in range(3) for h in range(5) for s in range(5) for d in [999,1000,1001] for r in randoms]
    suites['arm']=[dict(method='tubeTick',armPhase=p,arm=a,armSteps=s,sleeve=v,armDeadline=d,rawRandom=r)
        for p in range(3) for a in range(4) for s in range(7) for v in [0,1] for d in [999,1000,1001] for r in randoms]
    suites['flash']=[dict(method='tubeTick',flashPhase=p,flashSteps=s,paletteSwapped=v,flashDeadline=d,paletteDeadline=e,rawRandom=r)
        for p in range(3) for s in range(7) for v in [0,1] for d in [999,1000,1001] for e in [999,1000,1001] for r in randoms]
    suites['coupled']=[dict(method='tubeTick',headPhase=h,armPhase=a,flashPhase=f,head=p,arm=q,paletteSwapped=v,
        headSteps=2,armSteps=2,flashSteps=4,headDeadline=999,armDeadline=999,flashDeadline=999,paletteDeadline=999,rawRandom=r)
        for h in range(3) for a in range(3) for f in range(3) for p in range(5) for q in range(4) for v in [0,1] for r in randoms]
    return suites


def summarize(result):
    values=[[row['output'][name] for name in FIELDS] for row in result['rows']]
    return dict(cases=len(values),fields=FIELDS,sha256=hashlib.sha256(json.dumps(values,separators=(',',':')).encode()).hexdigest())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path)
    parser.add_argument('--output',type=Path,required=True);options=parser.parse_args()
    result=dict(sourceSha256=SOURCE_HASHES['MISSION.AD'],
        suites={name:summarize(probe(options.source,rows)) for name,rows in suite_inputs().items()})
    options.output.write_text(json.dumps(result,indent=2)+'\n')
