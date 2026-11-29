#!/usr/bin/env python3
"""Decode the independently captured original XPalette/device/canonical tables."""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def read(path):
    raw=Path(path).read_bytes()
    if raw[:8]not in[b'SPKPAL01',b'SP2PAL01',b'SP3PAL01']:raise ValueError('Not a native Spock palette assay')
    header=list(struct.unpack_from('<24H',raw,8));at=56
    def rows(fmt,count):
        nonlocal at
        size=struct.calcsize(fmt)*count;result=[list(r)for r in struct.iter_unpack(fmt,raw[at:at+size])];at+=size;return result
    system=rows('<4B',256);xpalette=rows('<3H',header[0])
    count=rows('<H',1)[0][0];logical=rows('<4B',count);count=rows('<H',1)[0][0];mapping=rows('<4B',count)
    count=rows('<H',1)[0][0];samples=[]
    for value in rows('<13H',count):
        samples.append(dict(input=value[:3],xPaletteNearest=value[3],mapNearest=value[4],canvasIndex=value[5]+65536*value[6],canvasRGB=value[7:10],gdiNearestRGB=[value[10]&255,value[10]>>8,value[11]&255]))
    canonical=rows('<3I',256)
    if raw[at:]!=b'COMPLETE':raise ValueError('Incomplete or unqualified native assay')
    names=['xPaletteSize','bitsPixel','planes','paletteSize','reserved','hPal','hMap','hPalXPal','canvasOffset','canvasSelector','xPaletteOffset','xPaletteSelector','cachedOffset','cachedSelector','spockModule','adModModule','masterPaletteHandle','premapPaletteHandle','screenDepth','multiModulePalette','multiModule','didSwap','canSwap','reservedWord']
    return dict(sha256=hashlib.sha256(raw).hexdigest(),header=dict(zip(names,header)),systemPalette=system,xPalette=xpalette,logicalPalette=logical,mapPalette=mapping,samples=samples,canonical=canonical)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('binary',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args();result=read(args.binary);args.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(header=result['header'],samples=len(result['samples']),sha256=result['sha256'])))
