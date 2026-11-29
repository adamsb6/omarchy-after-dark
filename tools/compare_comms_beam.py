#!/usr/bin/env python3
"""Compose source-executed Beam palette/texture through the original font mask.

This is a declared logical8-bit/mono contract, not a native GDI screenshot.
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]


def compose(pose):
    manifest=json.loads((ROOT/'all/art/startrek/communications/index.json').read_text())
    font=manifest['fonts'][pose['fontId']]
    atlas=Image.open(ROOT/'all/art/startrek/communications'/manifest['bitmaps'][font['bitmap']]['file']).getchannel('A')
    left,top,right,bottom=pose['bounds'];width=right-left;height=bottom-top
    coverage=Image.new('L',(width,height))
    for line,text in enumerate(pose['lines']):
        advances=[]
        for char in text:
            index=ord(char)-33
            advances.append((font['offsets'][index+1]if index+1<len(font['offsets'])else atlas.width)-font['offsets'][index]
                            if 0<=index<len(font['offsets'])else font['space'])
        x=width//2-sum(advances)//2;y=line*(font['ascent']+font['descent']+2)
        for char,advance in zip(text,advances):
            index=ord(char)-33
            if 0<=index<len(font['offsets']):
                glyph=atlas.crop((font['offsets'][index],0,font['offsets'][index]+advance,atlas.height))
                coverage.paste(255,(x,y,x+advance,y+atlas.height),glyph)
            x+=advance
    texture={(x-left,y-top):index for x,y,index in pose['texturePixels']}
    palette=pose['beam']['palette'];out=Image.new('RGB',(pose['width'],pose['height']))
    ink=0
    for y in range(height):
        for x in range(width):
            if coverage.getpixel((x,y))and 0<=x+left<out.width and 0<=y+top<out.height:
                index=texture[x,y%8]-pose['beam']['offset']
                out.putpixel((x+left,y+top),tuple(value>>8 for value in palette[index]));ink+=1
    return out,ink


def qualify(pose,production=None):
    expected,ink=compose(pose)
    result=dict(contract='Original-code palette/texture plus logical bitmap-font stencil',pixels=expected.width*expected.height,
                inkPixels=ink,rgbSHA256=hashlib.sha256(expected.tobytes()).hexdigest())
    if production:
        actual=Image.open(production).convert('RGB')
        if actual.size!=expected.size:raise ValueError('Production viewport differs from the original source pose')
        left=expected.tobytes();right=actual.tobytes()
        result['differentPixels']=sum(left[i:i+3]!=right[i:i+3]for i in range(0,len(left),3))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture',type=Path,default=ROOT/'tests/fixtures/comms-beam-page.json')
    parser.add_argument('--pose-output',type=Path)
    parser.add_argument('--expected-output',type=Path)
    parser.add_argument('--production',type=Path)
    options=parser.parse_args();pose=json.loads(options.fixture.read_text())['rasterProof']
    if pose is None:raise ValueError('Fixture did not reach the1200ms palette sample')
    if options.pose_output:options.pose_output.write_text(json.dumps(pose,separators=(',',':'))+'\n')
    if options.expected_output:compose(pose)[0].save(options.expected_output)
    print(json.dumps(qualify(pose,options.production),indent=2))


if __name__=='__main__':main()
