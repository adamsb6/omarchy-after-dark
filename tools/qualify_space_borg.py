#!/usr/bin/env python3
"""Validate original-space Win16 probe dumps; publish hashes, not bitmap pixels.

reference_space_borg.c reads the live original Borg cache without changing it.
This parser independently compares GetBitmapBits, GetPixel and original DIBs,
then checks all nine native two-ROP composites. Private dump inputs stay outside
this repository. The generated profile contains palette/color mappings and hashes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Reader:
    def __init__(self, path):
        self.data = Path(path).read_bytes()
        self.offset = 0

    def take(self, n):
        value = self.data[self.offset:self.offset+n]
        if len(value) != n: raise ValueError('Truncated Borg native dump')
        self.offset += n
        return value

    def words(self, n):
        return list(struct.unpack('<'+'H'*n, self.take(2*n)))

    def dword(self):
        return struct.unpack('<I', self.take(4))[0]

    def palette(self):
        return [list(v[:3]) for v in struct.iter_unpack('<4B', self.take(1024))]

    def pixels(self, n):
        return [list(v[:3]) for v in struct.iter_unpack('<4B', self.take(4*n))]

    def expect(self, value):
        if self.take(len(value)) != value: raise ValueError('Invalid Borg native dump marker')

    def finish(self):
        self.expect(b'COMPLETE')
        if self.offset != len(self.data): raise ValueError('Trailing Borg native dump data')


def read_bank(path, source):
    from adextract import extract
    from adstartrek import bitmap_data
    from adspace_ships import HASHES
    for name, digest in HASHES.items():
        if sha((source/name).read_bytes()) != digest: raise ValueError('Unqualified original '+name)
    r = Reader(path); r.expect(b'BORGB001')
    metadata = r.words(12); before = r.dword()
    bank = r.words(16); r.take(130+120)  # Native object snapshots; pointers are not published.
    n = r.dword()
    if n != 32 or metadata[8] != 3 or bank[8] != 3: raise ValueError('Unexpected Borg frame allocation')
    rects = list(struct.iter_unpack('<4h', r.take(n)[:24]))
    if rects != [(0,0,60,54),(0,54,50,109),(0,109,47,163)]: raise ValueError('Unexpected Borg cache layout')
    palette = r.palette(); planes = []
    for k in range(2):
        h = r.words(12); w,height,stride,depth = h[1],h[2],h[3],h[5]
        n = h[6] | h[7]<<16
        if (h[0],w,height,depth,n) != (k,60,163,8 if k==0 else 1,stride*height): raise ValueError('Unexpected Borg DDB')
        raw = r.take(n)
        values = bytes(raw[y*stride+x] if depth==8 else 255 if raw[y*stride+x//8] & (128>>(x%8)) else 0
                       for y in range(height) for x in range(w))
        rgb = r.pixels(w*height)
        expected = [palette[v] if depth==8 else [v]*3 for v in values]
        if rgb != expected: raise ValueError('Native Borg GetPixel/GetBitmapBits disagree')
        planes.append(values)
    after = r.dword(); r.take(4); r.finish()
    if before != after: raise ValueError('Native Borg cache capture changed original RNG')
    _, resources = extract(source/'ST_SVGA.DLL'); images = bitmap_data(resources)
    _, resources = extract(source/'ST_MASKS.DLL'); masks = bitmap_data(resources)
    mapping,frames = {},[]
    for i,(left,top,right,bottom) in enumerate(rects):
        w,h = right-left,bottom-top; rid = 3008+i
        colour = bytes(planes[0][(top+y)*60+left+x] for y in range(h) for x in range(w))
        mono = bytes(planes[1][(top+y)*60+left+x] for y in range(h) for x in range(w))
        resource,image,_ = images[rid][0]; mask_resource,mask,_ = masks[rid][0]
        image = image.convert('RGB'); mask = mask.convert('L')
        if image.size != (w,h) or mask.size != image.size or bytes(mask.get_flattened_data()) != mono:
            raise ValueError('Original Borg resource mask differs from native cache')
        for rgb,index in zip(image.get_flattened_data(),colour): mapping.setdefault(rgb,set()).add(index)
        frames.append(dict(id=rid,width=w,height=h,indicesSha256=sha(colour),maskSha256=sha(mono),
                           imageResourceSha256=sha(resource.data),maskResourceSha256=sha(mask_resource.data),
                           hiddenNonzero=sum(bool(m) and bool(c) for m,c in zip(mono,colour))))
    if any(len(v)!=1 for v in mapping.values()): raise ValueError('Ambiguous native Borg color mapping')
    return dict(palette=palette,frames=frames,sourceColorMap=[dict(rgb=list(k),indices=sorted(v)) for k,v in sorted(mapping.items())],
                planes=planes,rects=rects,sha256=sha(r.data),seed=before)


def read_composites(path, bank):
    r = Reader(path); r.expect(b'BORGROP1'); palette = r.palette()
    if palette != bank['palette']: raise ValueError('Native Borg palette changed before composites')
    records = []
    for i in range(9):
        frame,bg,w,h,stride,depth,lo,hi = r.words(8)
        if (frame,bg) != (i//3,[0,37,255][i%3]) or depth!=8 or (lo|hi<<16)!=stride*h:
            raise ValueError('Unexpected Borg composite case')
        left,top,right,bottom = bank['rects'][frame]
        if (w,h)!=(right-left,bottom-top): raise ValueError('Unexpected Borg composite dimensions')
        raw = r.take(stride*h); indices = bytes(raw[y*stride+x] for y in range(h) for x in range(w))
        rgb = r.pixels(w*h)
        if rgb != [palette[v] for v in indices]: raise ValueError('Composite native GetPixel/GetBitmapBits disagree')
        colour,mask = [bytes(p[(top+y)*60+left+x] for y in range(h) for x in range(w)) for p in bank['planes']]
        if indices != bytes((bg&m)|c for m,c in zip(mask,colour)): raise ValueError('Native Borg two-ROP result differs')
        records.append(dict(frame=frame,backgroundIndex=bg,width=w,height=h,indicesSha256=sha(indices),
                            rgbSha256=sha(bytes(v for c in rgb for v in c))))
    if r.palette()!=palette: raise ValueError('Composite assay changed native palette')
    before,after = r.dword(),r.dword(); r.finish()
    if before!=after: raise ValueError('Composite assay changed original RNG')
    return dict(sha256=sha(r.data),seed=before,records=records)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path); p.add_argument('bank',type=Path); p.add_argument('composites',type=Path)
    p.add_argument('--output',type=Path,required=True)
    args = p.parse_args(); bank = read_bank(args.bank,args.source); rop = read_composites(args.composites,bank)
    # This report deliberately excludes raw bitmap planes and native pointers.
    report = {k:v for k,v in bank.items() if k not in ('planes','rects','seed')}
    report['composites'] = rop
    args.output.write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__': main()
