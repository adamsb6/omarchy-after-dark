"""Import native Win3.11 monochrome brush tiles; no Windows code executes here.

Compile reference_gdi_brushes.c with a genuine Win16 compiler and run it only
inside the documented isolated reference guest. Its output is not an AV capture.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

DATA=Path(__file__).with_name('data')/'mission-gdi-brushes.json'

def import_brushes(path):
    raw=Path(path).read_bytes()
    if raw[:8]!=b'WDITHER1' or raw[-8:]!=b'COMPLETE' or len(raw)!=655396:
        raise ValueError('Incomplete or unexpected native brush probe output')
    header=struct.unpack_from('<10H',raw,8)
    if header!=(16,16,2,1,1,8,1,64,256,32):
        raise ValueError('Expected qualified 256-color guest and 1bpp16x16 bitmap')
    patterns=[];indices=[];seen={}
    for origin in range(64):
        for gray in range(256):
            at=28+(origin*256+gray)*40
            if struct.unpack_from('<4H',raw,at)!=(origin%8,origin//8,gray,32):
                raise ValueError('Unexpected native brush ordering or bitmap size')
            pixels=raw[at+8:at+40]
            if any(pixels[y*2]!=pixels[y*2+1] or pixels[y*2]!=pixels[(y%8)*2] for y in range(16)):
                raise ValueError('Native brush did not repeat as an8x8 tile')
            tile=bytes(pixels[y*2] for y in range(8)).hex()
            if tile not in seen:seen[tile]=len(patterns);patterns.append(tile)
            indices.append(seen[tile])
    return dict(schema=1,source='tools/reference_gdi_brushes.c; native Win3.11 GDI PatBlt',
        captureSha256=hashlib.sha256(raw).hexdigest(),dimensions=[64,256,8],
        ordering='originY,originX,gray; eight MSB-first bitmap rows',
        patterns=patterns,indices=''.join(f'{i:04x}' for i in indices),
        qualification='Native Cirrus256 bitmap-off guest brush tiles. Whole-mask phase qualified except a one-pixel RGB128 checker phase in some brush histories; not universal Windows driver identity.')

def brushes():
    result=json.loads(DATA.read_text())
    if result['dimensions']!=[64,256,8] or len(result['indices'])!=65536:
        raise ValueError('Invalid qualified monochrome brush data')
    if any(len(s)!=16 for s in result['patterns']):raise ValueError('Invalid monochrome tile')
    return result

def raster_mask(bounds,operations,lookup=None):
    """Qualified PatBlt phase, preserving opaque black/white paint and clipping."""
    lookup=lookup or brushes();left,top,right,bottom=bounds;width=right-left;height=bottom-top
    if width<=0 or height<=0:raise ValueError('Positive image bounds required')
    pixels=bytearray(width*height);previous=[0,0]
    for op in operations:
        ox,oy=op['origin'];r=op['rect'];device=[v+op['origin'][i%2] for i,v in enumerate(r)]
        xphase=(previous[0]-device[0])%8;yphase=previous[1]%8;previous=[ox,oy]
        slot=(yphase*8+xphase)*256+(op['color'][0]>>8)
        tile=bytes.fromhex(lookup['patterns'][int(lookup['indices'][slot*4:slot*4+4],16)])
        for y in range(max(top,device[1]),min(bottom,device[3])):
            bits=tile[y%8]
            for x in range(max(left,device[0]),min(right,device[2])):
                pixels[(y-top)*width+x-left]=int(bool(bits&(128>>(x%8))))
    return pixels

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('capture',type=Path);parser.add_argument('--output',type=Path,default=DATA)
    args=parser.parse_args();result=import_brushes(args.capture);args.output.write_text(json.dumps(result,separators=(',',':'))+'\n');print(args.output)
