#!/usr/bin/env python3
"""Qualify finite Communications font/ink pairs against private native captures.

Only hashes, crop coordinates and pixel counts are returned. Original guest
frames and imported font atlases remain private/local; no host audio is played.
This is a glyph raster/ink proof, not whole-scene or AV timing qualification.
"""
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops, ImageOps

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'all/art/startrek/communications'
CASES=[
    dict(style='subspace-24',frame=200,font='103',text='C',xy=[126,188],
         originalRGBWords=[65280,48128,4352],nativeRGB=[255,191,16]),
    dict(style='hortavetica-22',frame=75,font='104',text='C',xy=[168,223],
         originalRGBWords=[34816,30464,36864],nativeRGB=[136,119,144]),
    dict(style='zap-klingon-30',frame=75,font='103',text='INTERCEPTED',cropToInk=True,
         originalRGBWords=[65535,0,0],nativeRGB=[255,0,0]),
]
# Finite logical bitmap RGB -> observed original Cirrus256 realization. This
# table is qualified only for these Communications actor banks, not arbitrary
# pens/palettes. Native frame75 establishes Horta colors; frames50/100/125
# independently verify all three poses. Frame200 establishes redshirt colors;
# frames300/325 verify separate native poses/directions with the same mapping.
HORTA_NATIVE_PALETTE=[
 [[153,102,51],[152,103,48]],[[102,102,0],[103,103,0]],[[68,68,68],[71,71,71]],
 [[0,0,51],[0,0,48]],[[51,102,102],[48,103,103]],[[153,51,0],[152,48,0]],
 [[102,51,0],[103,48,0]],[[102,0,0],[103,0,0]],[[204,153,102],[207,152,103]],
 [[119,119,119],[119,119,119]],[[51,51,0],[48,48,0]],[[136,0,0],[136,0,0]],
 [[0,51,51],[0,48,48]],[[0,0,0],[0,0,0]],[[34,0,0],[32,0,0]],
 [[153,102,102],[152,103,103]],[[68,0,0],[71,0,0]],[[153,0,0],[152,0,0]],
 [[187,0,0],[184,0,0]],[[17,17,17],[16,16,16]],[[34,34,34],[32,32,32]],
]
ACTORS=[
 dict(frame=50,bitmap=1642,xy=[142,215],flip=False),
 dict(frame=75,bitmap=1641,xy=[280,215],flip=False),
 dict(frame=100,bitmap=1640,xy=[418,215],flip=False),
 dict(frame=125,bitmap=1641,xy=[550,215],flip=False),
 dict(frame=200,bitmap=1626,xy=[334,237],flip=True),
 dict(frame=300,bitmap=1626,xy=[63,268],flip=False),
 dict(frame=325,bitmap=1628,xy=[182,268],flip=False),
]


def qualify(reference):
    manifest=json.loads((ART/'index.json').read_text())
    result=[]
    for case in CASES:
        relative=Path('captures/star-trek-1992/communications/cirrus256-bitmap')/case['style']/'take-001/frames'/f"{case['frame']:06}.png"
        path=reference/relative
        with Image.open(path) as original:
            original=original.convert('RGB')
            mask=Image.new('L',original.size)
            mask.putdata([255 if pixel==tuple(case['nativeRGB']) else 0 for pixel in original.get_flattened_data()])
        font=manifest['fonts'][case['font']]
        with Image.open(ART/(font['bitmap']+'.png')) as atlas:
            alpha=atlas.getchannel('A')
            widths=[]
            for char in case['text']:
                index=ord(char)-font['first']
                widths.append(font['offsets'][index+1]-font['offsets'][index])
            expected=Image.new('L',(sum(widths),alpha.height))
            x=0
            for char,width in zip(case['text'],widths):
                offset=font['offsets'][ord(char)-font['first']]
                expected.paste(alpha.crop((offset,0,offset+width,alpha.height)),(x,0))
                x+=width
        if case.get('cropToInk'):
            box=mask.getbbox()
            observed=mask.crop(box)
            expected=expected.crop(expected.getbbox())
        else:
            x,y=case['xy'];box=(x,y,x+expected.width,y+expected.height)
            observed=mask.crop(box)
        if expected.size!=observed.size:
            raise ValueError((case['style'],'Native glyph bounds changed',expected.size,observed.size))
        different=sum(value!=0 for value in ImageChops.difference(expected,observed).get_flattened_data())
        if different:raise ValueError((case['style'],'Native glyph pixels changed',different))
        result.append({**case,'capture':str(relative),'frameSHA256':hashlib.sha256(path.read_bytes()).hexdigest(),
                       'bounds':list(box),'maskSHA256':hashlib.sha256(expected.tobytes()).hexdigest(),
                       'inkPixels':sum(value!=0 for value in expected.get_flattened_data()),'differentPixels':different})
    actors=[]
    palette={tuple(a):tuple(b)for a,b in HORTA_NATIVE_PALETTE}
    for case in ACTORS:
        relative=Path('captures/star-trek-1992/communications/cirrus256-bitmap/hortavetica-22/take-001/frames')/f"{case['frame']:06}.png"
        with Image.open(reference/relative)as image:native=image.convert('RGB')
        asset=ART/(str(case['bitmap'])+'.png')
        with Image.open(asset)as image:
            image=image.convert('RGBA')
            if case['flip']:image=ImageOps.mirror(image)
            pixels=image.load();dx,dy=case['xy'];count=0;different=0
            for y in range(image.height):
                for x in range(image.width):
                    pixel=pixels[x,y]
                    if not pixel[3]:continue
                    count+=1
                    if palette[pixel[:3]]!=native.getpixel((dx+x,dy+y)):different+=1
        if different:raise ValueError(('Native Horta actor pixels changed',case,different))
        actors.append({**case,'capture':str(relative),'frameSHA256':hashlib.sha256((reference/relative).read_bytes()).hexdigest(),
                       'assetSHA256':hashlib.sha256(asset.read_bytes()).hexdigest(),'opaquePixels':count,'differentPixels':different})
    return dict(schemaVersion=1,scope='Finite native original font masks, realized ink RGB and opaque actor-bank pixels only',
                cases=result,actorPalette=HORTA_NATIVE_PALETTE,actors=actors)


if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: compare_comms_typography.py PRIVATE_REFERENCE_VM_DIRECTORY')
    print(json.dumps(qualify(Path(sys.argv[1])),indent=2))
