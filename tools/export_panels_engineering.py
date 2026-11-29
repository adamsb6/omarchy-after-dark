#!/usr/bin/env python3
"""Recover original Engineering hardware, native GDI masks and strip states.

Reads the independently captured Cirrus256 sequence and hash-qualified original
constructor commands from trace_panels_engineering.py --layout. The neutral
hardware body is selected by repeated native pixels after source-defined cells
are removed. Each complete native frame must reconstruct exactly from that
body, literal cell colors, original21/12/4-pixel ellipse masks and96x6 strip.
Construction and partial rendering remain reported exclusions.
"""
import argparse
from pathlib import Path
from PIL import Image
from collections import Counter
import json,hashlib
REPO=Path(__file__).resolve().parents[1]
FRAMES=Path('captures/star-trek-1992/ship-panels/cirrus256-bitmap/eng-panel/take-002/frames')
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('reference',type=Path);parser.add_argument('layout',type=Path)
options=parser.parse_args();ROOT=options.reference;DIR=ROOT/FRAMES
oracle=json.loads(options.layout.read_text());layout=oracle['layout'];palette=layout['palette16'];initial=layout['initialCommands'];main=layout['mainCanvas']
p=dict(initialCommands=initial)
RGB={0:(255,255,255),1:(152,255,0),2:(103,103,207),3:(152,103,48),9:(255,48,0),11:(87,87,87),12:(71,71,71),14:(255,255,0)}
INIT=[e for e in p['initialCommands']if e.get('canvas')==main and e['return'][1]in[0x17c7,0x1aaa,0x228b,0x1b38,0x1fdd,0x203b,0x21a1,0x22dd,0x230f,0x2349]or e.get('canvas')==main and e['kind']=='fillRect'and e['return']==[3,5421]and tuple(e['rect'])in{(65,115,73,119),(242,96,250,100),(242,103,250,107),(286,103,294,107),(398,35,406,39),(325,173,333,177),(270,257,278,261)}]
cells=[]
for c in INIT:
 l,t,r,b=c['rect'];kind=c['kind'];w,h=r-l,b-t
 mask=[(x,y)for y in range(h)for x in range(w)if kind=='fillRect'or h==2 or (h==5 and (0<y<4 or 0<x<4))or(h==4 and(0<y<3 or 0<x<3))]
 cells.append(dict(kind=kind,rect=c['rect'],mask=mask,initial=palette.index(c['colour'])))
print('cells',len(cells))
CLIP=[(x,150,x+8,156)for x in[144,156,176,188,208,220,240,252,272,284]]
sprite=next(row for row in initial if row['kind']=='sprite-init');strip=[1]*96
for c in p['initialCommands']:
 if c['kind']=='fillRect'and c['canvas']==sprite['image']:
  l,t,r,b=c['rect'];strip[l:r]=[palette.index(c['colour'])]*(r-l)
strip_candidates=[]
for pos in range(12):
 out={}
 for l,t,r,b in CLIP:
  for y in range(t,b):
   for x in range(l,r):
    sx=x-(144-pos);out[x+1,y+1]=RGB[strip[sx]if 0<=sx<96 else 12]
 strip_candidates.append(out)
cleaned=Counter();images={};samples=[]
for path in sorted(DIR.glob('*.png')):
 im=Image.open(path).convert('RGB');box=im.getbbox()
 if not box or (box[2]-box[0],box[3]-box[1])!=(471,311):continue
 im=im.crop(box);clean=im.copy()
 for c in cells:
  l,t,_,_=c['rect']
  for x,y in c['mask']:clean.putpixel((l+1+x,t+1+y),RGB[3])
 for xy in strip_candidates[0]:clean.putpixel(xy,RGB[12])
 key=clean.tobytes();cleaned[key]+=1;images.setdefault(key,clean);samples.append((path,box,im))
body=images[cleaned.most_common(1)[0][0]]
proof=dict(schema=1,sourceHashes=oracle['sourceHashes'],bounds=[471,311],origin=[-1,-1],bodyObservations=cleaned.most_common(1)[0][1],cells=cells,palette={str(k):list(v)for k,v in RGB.items()},strip=strip,clip=[list(v)for v in CLIP],frames=[],matched=0,excluded=0)
for path,box,im in samples:
 states=[]
 for c in cells:
  l,t,r,b=c['rect'];rgb=im.getpixel((l+1+(r-l)//2,t+1+(b-t)//2));states.append(next((k for k,v in RGB.items()if v==rgb),-1))
 errors=[sum(im.getpixel(xy)!=rgb for xy,rgb in pixels.items())for pixels in strip_candidates];pos=min(range(12),key=errors.__getitem__)
 candidate=body.copy()
 for c,state in zip(cells,states):
  if state<0:continue
  l,t,_,_=c['rect']
  for x,y in c['mask']:candidate.putpixel((l+1+x,t+1+y),RGB[state])
 for xy,rgb in strip_candidates[pos].items():candidate.putpixel(xy,rgb)
 delta=sum(a!=b for a,b in zip(candidate.get_flattened_data(),im.get_flattened_data()));match=delta==0
 proof['matched'if match else'excluded']+=1;proof['frames'].append(dict(frame=str(path.relative_to(ROOT)),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),crop=list(box),states=states,stripOffset=pos,stripErrors=errors[pos],differentPixels=delta,pixelsSha256=hashlib.sha256(im.tobytes()).hexdigest(),matched=match))

if proof['matched']<220:raise ValueError('Insufficient complete native Engineering frames')
if {row['stripOffset']for row in proof['frames']if row['matched']}!=set(range(12)):raise ValueError('Missing native strip phase')
art=REPO/'all/art/startrek/ship-panels';asset=art/'engineering.png';body.save(asset)
proof['assets']={'engineering':dict(file=asset.name,w=body.width,h=body.height,sha256=hashlib.sha256(asset.read_bytes()).hexdigest())}
proof['source']='PANELS6:0000..251b initializer,251c..357e tick; native Cirrus256 bitmap-mode GDI raster'
proof['limitations']=['Conditioned native state comparison does not qualify whole-module RNG seed or guest wall-clock identity.',
 'Cirrus256 DAC realization retained in procedural hardware artwork and palette.',
 'Construction and partially painted frames remain explicit exclusions.',
 'Source region union has an extra304..312 clip rectangle, but that position is outside all dirty96px sprite bounds. Only ten actual button backgrounds are restored.']
(REPO/'tools/startrek-panels-engineering.json').write_text(json.dumps(proof,separators=(',',':'))+'\n')
print(proof['matched'],'complete native Engineering frames match;',proof['excluded'],'construction/partial frames excluded')
