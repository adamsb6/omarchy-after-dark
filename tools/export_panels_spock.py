#!/usr/bin/env python3
"""Recover original SpockScreen GDI raster from recurring Windows states.

The four moire states must recur in independent native frames. Original12
constructor commands label the phase by their palette-entry classes; native
pixels supply the exact GDI polygon/ellipse raster, not Pillow's approximation.
Construction and partially painted frames are explicitly counted as exclusions.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
FRAMES=Path('captures/star-trek-1992/ship-panels/cirrus256-bitmap/spocks-screen/take-002/frames')
PLOT=(38,28,270,260)
COLORS=[(0,0,0),(48,56,56),(96,119,119),(144,175,175)]


def recover(reference,layout):
    samples=[];counts=Counter();images={}
    for path in sorted((reference/FRAMES).glob('*.png')):
        with Image.open(path) as raw:image=raw.convert('RGB')
        box=image.getbbox()
        if not box or (box[2]-box[0],box[3]-box[1])!=(457,292):continue
        image=image.crop(box);plot=image.crop((39,29,271,261));pixel=plot.tobytes()
        if all(c in set(plot.get_flattened_data())for c in COLORS[1:]):counts[pixel]+=1;images.setdefault(pixel,image)
        samples.append((path,box,image,pixel))
    repeated=[(pixel,count)for pixel,count in counts.most_common()if count>=20]
    if len(repeated)!=4:raise ValueError('Need exactly four repeatedly observed native phases')
    # This approximate raster is ONLY a class-label oracle. Its boundary
    #pixels are never exported or counted as exact native pixel matches.
    original=Image.new('RGB',(270,264));draw=ImageDraw.Draw(original)
    polygons=[c for c in layout['commands']if c['kind']=='fillPolygon'and c['canvas']!=524288]
    if len(polygons)!=160:raise ValueError('Expected128 colored and32 grey source polygons')
    source_colors=[(255,255,204),(255,255,153),(255,255,102),(255,255,51)]
    for polygon in polygons:draw.polygon([tuple(p)for p in polygon['points']],fill=tuple(n>>8 for n in polygon['colour']))
    modes={};phase_evidence=[]
    for pixel,count in repeated:
        image=Image.frombytes('RGB',(232,232),pixel);scores=[]
        for phase in range(4):
            compared=matched=0
            for y in range(232):
                for x in range(232):
                    rgb=original.getpixel((x+9,y+7));native=image.getpixel((x,y))
                    if rgb not in source_colors or native not in COLORS:continue
                    compared+=1;matched+=native==COLORS[(source_colors.index(rgb)+phase)%4]
            scores.append(matched)
        phase=max(range(4),key=lambda n:scores[n])
        # GDI and Pillow differ along thousands of one-pixel ray edges.
        #Require an unambiguous class rotation, not a false raster identity.
        ordered=sorted(scores,reverse=True)
        if phase in modes or ordered[0]<.70*sum(scores) or ordered[0]<2*ordered[1]:
            raise ValueError('Native phase labeling ambiguous: '+str(scores))
        modes[phase]=image;phase_evidence.append(dict(phase=phase,observations=count,classLabelScores=scores))
    lamps=layout['lamps'];native_lamps=[]
    for lamp in lamps:
        left,top,right,bottom=lamp['rect'];x,y=lamp['inner'][:2];pairs=Counter()
        for _,_,image,_ in samples:pairs[(image.getpixel((left+1,top+1)),image.getpixel((x+1,y+1)))]+=1
        on=[(pair,count)for pair,count in pairs.items()if pair[0]!=pair[1]]
        if len(on)!=1:raise ValueError('Native lamp state must have one stable source-defined color pair')
        (edge,bright),_=on[0];native_lamps.append(dict(**lamp,edgeRGB=list(edge),brightRGB=list(bright),offRGB=[32,32,32]))
    body=images[repeated[0][0]].copy();draw=ImageDraw.Draw(body);draw.rectangle((39,29,270,260),fill='black')
    for lamp in lamps:
        l,t,r,b=lamp['rect'];draw.rectangle((l+1,t+1,r,b),fill=(32,32,32))
    proof=dict(schema=1,source='PANELS12:0540..1b4b/1b4c..281d; native Cirrus256 bitmap-mode GDI raster',
        bounds=[457,292],origin=[-1,-1],plot=list(PLOT),lamps=native_lamps,phases=phase_evidence,
        sourcePolygons=polygons,frames=[],matched=0,excluded=0,
        limitations=['Native DAC realization retained in extracted procedural artwork.',
            'Phase labels use original source palette classes; approximate Pillow boundary pixels are not exported.',
            'Construction and partially painted frames remain reported exclusions.',
            'Native wall clock, shared module seed and audio/video synchronization are unqualified.'])
    for path,box,image,pixel in samples:
        phase=next((n for n,bank in modes.items()if bank.tobytes()==pixel),None);states=[]
        for lamp in native_lamps:
            x,y=lamp['inner'][:2];rgb=image.getpixel((x+1,y+1))
            states.append(int(tuple(lamp['brightRGB'])==rgb))
        candidate=body.copy();draw=ImageDraw.Draw(candidate)
        if phase is not None:candidate.paste(modes[phase],(39,29))
        for on,lamp in zip(states,native_lamps):
            if not on:continue
            for key,color in [('rect','edgeRGB'),('inner','brightRGB')]:
                l,t,r,b=lamp[key];draw.rectangle((l+1,t+1,r,b),fill=tuple(lamp[color]))
        different=sum(a!=b for a,b in zip(candidate.get_flattened_data(),image.get_flattened_data()))
        match=phase is not None and different==0;proof['matched'if match else'excluded']+=1
        proof['frames'].append(dict(frame=str(FRAMES/path.name),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            crop=list(box),phase=phase,lamps=states,differentPixels=different,
            pixelsSha256=hashlib.sha256(image.tobytes()).hexdigest(),matched=match))
    if proof['matched']<190:raise ValueError('Insufficient complete native instrument matches')
    return body,modes,proof


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('reference',type=Path);parser.add_argument('layout',type=Path)
    args=parser.parse_args();oracle=json.loads(args.layout.read_text());body,phases,proof=recover(args.reference,oracle['layout'])
    proof['sourceHashes']=oracle['sourceHashes'];proof['assets']={};art=ROOT/'all/art/startrek/ship-panels'
    for key,image in [('spocks-screen',body)]+[(f'spocks-screen-phase-{i}',phases[i])for i in range(4)]:
        path=art/(key+'.png');image.save(path);proof['assets'][key]=dict(file=path.name,w=image.width,h=image.height,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (ROOT/'tools/startrek-panels-spock.json').write_text(json.dumps(proof,separators=(',',':'))+'\n')
    print(proof['matched'],'complete native frames match;',proof['excluded'],'construction/partial frames excluded')
