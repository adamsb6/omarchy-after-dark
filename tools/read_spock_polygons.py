#!/usr/bin/env python3
"""Read complete native Win3.11 WINDING/NULL_PEN phaser triangle masks."""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def read(path):
    raw=Path(path).read_bytes()
    if raw[:8]!=b'SPKPOLY1' or raw[-8:]!=b'COMPLETE':
        raise ValueError('Incomplete native polygon assay')
    at=8
    frames=[]
    for shape in range(2):
        for mirror in range(2):
            s,m,w,h,ox,oy,fill,rop=struct.unpack_from('<8H',raw,at)
            at+=16
            if (s,m,fill,rop)!=(shape,mirror,2,13) or not(0<w<256 and 0<h<64):
                raise ValueError('Unexpected original polygon contract')
            points=[list(p)for p in struct.iter_unpack('<2h',raw[at:at+12])]
            at+=12
            ink=raw[at:at+w*h]
            at+=w*h
            if len(ink)!=w*h or set(ink)-{0,1}:
                raise ValueError('Native polygon was not binary')
            frames.append(dict(shape=s,mirror=m,width=w,height=h,origin=[ox,oy],points=points,
                               fillMode=fill,rop2=rop,inkHex=ink.hex(),inkPixels=sum(ink)))
    if at!=len(raw)-8:
        raise ValueError('Trailing native polygon data')
    return dict(nativeBinarySha256=hashlib.sha256(raw).hexdigest(),frames=frames)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    args.output.write_text(json.dumps(read(args.binary),indent=2)+'\n')
