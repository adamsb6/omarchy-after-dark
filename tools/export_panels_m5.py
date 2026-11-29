#!/usr/bin/env python3
"""Recover repeated native M-5 case, sphere phases and original light colors.

Native pixels remain outside git except the source-defined instrument artwork.
Every eligible frame is compared as a complete490x185 instrument; partially
updated frames are recorded as mismatches. The sphere's eight repeated raster
banks independently match the original3600 texture through four exact axis
flips and two source palette phases. No native timestamp/RNG/AV claim is made.
"""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
FRAMES=Path('captures/star-trek-1992/ship-panels/cirrus256-bitmap/m5-computer/take-002/frames')
SPHERE=(40,25,153,138)


def pixels(image):return getattr(image,'get_flattened_data',image.getdata)()

def recover(reference,controller):
    source=json.loads(controller.read_text());lights=source['lights'];rects=[c['rect']for c in lights]
    art=ROOT/'all/art/startrek/ship-panels';original=Image.open(art/'3600.png').convert('RGB')
    samples=[];bodies=Counter();spheres=Counter();sphere_images={};light_colors=[Counter()for _ in lights];excluded=[]
    for path in sorted((reference/FRAMES).glob('*.png')):
        native=Image.open(path).convert('RGB');box=native.getbbox()
        if not box or(box[2]-box[0],box[3]-box[1])!=(482,182):
            excluded.append(dict(frame=path.name,reason='No complete instrument bounds'));continue
        image=native.crop((box[0],box[1],box[0]+490,box[1]+185));sphere=image.crop(SPHERE);raw=sphere.tobytes()
        spheres[raw]+=1;sphere_images.setdefault(raw,sphere)
        body=image.copy();draw=ImageDraw.Draw(body)
        for left,top,right,bottom in [*rects,SPHERE]:draw.rectangle((left,top,right-1,bottom-1),fill=(0,0,0))
        bodies[body.tobytes()]+=1;samples.append((path,box,image,raw))
        for i,rect in enumerate(rects):light_colors[i].update(color for color in pixels(image.crop(rect))if color!=(0,0,0))
    if not samples:raise ValueError('No qualified native M-5 frames')
    body_raw,body_count=bodies.most_common(1)[0]
    if body_count<230:raise ValueError('Insufficient repeated native case pixels')
    body=Image.frombytes('RGB',(490,185),body_raw);banks={};bank_bytes={};proof_banks=[]
    for raw,count in spheres.most_common(8):
        if count<20:raise ValueError('Insufficient repeated sphere phase')
        native=sphere_images[raw];best=None
        for fx in (0,1):
            for fy in(0,1):
                transformed=original.transpose(Image.Transpose.FLIP_LEFT_RIGHT)if fx else original
                if fy:transformed=transformed.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                pairs=defaultdict(Counter)
                for y in range(10,103):
                    for x in range(10,103):
                        if(x-56)**2+(y-56)**2<50**2:pairs[transformed.getpixel((x,y))][native.getpixel((x,y))]+=1
                matched=sum(c.most_common(1)[0][1]for c in pairs.values());total=sum(sum(c.values())for c in pairs.values())
                if best is None or matched>best[0]:best=(matched,total,fx,fy,pairs)
        matched,total,fx,fy,pairs=best
        if matched!=total or total!=7501:raise ValueError('Sphere differs from original3600 texture')
        changed=pairs[(153,153,0)].most_common(1)[0][0]
        if changed not in[(152,152,0),(152,152,192)]:raise ValueError('Unexpected native palette phase')
        blue=int(changed[2]!=0);key=f'm5-sphere-{fx}{fy}{blue}'
        if key in banks:raise ValueError('Duplicate sphere phase')
        banks[key]=native;bank_bytes[raw]=key
        proof_banks.append(dict(key=key,flipX=fx,flipY=fy,blue=blue,observations=count,
            originalInteriorPixels=total,matchedInteriorPixels=matched,paletteMapping=[dict(sourceRGB=c,nativeRGB=v.most_common(1)[0][0])for c,v in sorted(pairs.items())]))
    for i,counter in enumerate(light_colors):
        if len(counter)!=1:raise ValueError('Original light has missing or varying native color')
        lights[i]['nativeRGB']=list(next(iter(counter)))
    proof=dict(schema=1,sourceHashes=source['sourceHashes'],scope='Original M-5 controller geometry and repeated native Cirrus256 instrument rasters',
        bounds=[490,185],sphereRect=list(SPHERE),sourceBitmap='3600',sourceBitmapPngSha256=hashlib.sha256((art/'3600.png').read_bytes()).hexdigest(),
        caseObservations=body_count,lights=lights,sphereBanks=proof_banks,frames=[],excluded=excluded,matched=0,mismatched=0,
        limitations=['Only original source-defined instrument crops are exported; raw guest frames stay private.',
            'Whole-frame pose classification qualifies pixels, not RNG seed, original CPU rate or AV synchronization.',
            'Partial native updates are retained as mismatches rather than used to generate artwork.'])
    for path,box,image,sphere_raw in samples:
        key=bank_bytes.get(sphere_raw)
        if key is None:key=min(banks,key=lambda k:sum(a!=b for a,b in zip(pixels(banks[k]),pixels(image.crop(SPHERE)))) )
        candidate=body.copy();candidate.paste(banks[key],SPHERE[:2]);draw=ImageDraw.Draw(candidate);flags=[]
        for light in lights:
            rect=light['rect'];count=Counter(pixels(image.crop(rect)));on=count[tuple(light['nativeRGB'])]>count[(0,0,0)];flags.append(int(on))
            if on:draw.rectangle((rect[0],rect[1],rect[2]-1,rect[3]-1),fill=tuple(light['nativeRGB']))
        different=sum(a!=b for a,b in zip(pixels(image),pixels(candidate)))
        proof['mismatched'if different else'matched']+=1
        phase=next(v for v in proof_banks if v['key']==key)
        proof['frames'].append(dict(frame=str(FRAMES/path.name),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            crop=[box[0],box[1],box[0]+490,box[1]+185],lights=flags,flipX=phase['flipX'],flipY=phase['flipY'],blue=phase['blue'],differentPixels=different,
            pixelsSha256=hashlib.sha256(image.tobytes()).hexdigest()))
    if proof['matched']<220:raise ValueError('Insufficient whole native M-5 matches')
    return body,banks,proof


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('reference_root',type=Path);parser.add_argument('controller_fixture',type=Path);args=parser.parse_args()
    body,banks,proof=recover(args.reference_root,args.controller_fixture);art=ROOT/'all/art/startrek/ship-panels';proof['assets']={}
    for key,image in [('m5',body),*sorted(banks.items())]:
        path=art/(key+'.png');image.save(path);proof['assets'][key]=dict(file=path.name,w=image.width,h=image.height,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (ROOT/'tools/startrek-panels-m5.json').write_text(json.dumps(proof,separators=(',',':'))+'\n')
    print(f"{proof['matched']} complete M-5 native instruments exact;{proof['mismatched']} partial updates retained")


if __name__=='__main__':main()
