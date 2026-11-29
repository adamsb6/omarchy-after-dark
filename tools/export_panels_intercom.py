#!/usr/bin/env python3
"""Recover native Intercom body and both repeated switch states.

The only animated drawing in PANELS8:0dba..1152 is the switch rectangle at
[170,165,192,204]. Complete native states must recur at both screen placements.
Partially painted frames are recorded as mismatches and never used as artwork.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
FRAMES=Path('captures/star-trek-1992/ship-panels/cirrus256-bitmap/intercom/take-003/frames')
SWITCH=(170,165,192,204)


def recover(reference):
    samples=[];counts=Counter();images={};bodies=Counter()
    for path in sorted((reference/FRAMES).glob('*.png')):
        with Image.open(path) as raw:image=raw.convert('RGB')
        box=image.getbbox()
        if not box or box[2]-box[0]!=350 or box[3]-box[1]!=259:continue
        image=image.crop((box[0],box[1],box[0]+350,box[1]+260))
        switch=image.crop(SWITCH);pixel=switch.tobytes();counts[pixel]+=1;images.setdefault(pixel,image)
        body=image.copy();ImageDraw.Draw(body).rectangle((170,165,191,203),fill=(0,0,0));bodies[body.tobytes()]+=1
        samples.append((path,box,image))
    modes={}
    for pixel,count in counts.most_common(2):
        colours=Counter(Image.frombytes('RGB',(22,39),pixel).get_flattened_data())
        mode=int(colours[(255,255,119)]==752)
        if colours[(255,255,119)] not in (55,752):raise ValueError('Requalify switch classification')
        modes[mode]=Image.frombytes('RGB',(22,39),pixel)
    if set(modes)!={0,1}:raise ValueError('Missing repeated native switch state')
    body=Image.frombytes('RGB',(350,260),bodies.most_common(1)[0][0]);body.paste(modes[1],SWITCH[:2])
    proof=dict(schema=1,scope='Native Intercom hardware and repeated source-defined switch states',
        switchRect=list(SWITCH),bounds=[350,260],palette='Native Cirrus256 realization retained',
        states=[dict(mode=mode,observations=counts[image.tobytes()]) for mode,image in sorted(modes.items())],
        frames=[],matched=0,mismatched=0,
        limitations=['Initial control-panel frames are excluded by instrument dimensions.',
            'Native frames do not qualify shared RNG identity or historical CPU cadence.',
            'Take002 used Demo with controls visible and is excluded entirely.'])
    for path,box,image in samples:
        match=None;differences=[]
        for mode,switch in modes.items():
            candidate=body.copy();candidate.paste(switch,SWITCH[:2])
            count=sum(a!=b for a,b in zip(image.get_flattened_data(),candidate.get_flattened_data()));differences.append(count)
            if count==0:match=mode
        proof['matched' if match is not None else 'mismatched']+=1
        proof['frames'].append(dict(frame=str(FRAMES/path.name),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            crop=[box[0],box[1],box[0]+350,box[1]+260],mode=match,differentPixels=min(differences),
            pixelsSha256=hashlib.sha256(image.tobytes()).hexdigest()))
    if proof['matched']<170:raise ValueError('Insufficient complete native states')
    return body,[modes[0],modes[1]],proof


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('reference_root',type=Path);args=parser.parse_args()
    body,switches,proof=recover(args.reference_root);art=ROOT/'all/art/startrek/ship-panels';proof['assets']={}
    for key,image in [('intercom',body),('intercom-switch-0',switches[0]),('intercom-switch-1',switches[1])]:
        path=art/(key+'.png');image.save(path);proof['assets'][key]=dict(file=path.name,w=image.width,h=image.height,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (ROOT/'tools/startrek-panels-intercom.json').write_text(json.dumps(proof,separators=(',',':'))+'\n')
    print(f"{proof['matched']} complete native instrument frames match;{proof['mismatched']} partial frames retained as mismatches")


if __name__=='__main__':main()
