"""Original Warp Enterprise's independently sampled cached image/mask banks."""
import hashlib
import json
from pathlib import Path


def attach_space_warp(source, manifest):
    from adspace_ships import HASHES
    from adextract import extract
    from adstartrek import bitmap_data
    source = Path(source)
    for name, digest in HASHES.items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Warp banks require qualified original '+name)
    path = Path(__file__).with_name('data')/'space-warp-sampling.json'
    sampler = json.loads(path.read_text())
    _, resources = extract(source/'ST_SVGA.DLL'); image = bitmap_data(resources)[3003][0][1].convert('RGB')
    _, resources = extract(source/'ST_MASKS.DLL'); mask = bitmap_data(resources)[3003][0][1].convert('L')
    lookup = {tuple(rgb): i for i, rgb in enumerate(sampler['devicePalette'])}
    banks = []
    for frame in range(3):
        colour, mono = [next(row for row in sampler['maps'] if
                             (row['frame'], row['mask']) == (frame, plane)) for plane in range(2)]
        pixels = [image.getpixel((x,y)) for y in colour['y'] for x in colour['x']]
        masks = [bool(mask.getpixel((x,y))) for y in mono['y'] for x in mono['x']]
        for plane, values in [(0, pixels), (1, [(255,)*3 if b else (0,)*3 for b in masks])]:
            expected = next(row for row in sampler['nativeBanks'] if (row['frame'], row['mask']) == (frame, plane))
            if hashlib.sha256(bytes(c for rgb in values for c in rgb)).hexdigest() != expected['rgbSha256']:
                raise ValueError('Warp source art differs from independently captured native bank')
        width, height = colour['width'], colour['height']
        if frame == 0:
            # Original parent Sprite is240px wide; its cached art is238px.
            # Preserve the existing explicit transparent padding policy.
            pixels = [c for y in range(height) for c in [*pixels[y*width:(y+1)*width], (0,0,0), (0,0,0)]]
            masks = [b for y in range(height) for b in [*masks[y*width:(y+1)*width], True, True]]
            width = 240
        packed = bytearray((len(masks)+7)//8)
        for i, value in enumerate(masks):
            if value: packed[i//8] |= 0x80 >> (i%8)
        banks.append(dict(w=width,h=height,indices=bytes(lookup[c] for c in pixels).hex(),mask=packed.hex()))
    manifest['spaceSource']['ships']['warpRaster'] = dict(profile=sampler['profile'],
        palette=sampler['devicePalette'],banks=banks,samplingSha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        source='SPACE3 cached238x50 body;10:0243 sizes;10:02bb original cached DDB crop238x50 to80x16/160x33.')
