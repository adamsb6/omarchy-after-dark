#!/usr/bin/env python3
"""Decode complete native generated-pattern source truth and stretched outputs."""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def read(path):
    raw=Path(path).read_bytes()
    if raw[:8]!=b'SPKRAND1' or raw[-8:]!=b'COMPLETE':
        raise ValueError('Incomplete native random-pattern calibration')
    at=16;rows=[]
    while at<len(raw)-8:
        actor,mask,stage,frame,w,h,ox,oy,seed,compression,stretch,usage=struct.unpack_from('<12H',raw,at)
        at+=24
        if actor>4 or mask>1 or stage>1 or not(0<w<=112 and 0<h<=208) or stretch!=3:
            raise ValueError('Unexpected native random-pattern record')
        pixels=list(struct.unpack_from('<'+'I'*(w*h),raw,at));at+=w*h*4
        if any(v>>24 or (v&255)!=(v>>8&255) or (v&255)!=(v>>16&255) for v in pixels):
            raise ValueError('Native generated-pattern color was not grayscale')
        rows.append(dict(actor=actor,mask=mask,stage=stage,frame=frame,width=w,height=h,
                         origin=[ox,oy],seed=seed,compression=compression,stretch=stretch,usage=usage,pixels=pixels))
    if at!=len(raw)-8 or len(rows)!=34:
        raise ValueError('Missing native generated-pattern records')
    return dict(nativeBinarySha256=hashlib.sha256(raw).hexdigest(),caps=list(struct.unpack_from('<4H',raw,8)),rows=rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args();args.output.write_text(json.dumps(read(args.binary),separators=(',',':'))+'\n')
