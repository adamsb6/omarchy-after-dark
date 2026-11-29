#!/usr/bin/env python3
"""Compare an original Windows Kirk frame with a source-composed actor pose.

The optional browser image is a production trek_snapshot --kirk-pose output.
Only pixels under the source actor's final opaque mask are compared; this does
not qualify background animation, hidden pixels, palette-manager emulation or
the full camera clock. A single sourceRGB -> guestRGB mapping is fitted and
reported (VGA16 may collapse colors); exceptions are counted, never hidden.
No original capture or duplicate artwork is written. Requires optional Pillow.
"""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageOps
from adextract import extract
from adstartrek import bitmap_data,resource_classes
from adstartrek_actors import SOURCE_HASHES,mission_data


def compare(source,frame,pose,eyes=False,mouth=False,browser=None):
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_HASHES['MISSION.AD']:
        raise ValueError('Unqualified original Mission module')
    guest=Image.open(frame).convert('RGB')
    if guest.size!=(640,480):raise ValueError('Expected original640x480 viewport')
    if not 1<=pose<=21:raise ValueError('Expected source global pose1..21')
    kirk=mission_data(source)['kirk'];head,torso,arm=kirk['poseComponents'][pose-1]
    if head>9 and (eyes or mouth):raise ValueError('Turning overlays require a separate retained selector')
    _,resources=extract(source);art=bitmap_data(resources);classes=resource_classes(resources)
    composed=Image.new('RGBA',guest.size);parts=[]
    def paint(name,index=None):
        table=kirk[name];rid=table['bitmap'] if index is None else table['bitmap']+table['frames'][index]
        xy=table['xy'] if index is None else table['positions'][index]
        resource,image,_=next(item for item in art[rid] if classes[item[0].type]=='SICT')
        mask=next(image for resource,image,depth in art[rid] if depth==1)
        image=image.convert('RGBA');image.putalpha(ImageOps.invert(mask.convert('L')))
        composed.alpha_composite(image,(320+xy[0],240+xy[1]))
        parts.append(dict(component=name,bitmap=rid,origin=[320+xy[0],240+xy[1]],
            sourceSha256=hashlib.sha256(resource.data).hexdigest()))
    paint('legs');paint('torso',torso);paint('head',head)
    if eyes:paint('eyes',head)
    if mouth:paint('mouth',head)
    paint('arm',arm)
    pairs=defaultdict(Counter)
    for source_pixel,target in zip(composed.getdata(),guest.getdata()):
        if source_pixel[3]:pairs[source_pixel[:3]][target]+=1
    mapping={color:counts.most_common(1)[0][0] for color,counts in pairs.items()}
    compared=sum(sum(counts.values()) for counts in pairs.values())
    matched=sum(counts[mapping[color]] for color,counts in pairs.items())
    result=dict(sourceSha256=SOURCE_HASHES['MISSION.AD'],frameSha256=hashlib.sha256(frame.read_bytes()).hexdigest(),
        variant='SICT with original MICT silhouette',viewport=[640,480],globalPose=pose,head=head,torso=torso,arm=arm,
        eyesVisible=bool(eyes),mouthVisible=bool(mouth),parts=parts,comparedOpaquePixels=compared,
        paletteMappedPixels=matched,exceptions=compared-matched,
        paletteMapping=[dict(sourceRGB=color,nativeRGB=mapping[color],support=counts[mapping[color]],compared=sum(counts.values()))
            for color,counts in sorted(pairs.items())])
    if browser:
        rendered=Image.open(browser).convert('RGB')
        if rendered.size!=guest.size:raise ValueError('Production/browser size mismatch')
        expected=list(composed.getdata());render=list(rendered.getdata());native=list(guest.getdata())
        result['browser']=dict(sha256=hashlib.sha256(browser.read_bytes()).hexdigest(),
            exactSourceRGBPixels=sum(s[3] and tuple(r)==s[:3] for s,r in zip(expected,render)),
            paletteMappedNativePixels=sum(s[3] and mapping.get(tuple(r))==g for s,r,g in zip(expected,render,native)))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path);parser.add_argument('frame',type=Path);parser.add_argument('pose',type=int)
    parser.add_argument('--eyes',action='store_true');parser.add_argument('--mouth',action='store_true')
    parser.add_argument('--browser',type=Path);args=parser.parse_args()
    print(json.dumps(compare(args.source,args.frame,args.pose,args.eyes,args.mouth,args.browser),indent=2))
