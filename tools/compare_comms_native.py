#!/usr/bin/env python3
"""Compare a recovered Communications compositor state with private Windows pixels.

No original capture, artwork or audio is exported. Poses contain only original
resource references, decoded characters, observed positions and clip rectangles.
This qualifies a fixed compositor state, not the native random stream or AV time.
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'all/art/startrek/communications'
HORTA_POSE=ROOT/'tests/fixtures/comms-horta-native-pose.json'
HORTA_CAPTURE=Path('captures/star-trek-1992/communications/cirrus256-bitmap/hortavetica-22/take-001/frames/000075.png')


def compose_horta():
    data=json.loads((ART/'index.json').read_text());source=data['commsSource']['horta'];pose=json.loads(HORTA_POSE.read_text())
    output=Image.new('RGBA',(pose['width'],pose['height']),(0,0,0,255));font=data['fonts']['104']
    with Image.open(ART/(font['bitmap']+'.png'))as image:atlas=image.getchannel('A')
    for row in pose['visible']:
        layer=Image.new('RGBA',output.size);x,y,right,bottom=row['rect']
        ImageDraw.Draw(layer).rectangle((x,y,right-1,bottom-1),fill=(0,0,0,255))
        if row['glyph']is not None and ord(row['glyph'])>=font['first']:
            index=ord(row['glyph'])-font['first'];left=font['offsets'][index]
            edge=font['offsets'][index+1]if index+1<len(font['offsets'])else atlas.width
            layer.paste((136,119,144,255),(x,y),atlas.crop((left,0,edge,atlas.height)))
        elif row['glyph']is None:raise ValueError('Rare monochrome NO KILL tile is not native-qualified by this pose')
        left,top,right,bottom=row['clip'];clip=Image.new('L',output.size)
        ImageDraw.Draw(clip).rectangle((left,top,right-1,bottom-1),fill=255)
        layer.putalpha(ImageChops.multiply(clip,layer.getchannel('A')));output=Image.alpha_composite(output,layer)
    palette={tuple(a):tuple(b)for a,b in source['actorPalette']}
    for name in ['horta','redshirt']:
        bank=source[name];atlas=Image.new('RGBA',(bank['offsets'][-1],bank['height']))
        for index,rid in enumerate(bank['frames']):
            with Image.open(ART/(str(rid)+'.png'))as image:
                atlas.paste(image.convert('RGBA'),(bank['offsets'][index],0))
        pixels=atlas.load()
        for y in range(atlas.height):
            for x in range(atlas.width):
                rgba=pixels[x,y]
                if rgba[3]:pixels[x,y]=(*palette[rgba[:3]],rgba[3])
        if not pose['direction']:atlas=ImageOps.mirror(atlas)
        actor=pose[name];x,y,right,bottom=actor['rect'];image=atlas.crop(actor['image'])
        if image.size!=(right-x,bottom-y):raise ValueError('Original Horta pose does not scale source pixels')
        output.alpha_composite(image,(x,y))
    return output.convert('RGB')


def compose_subspace(size):
    if size not in [10,24]:raise ValueError('Qualified Subspace font sizes are10 and24')
    data=json.loads((ART/'index.json').read_text());source=data['commsSource']['subspace']
    pose=json.loads((ROOT/f'tests/fixtures/comms-subspace{size}-native-pose.json').read_text())
    output=Image.new('RGB',(pose['width'],pose['height']))
    for event in pose['commands']:
        if event['kind']=='image':
            with Image.open(ART/(event['rid']+'.png'))as image:logo=image.convert('RGBA')
            palette={tuple(a):tuple(b)for a,b in source['logoPalette']};pixels=logo.load()
            for y in range(logo.height):
                for x in range(logo.width):
                    rgba=pixels[x,y]
                    if rgba[3]:pixels[x,y]=(*palette[rgba[:3]],rgba[3])
            x,y,right,bottom=event['rect']
            if logo.size!=(right-x,bottom-y):raise ValueError('Original Subspace logo must not be scaled')
            output.paste(logo,(x,y),logo.getchannel('A'))
        elif event['kind']=='text':
            font=data['fonts'][event['font']];x,y=event['xy'];y-=font['ascent']
            with Image.open(ART/(font['bitmap']+'.png'))as image:atlas=image.getchannel('A')
            ink=source['inks'][','.join(map(str,event['colour']))]
            for char in event['text']:
                index=ord(char)-font['first']
                if not 0<=index<len(font['offsets']):x+=font['space'];continue
                left=font['offsets'][index];right=font['offsets'][index+1]if index+1<len(font['offsets'])else atlas.width
                output.paste(ink,(x,y),atlas.crop((left,0,right,atlas.height)));x+=right-left
        else:raise ValueError('Frozen Subspace reference only contains original image and text commands')
    return output


def qualify_subspace(reference,size,rendered=None):
    capture=Path(f'captures/star-trek-1992/communications/cirrus256-bitmap/subspace-{size}/take-001/frames/000200.png')
    pose=ROOT/f'tests/fixtures/comms-subspace{size}-native-pose.json'
    with Image.open(reference/capture)as image:native=image.convert('RGB')
    composed=compose_subspace(size)
    differences=sum(pixel!=(0,0,0)for pixel in ImageChops.difference(composed,native).get_flattened_data())
    if differences:raise ValueError(('Native Subspace compositor differs',size,differences))
    result=dict(schemaVersion=1,module='communications',style='Subspace'+str(size),capture=str(capture),
        captureSHA256=hashlib.sha256((reference/capture).read_bytes()).hexdigest(),poseSHA256=hashlib.sha256(pose.read_bytes()).hexdigest(),
        rgbSHA256=hashlib.sha256(native.tobytes()).hexdigest(),comparedPixels=native.width*native.height,differentPixels=differences,
        scope='One complete original Windows visible compositor state; original bitmap fonts and finite logo/pen realization. No native RNG, callback cadence or AV sync claim.')
    if rendered is not None:
        with Image.open(rendered)as image:production=image.convert('RGB')
        if production.size!=native.size:raise ValueError('Production viewport differs from native capture')
        result['productionDifferentPixels']=sum(pixel!=(0,0,0)for pixel in ImageChops.difference(production,native).get_flattened_data())
        if result['productionDifferentPixels']:raise ValueError(('Production Subspace differs',size,result['productionDifferentPixels']))
    return result


def qualify_horta(reference,rendered=None):
    with Image.open(reference/HORTA_CAPTURE)as image:native=image.convert('RGB')
    composed=compose_horta()
    differences=sum(pixel!=(0,0,0)for pixel in ImageChops.difference(composed,native).get_flattened_data())
    if differences:raise ValueError(('Native Horta compositor differs',differences))
    result=dict(schemaVersion=1,module='communications',style='Hortavetica22',capture=str(HORTA_CAPTURE),
        captureSHA256=hashlib.sha256((reference/HORTA_CAPTURE).read_bytes()).hexdigest(),
        poseSHA256=hashlib.sha256(HORTA_POSE.read_bytes()).hexdigest(),
        rgbSHA256=hashlib.sha256(native.tobytes()).hexdigest(),comparedPixels=native.width*native.height,
        differentPixels=differences,
        scope='One recovered visible glyph/actor state; original47 invalidRect clipping and reverse list order. No native RNG, callback cadence or AV sync claim.')
    if rendered is not None:
        with Image.open(rendered)as image:production=image.convert('RGB')
        if production.size!=native.size:raise ValueError('Production viewport differs from native capture')
        result['productionDifferentPixels']=sum(pixel!=(0,0,0)for pixel in ImageChops.difference(production,native).get_flattened_data())
        if result['productionDifferentPixels']:raise ValueError(('Production Horta differs',result['productionDifferentPixels']))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('reference',type=Path)
    parser.add_argument('--rendered',type=Path);parser.add_argument('--subspace',type=int,choices=[10,24]);options=parser.parse_args()
    result=qualify_horta(options.reference,options.rendered)if options.subspace is None else qualify_subspace(options.reference,options.subspace,options.rendered)
    print(json.dumps(result,indent=2))
