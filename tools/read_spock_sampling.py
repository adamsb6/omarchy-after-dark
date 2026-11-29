#!/usr/bin/env python3
"""Decode direct native GetPixel sampling axes and finite GDI primitive masks.

Raw DDB bytes/system-palette snapshots remain diagnostics. They are deliberately
not used to infer RGB: the original selected memory DC can have another map.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def read(path, frame_counts=(8,1,1,1), mask_planes=6, depths=(8,), masks=(0,1), color_planes=2, color_bits=4, color_scale=17, primitive_actor_start=4):
    raw=Path(path).read_bytes()
    if raw[:8]!=b'FLOWER04'or raw[-8:]!=b'COMPLETE':raise ValueError('Incomplete or unqualified Spock sampling assay')
    at=16;rows=[]
    while at<len(raw)-8:
        actor,mask,axis,plane,frame,w,h,depth,stride,nlo,nhi,count=struct.unpack_from('<12H',raw,at);at+=24
        at+=1024;n=nlo+nhi*65536;bits=raw[at:at+n];at+=n;samples=[]
        if not(0<w<=256 and 0<h<=512 and depth in depths and n==stride*h):raise ValueError('Unexpected target bitmap')
        for _ in range(count):
            x,y,value=struct.unpack_from('<2HI',raw,at);at+=8;rgb=[value&255,value>>8&255,value>>16&255];scale=255 if mask else color_scale
            if value>>24 or rgb[0]!=rgb[1]or rgb[1]!=rgb[2]or rgb[0]%scale:raise ValueError('Coordinate-coded native color was not preserved')
            samples.append([x,y,rgb[0]//scale])
        cross=samples[:16];extra=samples[16:];length=w*h if axis==2 else h if axis else w
        if len(extra)!=length:raise ValueError('Missing complete native axis')
        for i,(x,y,value)in enumerate(extra):
            expected=[i%w,i//w]if axis==2 else[0,i]if axis else[i,0]
            if[x,y]!=expected:raise ValueError('Unexpected native sample coordinate')
        values=[value for _,_,value in extra]
        for x,y,value in cross:
            if value!=values[y*w+x if axis==2 else y if axis else x]:raise ValueError('Native cross-axis calibration failed')
        rows.append(dict(actor=actor,mask=mask,axis=axis,plane=plane,frame=frame,width=w,height=h,values=values,samples=count,rawSha256=hashlib.sha256(bits).hexdigest()))
    if at!=len(raw)-8:raise ValueError('Trailing native data')
    maps=[]
    for actor,frames in enumerate(frame_counts):
        for mask in masks:
            for frame in range(frames):
                record=dict(actor=actor,mask=mask,frame=frame)
                for axis in range(2):
                    planes=sorted([r for r in rows if(r['actor'],r['mask'],r['axis'],r['frame'])==(actor,mask,axis,frame)],key=lambda r:r['plane'])
                    if len(planes)!=(mask_planes if mask else color_planes):raise ValueError('Missing coordinate bitplanes')
                    record['y'if axis else'x']=[sum(row['values'][i]<<(row['plane']*(1 if mask else color_bits))for row in planes)for i in range(len(planes[0]['values']))]
                record.update(width=planes[0]['width'],height=planes[0]['height']);maps.append(record)
    primitives=[dict(actor=r['actor'],frame=r['frame'],width=r['width'],height=r['height'],ink=[1-value for value in r['values']])for r in rows if r['actor']>=primitive_actor_start]
    return dict(binarySha256=hashlib.sha256(raw).hexdigest(),caps=list(struct.unpack_from('<4H',raw,8)),records=len(rows),getPixelCalls=sum(r['samples']for r in rows),crossChecks=16*len(rows),maps=maps,primitives=primitives)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('binary',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args();result=read(args.binary);args.output.write_text(json.dumps(result,indent=2)+'\n');print(result['records'],result['getPixelCalls'],'native GetPixel checks')
