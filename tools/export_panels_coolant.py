#!/usr/bin/env python3
"""Recover native coolant hardware and qualify source-defined bar/lamp poses.

The four bars change only within seven 21-pixel strips. The separator pixels
and all labels remain in the original background. Native body pixels are
selected by repeated masked-body agreement; complete poses must then match
all90,000 pixels. Partial updates are retained as mismatches.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
FRAMES=Path('captures/star-trek-1992/ship-panels/cirrus256-bitmap/coolant-temp/take-002/frames')
ROWS=[85,120,175,210]
ORANGE=(255,159,0)
LAMP_DARK=[(152,152,0),(103,0,0),(103,0,0),(48,152,0)]
LAMP_BRIGHT=[(232,232,0),(223,0,0),(223,0,0),(136,207,0)]


def bar(image,row,position):
    draw=ImageDraw.Draw(image);end=89+position
    for i in range(7):
        left=85+i*22;draw.rectangle((left,row,left+20,row+19),fill='white')
        if end>left:draw.rectangle((left,row,min(left+21,end)-1,row+19),fill=ORANGE)


def paint(body,positions,lamps):
    result=body.copy();draw=ImageDraw.Draw(result)
    for row,p in zip(ROWS,positions):bar(result,row,p)
    for i,mode in enumerate(lamps):
        x=33+63*i;draw.rectangle((x,255,x+44,272),fill=LAMP_DARK[i])
        if mode:draw.rectangle((x+2,257,x+42,270),fill=LAMP_BRIGHT[i])
    return result


def recover(reference):
    samples=[];bodies=Counter()
    for path in sorted((reference/FRAMES).glob('*.png')):
        with Image.open(path) as raw:image=raw.convert('RGB')
        box=image.getbbox()
        if not box or box[2]-box[0]!=300 or box[3]-box[1]!=300:continue
        image=image.crop(box);body=paint(image,[1]*4,[0]*4);bodies[body.tobytes()]+=1;samples.append((path,box,image))
    body=Image.frombytes('RGB',(300,300),bodies.most_common(1)[0][0])
    candidates={}
    for p in range(1,144):
        image=Image.new('RGB',(300,20));bar(image,0,p)
        key=b''.join(image.crop((85+22*i,0,106+22*i,20)).tobytes() for i in range(7));candidates.setdefault(key,[]).append(p)
    proof=dict(schema=1,scope='Native Coolant Temp hardware,source strip geometry and repeated complete bar/lamp poses',
        bounds=[300,300],barRows=ROWS,clipStrips=[[85+22*i,70,106+22*i,230] for i in range(7)],
        orange=list(ORANGE),lampDark=LAMP_DARK,lampBright=LAMP_BRIGHT,frames=[],matched=0,mismatched=0,
        limitations=['Native frame sampling is not original RNG or historical CPU replay.','Partial native updates remain explicit mismatches.'])
    for path,box,image in samples:
        positions=[];lamps=[]
        for row in ROWS:
            key=b''.join(image.crop((85+22*i,row,106+22*i,row+20)).tobytes() for i in range(7))
            positions.append(candidates.get(key,[None])[0])
        for i in range(4):
            colour=image.getpixel((36+63*i,260));lamps.append(0 if colour==LAMP_DARK[i] else 1 if colour==LAMP_BRIGHT[i] else None)
        differences=None
        if None not in positions+lamps:
            expected=paint(body,positions,lamps);differences=sum(a!=b for a,b in zip(image.get_flattened_data(),expected.get_flattened_data()))
        proof['matched' if differences==0 else 'mismatched']+=1
        proof['frames'].append(dict(frame=str(FRAMES/path.name),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),crop=list(box),positions=positions,lamps=lamps,
            differentPixels=differences,pixelsSha256=hashlib.sha256(image.tobytes()).hexdigest()))
    if proof['matched']<200:raise ValueError(f"Insufficient complete source-defined poses:{proof['matched']}")
    return body,proof


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('reference_root',type=Path);args=parser.parse_args()
    body,proof=recover(args.reference_root);path=ROOT/'all/art/startrek/ship-panels/coolant.png';body.save(path)
    proof['assets']={'coolant':dict(file=path.name,w=300,h=300,sha256=hashlib.sha256(path.read_bytes()).hexdigest())}
    (ROOT/'tools/startrek-panels-coolant.json').write_text(json.dumps(proof,separators=(',',':'))+'\n')
    print(f"{proof['matched']} entire native coolant frames match;{proof['mismatched']} incomplete frames retained")


if __name__=='__main__':main()
