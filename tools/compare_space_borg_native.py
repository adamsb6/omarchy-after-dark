#!/usr/bin/env python3
"""Compare production Chromium with all nine captured native Borg composites.

The native GDI offscreen result hashes are public; private native bitmap dumps
are not required. This does not claim a whole original Space framebuffer match.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from PIL import Image
from trek_snapshot import snapshot
ROOT=Path(__file__).resolve().parents[1]


def compare(output=None):
    proof=json.loads((ROOT/'tools/data/space-borg-native.json').read_text())
    background=Image.new('RGB',(640,480));ships=[]
    for row in proof['nativeComposites']:
        phase=row['frame'];column=[0,37,255].index(row['backgroundIndex']);x,y=10+100*column,10+70*phase
        w,h=row['width'],row['height'];background.paste(tuple(proof['devicePalette'][row['backgroundIndex']]),(x,y,x+w,y+h))
        ships.append(dict(factory=8,borgPhase=phase,rect=[x,y,x+w,y+h]))
    with tempfile.TemporaryDirectory(prefix='space-borg-native-')as directory:
        source=Path(directory)/'background.png';background.save(source)
        image=output or Path(directory)/'production.png'
        snapshot('space',image,width=640,height=480,space_ships_pose={'ships':ships},space_background=source)
        browser=Image.open(image).convert('RGB');pixels=0
        for row,ship in zip(proof['nativeComposites'],ships):
            rgb=browser.crop(tuple(ship['rect'])).tobytes()
            if hashlib.sha256(rgb).hexdigest()!=row['rgbSha256']:
                raise AssertionError('Production Chromium differs from native Borg composite '+str((row['frame'],row['backgroundIndex'])))
            pixels+=row['width']*row['height']
        return dict(pixels=pixels,composites=len(ships),mismatches=0,
                    browserPngSha256=hashlib.sha256(image.read_bytes()).hexdigest(),
                    scope='All nine native offscreen GDI SRCAND/SRCPAINT results in actual original Borg cache palette; not a full native module frame/cadence claim.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--image',type=Path);p.add_argument('--report',type=Path);args=p.parse_args()
    result=compare(args.image);text=json.dumps(result,indent=2)+'\n'
    if args.report:args.report.write_text(text)
    print(text)
