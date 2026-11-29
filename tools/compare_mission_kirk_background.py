#!/usr/bin/env python3
"""Compare frozen Kirk display state against an original 640x480 capture.

The reference state is conditioned on the observed frame, not on whole-module
RNG/elapsed time. Three unobscured consoles are checked without Kirk's mask;
the Enterprise inset has a separately reported palette-realization exception.
No original recording or duplicate artwork is written.
"""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'all/art/startrek/mission'
FIXTURE=ROOT/'tests/fixtures/startrek-mission-kirk-background-native.json'


def compare(frame,browser):
    fixture=json.loads(FIXTURE.read_text());native=Image.open(frame).convert('RGB');production=Image.open(browser).convert('RGB')
    if native.size!=(640,480) or production.size!=native.size:raise ValueError('Expected original640x480 viewport')
    result=dict(frameSha256=hashlib.sha256(frame.read_bytes()).hexdigest(),browserSha256=hashlib.sha256(browser.read_bytes()).hexdigest(),regions=[])
    for name,rect in fixture['regions'].items():
        pairs=defaultdict(Counter);native_mask=bytearray(640*480);browser_mask=bytearray(640*480)
        for y in range(rect[1],rect[3]):
            for x in range(rect[0],rect[2]):
                source=production.getpixel((x,y));target=native.getpixel((x,y));pairs[source][target]+=1
                native_mask[y*640+x]=int(target!=(0,0,0));browser_mask[y*640+x]=int(source!=(0,0,0))
        count=(rect[2]-rect[0])*(rect[3]-rect[1]);matched=sum(v.most_common(1)[0][1]for v in pairs.values())
        result['regions'].append(dict(name=name,rect=rect,pixels=count,paletteMapped=matched,exceptions=count-matched,
            blackMaskMismatch=sum(a!=b for a,b in zip(native_mask,browser_mask)),
            nativeMaskSha256=hashlib.sha256(native_mask).hexdigest(),browserMaskSha256=hashlib.sha256(browser_mask).hexdigest(),
            mapping=[dict(sourceRGB=color,nativeRGB=values.most_common(1)[0][0],support=values.most_common(1)[0][1],compared=sum(values.values()))for color,values in sorted(pairs.items())]))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('frame',type=Path);parser.add_argument('browser',type=Path)
    args=parser.parse_args();print(json.dumps(compare(args.frame,args.browser),indent=2))
