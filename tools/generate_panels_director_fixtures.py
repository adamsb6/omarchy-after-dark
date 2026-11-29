#!/usr/bin/env python3
"""Exercise original Ship Panels controls, deadlines and signed placements."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path)
parser.add_argument('--output',type=Path,default=ROOT/'tests/fixtures/panels-director.json');args=parser.parse_args()
seconds=[10,15,20,25,30,35,40,45,50,55,60,60,120,120,240,240,360,360,480,480,600]
actions=[dict(at=0),dict(at=14999),dict(at=15000),dict(at=15001)];clock=15001
for raw in range(101):
    clock+=1;actions.append(dict(at=clock,choice=raw%9,redraw=raw,caps=raw%4==0))
    clock+=seconds[raw//5]*1000-1;actions.append(dict(at=clock))
    clock+=1;actions.append(dict(at=clock))
    clock+=1;actions.append(dict(at=clock))
    clock+=1;actions.append(dict(at=clock,caps=True))
profiles=[]
with tempfile.TemporaryDirectory()as directory:
    inputs=Path(directory)/'actions.json';inputs.write_text(json.dumps(actions));output=Path(directory)/'source.json'
    for bounds in [[0,0,640,480],[0,0,640,360],[0,0,320,200],[-640,-480,640,480],[100,200,1380,1000]]:
        for seed in [0,1,42,1992]:
            subprocess.run([sys.executable,str(ROOT/'tools/trace_panels_director.py'),str(args.source),'--seed',str(seed),
                '--bounds',*map(str,bounds),'--actions',str(inputs),'--output',str(output)],check=True)
            profiles.append(json.loads(output.read_text()))
args.output.write_text(json.dumps(dict(profiles=profiles),separators=(',',':'))+'\n')
