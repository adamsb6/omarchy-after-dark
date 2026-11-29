#!/usr/bin/env python3
"""Qualify Tholian's fixed star positions against an original guest frame.

Read-only input is a private640x480 guest capture. Only positions and hashes
are exported; original frames and Windows media stay outside the repository.
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
MULTIPLIER=0x15a4e35


def compare(path):
    native=Image.open(path).convert('RGB')
    if native.size!=(640,480):raise ValueError('Expected original640x480 Tholian frame')
    star=Image.open(ROOT/'all/art/startrek/tholian-web/4000.png').convert('RGBA')
    channels={0:0,85:87,170:168,255:255}
    samples=[(x,y,tuple(channels[v]for v in star.getpixel((x,y))[:3]))
             for y in range(5)for x in range(5)if star.getpixel((x,y))[3]]
    pixels=native.load()
    points=[(x,y)for y in range(476)for x in range(636)
            if pixels[x+2,y+2]==(255,255,255)
            and all(pixels[x+dx,y+dy]==rgb for dx,dy,rgb in samples)]
    if len(points)!=25:raise ValueError(f'Expected25 completely visible fixed stars, found{len(points)}')
    # Original constructor consumes9 draws.250 variable stars then consume3
    # draws each. Jump the LCG to just before the25 fixed star coordinate pairs.
    a,c=1,0
    for _ in range(759):a=(a*MULTIPLIER)&0xffffffff;c=(c*MULTIPLIER+1)&0xffffffff
    positions=set(points);candidates=[]
    for seed in range(65536):
        state=(seed*a+c)&0xffffffff
        for _ in range(25):
            state=(state*MULTIPLIER+1)&0xffffffff;x=((state>>16)&32767)%640
            state=(state*MULTIPLIER+1)&0xffffffff;y=((state>>16)&32767)%480
            if (x,y)not in positions:break
        else:candidates.append(seed)
    if len(candidates)!=1:raise ValueError(f'Expected unique source seed, found{candidates}')
    return dict(scope='Original fixed-star layout and constructor RNG ordering; no whole-scene elapsed-time or audiovisual alignment claim.',
        frameSha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),viewport=[0,0,640,480],seed=candidates[0],
        constructorDraws=9,variableStarDraws=750,positions=points,opaquePixels=len(samples)*25,
        finiteNativeChannels=channels,
        opaquePixelSha256=hashlib.sha256(bytes(v for x,y in points for dx,dy,rgb in samples for v in pixels[x+dx,y+dy])).hexdigest())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('frame',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.write_text(json.dumps(compare(args.frame),indent=2)+'\n')
