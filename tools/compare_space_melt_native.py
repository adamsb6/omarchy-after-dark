#!/usr/bin/env python3
"""Compare every visible native materialization endpoint pixel with Chromium.

The private original Windows frames20/400 stay outside the repository. The
native fully visible appearance is reproduced with a frozen level65535 pose;
that does not claim the native internal level, callback clock or RNG identity.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from PIL import Image
from trek_snapshot import snapshot
ROOT=Path(__file__).resolve().parents[1]


def compare(clean,native,output=None):
    proof=json.loads((ROOT/'docs/star-trek-space-melt.json').read_text())['nativeComposite']
    for path,key in [(clean,'cleanSha256'),(native,'shipSha256')]:
        if hashlib.sha256(path.read_bytes()).hexdigest()!=proof[key]:raise ValueError('Expected qualified private original frame')
    manifest=json.loads((ROOT/'all/art/startrek/space/index.json').read_text())
    actor=manifest['spaceSource']['ships']['definitions'][12]
    art=Image.open(ROOT/'all/art/startrek/space'/manifest['bitmaps'][actor['art']]['file']).convert('RGBA')
    q=json.loads((ROOT/'docs/star-trek-space.json').read_text())['guestQuantization']
    dac=lambda rgb:tuple(q.get(str(c),c)for c in rgb)
    left,top,right,bottom=proof['rect'];guest=Image.open(native).convert('RGB')
    with tempfile.TemporaryDirectory(prefix='space-melt-native-')as directory:
        image=output or Path(directory)/'production.png'
        pose={'ships':[dict(factory=12,rect=proof['sourceSpriteRect'],meltLevel=65535,flip=0)]}
        snapshot('space',image,width=640,height=480,space_ships_pose=pose,space_background=clean)
        browser=Image.open(image).convert('RGB');errors=body=0
        for y in range(bottom-top):
            for x in range(right-left):
                rgb=browser.getpixel((left+x,top+y))
                if art.getpixel((x,y))[3]:rgb=dac(rgb);body+=1
                errors+=rgb!=guest.getpixel((left+x,top+y))
        result=dict(pixels=(right-left)*(bottom-top),bodyPixels=body,mismatches=errors,pose=pose,
            browserPngSha256=hashlib.sha256(image.read_bytes()).hexdigest(),
            scope='Complete observed native rectangle; declared logical-body DAC map, actual clean background preserved; no native internal level/timing identity claim')
        if errors:raise AssertionError(result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('clean',type=Path);parser.add_argument('native',type=Path);parser.add_argument('--image',type=Path);parser.add_argument('--report',type=Path);args=parser.parse_args()
    result=compare(args.clean,args.native,args.image);text=json.dumps(result,indent=2)+'\n'
    if args.report:args.report.write_text(text)
    print(text)
