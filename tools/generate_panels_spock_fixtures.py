#!/usr/bin/env python3
"""Regenerate hash-qualified original SpockScreen controller fixtures."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path)
parser.add_argument('--output',type=Path,default=ROOT/'tests/fixtures/panels-spock-controller.json');args=parser.parse_args()
profiles=[]
with tempfile.TemporaryDirectory() as directory:
    output=Path(directory)/'original.json'
    for seed in [1,42,1992]:
        for palette in [0,1]:
            for async_capable in [0,1]:
                subprocess.run([sys.executable,str(ROOT/'tools/trace_panels_spock.py'),str(args.source),'--seed',str(seed),
                    '--palette-mode',str(palette),'--async-capable',str(async_capable),'--duration','30000','--output',str(output)],check=True)
                profiles.append(json.loads(output.read_text()))
args.output.write_text(json.dumps(dict(profiles=profiles),separators=(',',':'))+'\n')
