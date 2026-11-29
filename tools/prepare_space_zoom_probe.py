#!/usr/bin/env python3
"""Prepare read-only native probe inputs from the hash-qualified original media.

Compile reference_space_zoom.c/reference_space_sampling.c with the Win16 SDK.
No Windows files or VM captures are distributed by this tool. It writes the two
original4bppDIBs, same-pixelBI_RGBtwins, original1bppmasks and original71-entryPAL2222.
"""
import argparse
import hashlib
from pathlib import Path
import struct
from adextract import extract
from adstartrek import bitmap_data, dib_to_bmp
from adspace_ships import HASHES


def prepare(source, output, warp=False):
    for name, digest in HASHES.items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Expected qualified '+name)
    output.mkdir(parents=True, exist_ok=True)
    _, resources = extract(source/'ST_SVGA.DLL'); images = bitmap_data(resources)
    _, resources = extract(source/'ST_MASKS.DLL'); masks = bitmap_data(resources)
    for actor, rid in enumerate([3003] if warp else [3002, 3001]):
        resource, image, depth = images[rid][0]
        if depth != 4: raise ValueError('Expected original4bppDIB')
        bmp = resource.data if resource.data[:2] == b'BM' else dib_to_bmp(resource.data)
        (output/f'Z{actor}0.BMP').write_bytes(bmp)
        # Pillow's BMP writer promotes a P image to8bpp; explicitly retain
        # the original4bpp format and16-entry color table for the twin assay.
        stride = ((image.width*4+31)//32)*4
        bits = bytearray(stride*image.height)
        for y in range(image.height):
            for x in range(image.width):
                bits[(image.height-1-y)*stride+x//2] |= image.getpixel((x,y)) << (0 if x%2 else 4)
        header = bytearray(bmp[:118])
        struct.pack_into('<I',header,2,118+len(bits))
        struct.pack_into('<I',header,10,118)
        struct.pack_into('<I',header,30,0)
        struct.pack_into('<I',header,34,len(bits))
        (output/f'Z{actor}1.BMP').write_bytes(header+bits)
        resource, _, depth = masks[rid][0]
        if depth != 1: raise ValueError('Expected original1bppmask')
        (output/f'Z{actor}2.BMP').write_bytes(resource.data if resource.data[:2] == b'BM' else dib_to_bmp(resource.data))
    _, resources = extract(source/'SPACE.AD')
    # PAL resource2222 (71 entries) is literal LOGPALETTE, selected by the original module.
    palette = next(r for r in resources if r.id == 2222 and r.data[:4] == b'\x00\x03G\x00')
    (output/'SPACE.PAL').write_bytes(palette.data[:288])
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in output.iterdir() if p.is_file()}


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path);parser.add_argument('output',type=Path)
    parser.add_argument('--warp',action='store_true',help='Prepare the single original3003 Warp bank instead of the two zoom actors')
    args=parser.parse_args();print(prepare(args.source,args.output,args.warp))
