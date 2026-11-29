#!/usr/bin/env python3
"""Reproduce numeric input colors for the isolated native Spock palette assay.

The original module is read-only. Output COLORS.BIN belongs on an isolated
probe floppy. Build reference_spock_palette.c for the2194-sample/DAC assay,
or reference_spock_palette_grid.c with --grid for2140 samples and the full
75,520-input dark grid. Neither program changes the source module/palette.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from adextract import extract
from adstartrek import resource_classes
ROOT=Path(__file__).resolve().parents[1]
SPOCK_SHA256='080ac3c72daeba2f9e85c38cdf2134e8b1e486688f2df3157ef8dc82cdce469f'


def prepare(source,output,grid=False):
    original=Path(source)/'SPOCK.AD'
    if hashlib.sha256(original.read_bytes()).hexdigest()!=SPOCK_SHA256:raise ValueError('Unqualified original Spock module')
    _,resources=extract(original);classes=resource_classes(resources)
    raw=next(r.data for r in resources if classes.get(r.type)=='PAL'and r.id==2)
    if struct.unpack_from('<2H',raw)!=(0x300,82):raise ValueError('Unexpected original256-color palette')
    colors=[tuple(v<<8 for v in raw[4+i*4:7+i*4])for i in range(82)]
    colors.extend(tuple(v<<8 for v in rgb)for rgb in[(10,20,30),(0,0,0),(0,0,1),(1,0,0),(0,1,0),(127,127,127),(128,128,128),(255,255,255),(1,1,1),(2,2,2)])
    seed=1992
    # Deterministic test inputs within the seven original flicker bands.
    # This samples color canonicalization, not the original actor's RNG clock.
    for i in range(2048):
        band=i%7;r=100+60000*band//7;g=100+7000*band//7;row=[]
        for component in[r,g,g]:
            seed=(seed*0x015a4e35+1)&0xffffffff;row.append(component-((seed>>16)&32767)%(component//5))
        colors.append(tuple(row))
    if not grid:colors.extend(tuple(v<<8 for v in rgb)for rgb in json.loads((ROOT/'tools/data/spock-palette-probe-colors.json').read_text()))
    data=struct.pack('<H',len(colors))+b''.join(struct.pack('<3H',*rgb)for rgb in colors)
    Path(output).write_bytes(data);return dict(samples=len(colors),sha256=hashlib.sha256(data).hexdigest())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('output',type=Path);parser.add_argument('--grid',action='store_true');args=parser.parse_args();print(json.dumps(prepare(args.source,args.output,args.grid)))
