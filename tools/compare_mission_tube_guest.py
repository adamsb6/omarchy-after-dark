#!/usr/bin/env python3
"""Compare the original Cirrus256 Tube actor/electrical pixels with production.

Only the recovered actor pose and named electrical patches are qualified. The
native source frame is read-only; no frame/art duplicate is written. Palette
fixture-call count identifies a color variant, not the capture's elapsed calls.
Original-code fixtures supply the palette mutations independently of the player.
GDI ellipse/background raster, whole scene timing and hardwareDAC emulation are
outside this comparison. Pillow is required; no optional emulator is needed.
"""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'all/art/startrek/mission'


def actor(head=1,arm=2,sleeve=1,palette_calls=0):
    manifest=json.loads((ART/'index.json').read_text());data=manifest['actorData']['tube']
    image=Image.new('RGBA',(640,480))
    for name,index in [('torso',None),('sleeve',sleeve),('arm',arm),('head',head)]:
        part=data[name];rid=part['bitmap'] if index is None else part['bitmap']+part['frames'][index]
        xy=part['xy'] if index is None else part['positions'][index]
        with Image.open(ART/manifest['bitmaps'][str(rid)]['file']) as bitmap:
            image.alpha_composite(bitmap.convert('RGBA'),(320+xy[0],240+xy[1]))
    pixels=bytearray(image.tobytes())
    if palette_calls:
        proof=json.loads((ROOT/'tests/fixtures/startrek-mission-tube-palette.json').read_text())
        original=next(p for p in proof['palettes'] if p['resource']==132)
        colors=[color[:] for color in original['initialRGB']]
        for frame in original['states'][:palette_calls]:
            for change in frame['changes']:colors[change['index']]=[n//256 for n in change['after']]
        replacements={tuple(a):b for a,b in zip(original['initialRGB'],colors) if a!=b}
        for i in range(0,len(pixels),4):
            if pixels[i+3] and tuple(pixels[i:i+3]) in replacements:pixels[i:i+3]=bytes(replacements[tuple(pixels[i:i+3])])
    return pixels


def surface_masks(frame,opaque):
    guest=Image.open(frame).convert('RGB');pixels=guest.tobytes();rows=[]
    for name,region,color in [('tool',[175,200,225,255],[255,0,255]),('triangle',[175,240,220,260],[103,48,0]),('floor',[315,275,420,335],[96,96,96])]:
        mask=bytearray(640*480)
        for y in range(region[1],region[3]):
            for x in range(region[0],region[2]):
                at=y*640+x
                if not opaque[at] and list(pixels[at*3:at*3+3])==color:mask[at]=1
        rows.append(dict(name=name,region=region,nativeRGB=color,count=sum(mask),sha256=hashlib.sha256(mask).hexdigest()))
    return rows


def compare(frame,browser=None,palette_calls=0):
    native=Image.open(frame).convert('RGB')
    if native.size!=(640,480):raise ValueError('Expected original640x480 capture')
    expected=actor(palette_calls=palette_calls);guest=native.tobytes();pairs=defaultdict(Counter);opaque=bytearray(640*480)
    for i in range(640*480):
        if expected[i*4+3]:opaque[i]=1;pairs[tuple(expected[i*4:i*4+3])][tuple(guest[i*3:i*3+3])]+=1
    matched=sum(counts.most_common(1)[0][1]for counts in pairs.values())
    result=dict(frameSha256=hashlib.sha256(frame.read_bytes()).hexdigest(),viewport=[640,480],pose=dict(head=1,arm=2,sleeve=1),
        paletteFixtureCalls=palette_calls,comparedOpaquePixels=sum(opaque),paletteMappedPixels=matched,exceptions=sum(opaque)-matched,
        mapping=[dict(sourceRGB=color,nativeRGB=counts.most_common(1)[0][0],support=counts.most_common(1)[0][1],compared=sum(counts.values()))for color,counts in sorted(pairs.items())])
    if browser:
        rendered=Image.open(browser).convert('RGB')
        if rendered.size!=native.size:raise ValueError('Production viewport mismatch')
        pixels=rendered.tobytes();matched=sum(opaque[i] and pixels[i*3:i*3+3]==expected[i*4:i*4+3]for i in range(640*480))
        result['browser']=dict(sha256=hashlib.sha256(browser.read_bytes()).hexdigest(),exactSourceActorPixels=matched)
        if palette_calls:
            color=bytes([255,0,255] if palette_calls%2 else [191,63,0])
            actual=bytearray(pixels[i:i+3]==color for i in range(0,len(pixels),3))
            original=bytearray(guest[i:i+3]==color for i in range(0,len(guest),3))
            result['browser']['changedColorMask']=dict(rgb=list(color),nativeCount=sum(original),productionCount=sum(actual),
                missing=sum(a and not b for a,b in zip(original,actual)),extra=sum(b and not a for a,b in zip(original,actual)),
                nativeSha256=hashlib.sha256(original).hexdigest(),productionSha256=hashlib.sha256(actual).hexdigest())
    result['surfaceMasks']=surface_masks(frame,opaque) if palette_calls%2 else []
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('frame',type=Path)
    parser.add_argument('--browser',type=Path);parser.add_argument('--palette-calls',type=int,choices=range(9),default=0)
    args=parser.parse_args();print(json.dumps(compare(args.frame,args.browser,args.palette_calls),indent=2))
