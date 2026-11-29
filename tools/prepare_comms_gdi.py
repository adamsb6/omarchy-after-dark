#!/usr/bin/env python3
"""Prepare private read-only-floppy inputs for reference_comms_gdi.c.

Extracts only the user's pinned original COMMS PICT resources. Never place the
private original BMPs in the repository; no originals are downloaded or run.
"""
import argparse
import hashlib
import json
from pathlib import Path
from adextract import extract

ROOT=Path(__file__).resolve().parents[1]


def prepare(source,output):
    expected=json.loads((ROOT/'tools/startrek-comms-gdi.json').read_text())['sourceHashes']['COMMS.AD']
    if hashlib.sha256((source/'COMMS.AD').read_bytes()).hexdigest()!=expected:raise ValueError('Requires qualified original1992 COMMS.AD')
    if output.resolve().is_relative_to(ROOT):raise ValueError('Private original BMP inputs must stay outside the repository')
    _,resources=extract(source/'COMMS.AD');output.mkdir(parents=True,exist_ok=True);hashes={}
    names={2600:'LOGO.BMP',2630:'TILE.BMP',**{2610+i:'G'+str(i)+'.BMP'for i in range(10)}}
    for rid,name in names.items():
        candidates=[r.data for r in resources if r.id==rid and r.data[:2]==b'BM']
        if len(candidates)!=1:raise ValueError('Expected one original monochrome PICT: '+str(rid))
        data=candidates[0];path=output/name
        if path.exists()and path.read_bytes()!=data:raise ValueError('Refusing to overwrite different private input: '+name)
        path.write_bytes(data);hashes[name]=hashlib.sha256(data).hexdigest()
    return hashes


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args()
    print(json.dumps(prepare(args.source,args.output),indent=2))
