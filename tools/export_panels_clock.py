#!/usr/bin/env python3
"""Recover Chronometer hardware/lamp art and original FONT105 digit wheels.

The native Cirrus256 frames remain private. Wheel strings, dimensions and
placement come from PANELS2's initializer; their visible pixels are independently
compared with the native recording. Lamp selection excludes partially drawn
frames by choosing the two repeated complete images shared by both lamps.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
FRAMES=Path('captures/star-trek-1992/ship-panels/cirrus256-bitmap/chronometer/take-002/frames')
X=[353,330,150,127,105,92]
HEIGHTS=[169,113,169,113,197,57]
TEXT=['01234567890','0123450','01234567890','0123450','2123456789012','010']
WRAPS=[-60,-4,-60,-4,-88,52]
BACKGROUND=(152,152,103)


def wheels(manifest,art):
    font=manifest['fonts']['105']
    with Image.open(art/manifest['bitmaps'][font['bitmap']]['file']) as raw:
        atlas=raw.convert('RGBA')
    result=[]
    for text,height in zip(TEXT,HEIGHTS):
        image=Image.new('RGB',(11,height),BACKGROUND)
        for row,char in enumerate(text):
            index=ord(char)-font['first'];left=font['offsets'][index];right=font['offsets'][index+1]
            glyph=atlas.crop((left,0,right,atlas.height));x=-1 if char=='0' else 0;y=14*(row+1)-font['ascent']
            image.paste((0,0,0),(x,y,x+glyph.width,y+glyph.height),glyph.getchannel('A'))
        result.append(image)
    return result


def recover(reference):
    art=ROOT/'all/art/startrek/ship-panels';manifest=json.loads((art/'index.json').read_text())
    banks=wheels(manifest,art);samples=[];lamp_counts=[Counter(),Counter()];lamp_frames=[{},{}]
    candidates=[{} for _ in banks];native=[]
    for i,bank in enumerate(banks):
        for top in range(WRAPS[i],81):
            candidates[i].setdefault(bank.crop((0,80-top,11,98-top)).tobytes(),[]).append(top)
    for index in range(100):
        path=reference/FRAMES/f'{index:06}.png'
        with Image.open(path) as raw:
            image=raw.convert('RGB');box=image.getbbox()
            if box[2]-box[0]!=470 or box[3]-box[1]!=180:raise ValueError('Unexpected native instrument bounds')
            image=image.crop(box)
        source=dict(frame=str(FRAMES/path.name),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),crop=list(box))
        samples.append(source);native.append(image)
        for side,x in enumerate((127,319)):
            pixel=image.crop((x,28,x+26,54)).tobytes();lamp_counts[side][pixel]+=1;lamp_frames[side].setdefault(pixel,index)
    complete=[counts.most_common(2) for counts in lamp_counts]
    if any(complete[0][i][0]!=complete[1][i][0] for i in (0,1)):
        raise ValueError('Both native lamps must independently repeat the same two complete states')
    lamps=[];lamp_proof=[]
    for mode,(pixel,count) in enumerate(complete[0],1):
        image=Image.frombytes('RGB',(26,26),pixel);lamps.append(image)
        reds=sum(r>200 and g<60 and b<60 for r,g,b in image.get_flattened_data())
        if reds!=(318 if mode==1 else 181):raise ValueError('Requalify native lamp state classification')
        lamp_proof.append(dict(mode=mode,redPixels=reds,observations=[complete[s][mode-1][1] for s in (0,1)],
            exampleFrame=samples[lamp_frames[0][pixel]]))
    body_index=next((i for i,image in enumerate(native) if all(
        image.crop((x,28,x+26,54)).tobytes()==complete[side][0][0]
        for side,x in enumerate((127,319)))),None)
    if body_index is None:raise ValueError('No complete body template with both plain lamps')
    body=native[body_index].copy()
    draw=ImageDraw.Draw(body)
    for x in X:draw.rectangle((x,80,x+10,97),fill=BACKGROUND)
    glyph_proof=[];incomplete=[]
    for sample,image in zip(samples,native):
        for i,x in enumerate(X):
            pixel=image.crop((x,80,x+11,98)).tobytes();tops=candidates[i].get(pixel)
            if tops is None:
                incomplete.append(dict(frame=sample['frame'],wheel=i));continue
            glyph_proof.append(dict(frame=sample['frame'],wheel=i,tops=tops,sha256=hashlib.sha256(pixel).hexdigest()))
    return body,lamps,banks,dict(schema=1,scope='Original native256 Chronometer body, repeated lamp states and source digit wheels',
        font105=manifest['fonts']['105'],
        fontPixelsSha256=hashlib.sha256(Image.open(art/manifest['bitmaps'][manifest['fonts']['105']['bitmap']]['file']).convert('RGBA').tobytes()).hexdigest(),
        sourceFrames=samples,bodyTemplate=samples[body_index],clearedWheelCells=[[x,80,x+11,98] for x in X],
        palette='Native Cirrus256 realization retained',lampStates=lamp_proof,wheelPixels=glyph_proof,
        incompleteWheelSamples=incomplete,
        limitations=['Native wheel position is inferred by pixel comparison; this is not random-seed or full-clock replay.',
            'Incomplete native updates are retained as mismatches and do not define artwork.'])


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('reference_root',type=Path);args=parser.parse_args()
    body,lamps,banks,proof=recover(args.reference_root);art=ROOT/'all/art/startrek/ship-panels'
    files={'chronometer':body,**{f'clock-lamp-{i}':image for i,image in enumerate(lamps,1)},
           **{f'clock-wheel-{i}':image for i,image in enumerate(banks)}}
    proof['assets']={}
    for name,image in files.items():
        path=art/(name+'.png');image.save(path)
        proof['assets'][name]=dict(file=path.name,w=image.width,h=image.height,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (ROOT/'tools/startrek-panels-clock.json').write_text(json.dumps(proof,separators=(',',':'))+'\n')
    print(f"{len(proof['wheelPixels'])}/600 native wheel samples match original FONT105; repeated lamp states recovered")


if __name__=='__main__':main()
