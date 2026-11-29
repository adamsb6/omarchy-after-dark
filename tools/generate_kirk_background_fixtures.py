#!/usr/bin/env python3
"""Regenerate Kirk background controller fixtures from user-owned originals.

Run with the same optional Unicorn-enabled Python used by the source oracle.
The oracle hash-checks both original executables; no original binary is copied.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path)
parser.add_argument('--output',type=Path,default=ROOT/'tests/fixtures/startrek-mission-kirk-background.json')
args=parser.parse_args()
actions=[dict(method='initialize',time=0)]
for time in range(20,6001,20):
    action=dict(method='clock',time=time)
    if 600<=time<1200:action.update(pose=14)
    if 1200<=time<1800:action.update(pose=8,subphase=0)
    if 1800<=time<2400:action.update(blink=1)
    if 2400<=time<3000:action.update(baseMode=3)
    actions.append(action)
actions += [dict(method=name,time=6000)for name in ['lamp1','lamp2','meter','console','star','tribble','enterprise','lamp1','lamp2']]
profiles=[]
with tempfile.TemporaryDirectory() as directory:
    path=Path(directory);inputs=path/'actions.json';output=path/'original.json'
    for seed in [0,1,42,1992]:
        for rare in [False,True]:
            inputs.write_text(json.dumps([a for a in actions if rare or a['method']!='tribble']))
            command=[sys.executable,str(ROOT/'tools/trace_mission_kirk_background.py'),str(args.source),
                '--width','640','--height','480','--seed',str(seed),'--actions',str(inputs),'--compact','--output',str(output)]
            if rare:command.append('--rare')
            subprocess.run(command,check=True)
            profiles.append(json.loads(output.read_text()))
args.output.write_text(json.dumps(dict(profiles=profiles),separators=(',',':'))+'\n')
