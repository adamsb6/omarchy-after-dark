#!/usr/bin/env python3
"""Compare integer scan-line footprints with private original Windows frames.

Position is inferred from the native geometry; this does not claim seed replay.
The resulting fixture contains scanline extents, never original screenshots.
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw
from export_panels_shuttle import FRAMES


def footprint(position):
    image=Image.new('1',(300,300));draw=ImageDraw.Draw(image)
    x,y=95+position,50;dx=195-x;dy=-200;error=dx+dy
    while (x,y)!=(195,250):
        draw.rectangle((x-1,y-1,x+1,y+2),fill=1)
        twice=2*error
        if twice>=dy:error+=dy;x+=1
        if twice<=dx:error+=dx;y+=1
    return int.from_bytes(image.crop((95,50,200,250)).tobytes(),'big')


def compare(root):
    candidates={position:footprint(position) for position in range(1,84)}
    results=[];poses={}
    for index in range(12,73):
        path=root/FRAMES/f'{index:06}.png'
        with Image.open(path) as source:
            image=source.convert('RGB').crop((196+95,106+50,196+200,106+250))
        mask=Image.new('1',image.size)
        mask.putdata([pixel==(103,152,0) for pixel in image.get_flattened_data()])
        pixels=int.from_bytes(mask.tobytes(),'big')
        differences,position=min(((pattern^pixels).bit_count(),p) for p,pattern in candidates.items())
        result=dict(frame=str(FRAMES/path.name),position=position,differences=differences,
            nativePixels=pixels.bit_count(),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        results.append(result)
        if differences==0 and position not in poses:
            rows=[]
            for y in range(200):
                xx=[x+95 for x in range(105) if mask.getpixel((x,y))]
                if xx!=list(range(min(xx),max(xx)+1)):raise ValueError('Native scanline has gaps')
                rows.append([min(xx),max(xx)+1])
            poses[position]=dict(**result,rows=rows)
    return dict(scope='Original VGA16 ray geometry only; position inferred, not RNG replay',
        referenceCrop=[196,106,496,406],plotCrop=[95,50,200,250],frames=results,
        exactFrames=sum(r['differences']==0 for r in results),
        positions=[poses[p] for p in sorted(poses)],
        limitations=['Three frames contain an incomplete/transient scan line and are retained as mismatches.',
                      'Native VGA RGB is mapped to the original logical RGB; color timing is not qualified here.'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference_root',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=compare(args.reference_root)
    args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(f"{result['exactFrames']} exact frames, {len(result['positions'])} distinct native positions")


if __name__=='__main__':main()
