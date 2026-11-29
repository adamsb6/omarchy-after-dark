#!/usr/bin/env python3
"""Compare the production indexed zoom painter with actual Windows Space.

Inputs are private native frames20(clean sky) and400(Warp parent), never
copied into the repository. Compare the visible92x50 rectangle, retaining
the separate original image/mask planes; declare DAC mapping separately.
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
    proof=json.loads((ROOT/'docs/star-trek-space-warp.json').read_text())
    for path,key in [(clean,'clean'),(native,'ship')]:
        if hashlib.sha256(path.read_bytes()).hexdigest()!=proof['nativeComposite']['cleanSha256' if key=='clean' else 'shipSha256']:
            raise ValueError('Expected qualified original Windows reference frame: '+key)
    data=json.loads((ROOT/'all/art/startrek/space/index.json').read_text())['spaceSource']['ships']['warpRaster']
    quant=json.loads((ROOT/'docs/star-trek-space.json').read_text())['guestQuantization']
    dac=lambda rgb:tuple(quant.get(str(v),v)for v in rgb)
    inverse={dac(rgb):tuple(rgb)for rgb in data['palette']}
    # Exact native-reference inverse is qualified only within the compared
    # rectangle; modern screenshot quantization is not a production policy.
    bg=Image.open(clean).convert('RGB');guest=Image.open(native).convert('RGB')
    left,top,right,bottom=proof['nativeComposite']['rect']
    for y in range(top,bottom):
        for x in range(left,right): bg.putpixel((x,y),inverse[bg.getpixel((x,y))])
    with tempfile.TemporaryDirectory(prefix='space-warp-native-')as directory:
        source=Path(directory)/'source-background.png';bg.save(source)
        image=output or Path(directory)/'production.png'
        pose={'ships':[dict(factory=3,rect=proof['nativeComposite']['sourceSpriteRect'],flip=0)]}
        snapshot('space',image,width=640,height=480,space_ships_pose=pose,space_background=source)
        browser=Image.open(image).convert('RGB');errors=0
        for y in range(top,bottom):
            for x in range(left,right):errors+=dac(browser.getpixel((x,y)))!=guest.getpixel((x,y))
        result=dict(pixels=(right-left)*(bottom-top),mismatches=errors,pose=pose,
            browserPngSha256=hashlib.sha256(image.read_bytes()).hexdigest(),scope='Complete visible original Warp rectangle; declared indexed device palette and DAC mapping, no timing claim')
        if errors: raise AssertionError(result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('clean',type=Path);parser.add_argument('native',type=Path);parser.add_argument('--image',type=Path);parser.add_argument('--report',type=Path);args=parser.parse_args()
    result=compare(args.clean,args.native,args.image);text=json.dumps(result,indent=2)+'\n'
    if args.report:args.report.write_text(text)
    print(text)
