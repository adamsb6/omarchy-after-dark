#!/usr/bin/env python3
"""Reproduce original Food Dispenser hardware and source-defined bitmap banks.

Native Windows frames remain private. The recipe records every input hash,
observed pose and whole-instrument RGB golden. The moving button's83 original
initializer primitives create its color and monochrome-mask planes. Resource3601
retains its original alpha and uses the measured native palette realization.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'all/art/startrek/ship-panels'


def food_parts(first,second):
    widths=[0,75,16,31,32];lefts=[0,0,75,91,122]
    total=widths[first]+widths[second]
    if total+15>=117:second=0;total=widths[first]
    result=[dict(source=[lefts[first],0,widths[first],51],x=(117-total)//(3 if second else 2),y=13)]
    if second:
        # Binary64 0.6 lies below3/5. x87's extra precision preserves the
        # difference at integer boundaries; the original conversion truncates.
        x=(3*(117-total)+4)//5-1+widths[first]
        result.append(dict(source=[lefts[second],0,widths[second],51],x=x,y=13))
    return result


def paint(images,pose):
    output=images['food-dispenser'].copy().convert('RGB')
    for slot,position in enumerate(pose['positions']):
        x=40+145*slot;window=Image.new('RGB',(117,64),(207,103,0))
        for part in food_parts(*pose['foods'][slot]):
            left,top,width,height=part['source'];fragment=images['food-props'].crop((left,top,left+width,top+height))
            window.paste(fragment,(part['x'],part['y']),fragment)
        door=Image.new('RGB',(117,65),(152,152,103));ImageDraw.Draw(door).line((0,64,116,64),fill=(71,71,71))
        top=max(26,position);bottom=min(90,position+65)
        if bottom>top:window.paste(door.crop((0,top-position,117,bottom-position)),(0,top-26))
        output.paste(window,(x,27))
    for index,mode in enumerate(pose['lamps']):
        if mode not in ('initial','on'):continue
        slot,lamp=divmod(index,4);output.paste(images['food-lamp-'+str(int(mode=='on'))],(45+145*slot+12*lamp,99))
    if pose['pose']:
        slot,frame,y,shadow_end=pose['pose'];x=121+145*slot
        bank=images[f'food-button-{frame}'].copy()
        if frame==0 and shadow_end>2:ImageDraw.Draw(bank).rectangle((30,2,31,shadow_end-1),fill=(87,87,87,255))
        left=max(x,35);top=max(y,92);right=min(x+40,450);bottom=min(y+32,200)
        if right>left and bottom>top:
            fragment=bank.crop((left-x,top-y,right-x,bottom-y));output.paste(fragment,(left+1,top+1),fragment)
    return output


def recover(reference):
    import numpy as np  # Optional research dependency; runtime uses the shipped banks.
    proof=json.loads((ROOT/'tools/startrek-panels-food.json').read_text());colours=proof['nativePalette']
    lookup=np.zeros(1<<24,dtype=np.uint8)
    for i,(r,g,b) in enumerate(colours):lookup[(r<<16)|(g<<8)|b]=i
    hist=np.zeros((len(colours),487*202),dtype=np.uint16);at=np.arange(487*202)
    native={}
    for frame in proof['frames']:
        path=reference/frame['frame']
        if hashlib.sha256(path.read_bytes()).hexdigest()!=frame['sha256']:raise ValueError('Unqualified native frame')
        with Image.open(path) as raw:image=raw.convert('RGB').crop(frame['crop'])
        rgb=np.array(image,dtype=np.uint32).reshape(-1,3);codes=(rgb[:,0]<<16)|(rgb[:,1]<<8)|rgb[:,2]
        np.add.at(hist,(lookup[codes],at),1)
        # Keep only the small canonical lamp samples, not all framebuffers.
        if any(mode=='on' for mode in frame['lamps']) and 'on' not in native:
            i=frame['lamps'].index('on');slot,lamp=divmod(i,4);x=45+145*slot+12*lamp;native['on']=image.crop((x,99,x+5,104))
        if frame['differentPixels']==0 and 'initial' not in native:
            i=frame['lamps'].index('initial');slot,lamp=divmod(i,4);x=45+145*slot+12*lamp;native['initial']=image.crop((x,99,x+5,104))
    body=Image.fromarray(np.array(colours,dtype=np.uint8)[hist.argmax(axis=0)].reshape(202,487,3));draw=ImageDraw.Draw(body)
    for i in range(3):draw.rectangle((40+145*i,27,156+145*i,90),fill=(152,152,103))
    with Image.open(ART/'3601.png') as raw:props=raw.convert('RGBA')
    if hashlib.sha256(props.tobytes()).hexdigest()!=proof['sourceArtPixelsSha256']:raise ValueError('Unqualified original resource3601')
    props.putdata([tuple(proof['propPixelMap'][','.join(map(str,p[:3]))])+p[3:] if p[3] else p for p in props.get_flattened_data()])
    button=Image.new('RGB',(200,32));mask=Image.new('RGB',(200,32),'white')
    for command in proof['buttonProgram']:
        plane=mask if command['plane'] else button;draw=ImageDraw.Draw(plane);colour=tuple(v>>8 for v in command['colour'])
        if not command['plane']:colour=tuple(proof['buttonPixelMap'][','.join(map(str,colour))])
        if command['kind']=='fillRect':
            x,y,r,b=command['rect'];draw.rectangle((x,y,r-1,b-1),fill=colour)
        else:
            a,b=command['a'][:],command['b'][:]
            if a==b:continue
            if a[0]==b[0]:b[1]-=1 if b[1]>a[1] else -1
            elif a[1]==b[1]:b[0]-=1 if b[0]>a[0] else -1
            else:raise ValueError('Unqualified diagonal button line')
            draw.line([tuple(a),tuple(b)],fill=colour)
    button=button.convert('RGBA');button.putalpha(mask.convert('L').point(lambda value:255-value))
    return {'food-dispenser':body,'food-props':props,**{f'food-button-{i}':button.crop((40*i,0,40*i+40,32)) for i in range(5)},
        'food-lamp-0':native['initial'],'food-lamp-1':native['on']}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('reference_root',type=Path);args=parser.parse_args()
    images=recover(args.reference_root)
    for key,image in images.items():image.save(ART/(key+'.png'))
    proof=json.loads((ROOT/'tools/startrek-panels-food.json').read_text());matches=0
    for frame in proof['frames']:
        if frame['differentPixels']!=0:continue
        if hashlib.sha256(paint(images,frame).tobytes()).hexdigest()!=frame['pixelsSha256']:raise ValueError('Native pose no longer matches')
        matches+=1
    print(matches,'entire native food-dispenser poses match;original83-primitive button/mask banks reproduced')


if __name__=='__main__':main()
