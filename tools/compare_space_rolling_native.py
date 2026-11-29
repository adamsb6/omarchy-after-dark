#!/usr/bin/env python3
"""Compare Chromium's twenty Rolling poses and independently captured native rectangles.

Native rectangles are translated onto five comparison sheets. Each preserves
its actual clean-background pixels; native body DAC conversion is explicit.
No claim of matching native hidden controller state or clock is implied.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from PIL import Image
from trek_snapshot import snapshot
ROOT=Path(__file__).resolve().parents[1]


def compare(frames,output=None):
    proof=json.loads((ROOT/'docs/star-trek-space-rolling.json').read_text())
    native=proof['nativeComposite'];clean=frames/native['clean']['file']
    if hashlib.sha256(clean.read_bytes()).hexdigest()!=native['clean']['sha256']:raise ValueError('Unexpected clean native frame')
    background=Image.open(clean).convert('RGB');quant=json.loads((ROOT/'docs/star-trek-space.json').read_text())['guestQuantization']
    art=[Image.open(ROOT/f'all/art/startrek/space/{2000+i}.png').convert('RGBA')for i in range(20)]
    result=dict(sourcePoses=20,sourcePixels=0,sourceMismatches=0,nativeRectangles=0,nativePixels=0,nativeMismatches=0,browserPngSha256=[])
    with tempfile.TemporaryDirectory(prefix='space-rolling-browser-')as temporary:
        directory=output or Path(temporary);directory.mkdir(parents=True,exist_ok=True)
        for start in [0,10]:
            expected=Image.new('RGB',(640,480),(25,59,93));ships=[]
            for i in range(start,start+10):
                x=(i%5)*128+15;y=((i-start)//5)*80+15;image=art[i];ships.append(dict(factory=2,heading=i,rect=[x,y,x+image.width,y+image.height]));expected.paste(image,(x,y),image)
            image=directory/f'source-{start}.png';snapshot('space',image,width=640,height=480,space_ships_pose=dict(background='#193b5d',ships=ships))
            browser=Image.open(image).convert('RGB');result['sourcePixels']+=640*480;result['sourceMismatches']+=sum(a!=b for a,b in zip(expected.getdata(),browser.getdata()))
            result['browserPngSha256'].append(hashlib.sha256(image.read_bytes()).hexdigest())
        for start in range(0,len(native['rectangles']),15):
            rows=native['rectangles'][start:start+15];sheet=Image.new('RGB',(640,480));ships=[];checks=[]
            for i,row in enumerate(rows):
                path=frames/row['file']
                if hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']:raise ValueError('Unexpected native frame')
                image=art[row['pose']];w,h=image.size;x=(i%5)*128+15;y=(i//5)*80+15;ox,oy=row['xy'];rect=(ox,oy,ox+w,oy+h)
                sheet.paste(background.crop(rect),(x,y));ships.append(dict(factory=2,heading=row['pose'],rect=[x,y,x+w,y+h]));checks.append((x,y,image,Image.open(path).convert('RGB').crop(rect)))
            bg=directory/f'background-{start}.png';sheet.save(bg);image=directory/f'native-{start}.png'
            snapshot('space',image,width=640,height=480,space_ships_pose=dict(ships=ships),space_background=bg);browser=Image.open(image).convert('RGB')
            for x,y,artwork,original in checks:
                for py in range(artwork.height):
                    for px in range(artwork.width):
                        rgb=browser.getpixel((x+px,y+py))
                        if artwork.getpixel((px,py))[3]:rgb=tuple(quant.get(str(v),v)for v in rgb)
                        result['nativeMismatches']+=rgb!=original.getpixel((px,py));result['nativePixels']+=1
                result['nativeRectangles']+=1
            result['browserPngSha256'].append(hashlib.sha256(image.read_bytes()).hexdigest())
    if result['sourceMismatches']or result['nativeMismatches']:raise AssertionError(result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('frames',type=Path);parser.add_argument('--output',type=Path);parser.add_argument('--report',type=Path);args=parser.parse_args()
    result=compare(args.frames,args.output);text=json.dumps(result,indent=2)+'\n'
    if args.report:args.report.write_text(text)
    print(text)
