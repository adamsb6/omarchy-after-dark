"""Rebuild original cached zoom banks from original art and native sampling assays.

The coordinate-coded assays contain no captured artwork. Color and monochrome
sampling are independent: Windows uses different integer axes for those paths.
Keep raw device indices and masks, including nonblack color under white masks.
"""
import hashlib
import json
from pathlib import Path

SAMPLING = Path(__file__).with_name('data')/'space-zoom-sampling.json'


def attach_space_zoom(source, manifest):
    from adextract import extract
    from adstartrek import bitmap_data
    from adspace_ships import HASHES
    source = Path(source)
    for name, digest in HASHES.items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Zoom banks require qualified original '+name)
    sampler = json.loads(SAMPLING.read_text())
    _, resources = extract(source/'ST_SVGA.DLL')
    images = bitmap_data(resources)
    _, resources = extract(source/'ST_MASKS.DLL')
    masks = bitmap_data(resources)
    palette = sampler['devicePalette']
    lookup = {tuple(rgb): index for index, rgb in enumerate(palette)}
    banks = [[], []]
    for actor, rid in enumerate([3002, 3001]):
        image = images[rid][0][1].convert('RGB')
        mask = masks[rid][0][1].convert('L')
        for frame in range(14):
            planes = [next(r for r in sampler['maps'] if
                          (r['actor'], r['mask'], r['frame']) == (actor, plane, frame))
                      for plane in range(2)]
            colour, mono = planes
            w, h = colour['width'], colour['height']
            if (w, h) != (mono['width'], mono['height']):
                raise ValueError('Mismatched native color/mask geometry')
            pixels = [image.getpixel((x, y)) for y in colour['y'] for x in colour['x']]
            binary = [bool(mask.getpixel((x, y))) for y in mono['y'] for x in mono['x']]
            # Independent native-bank hashes cover every pixel, not only the
            # calibration grid used to establish DDB byte order and palette.
            for plane, values in [(0, pixels), (1, [(255,)*3 if b else (0,)*3 for b in binary])]:
                expected = next(r for r in sampler['nativeBanks'] if
                                (r['actor'], r['mask'], r['frame']) == (actor, plane, frame))
                if hashlib.sha256(bytes(c for rgb in values for c in rgb)).hexdigest() != expected['rgbSha256']:
                    raise ValueError('Original art no longer matches native sampling bank')
            packed = bytearray((len(binary)+7)//8)
            for i, value in enumerate(binary):
                if value: packed[i//8] |= 0x80 >> (i%8)
            banks[actor].append(dict(w=w, h=h, indices=bytes(lookup[rgb] for rgb in pixels).hex(),
                                     mask=packed.hex()))
    manifest['spaceSource']['ships']['zoomRaster'] = dict(profile=sampler['profile'],
        palette=palette, banks=banks, memory=1,
        samplingSha256=hashlib.sha256(SAMPLING.read_bytes()).hexdigest(),
        targetPolicy='Exact declared device-index OR on palette colors. Other modern RGB target colors use nearest palette color only where a nonzero color pixel overlaps a white mask.',
        source='SPACE12/19/24/25;AD_MOD26:02fb CreateBitmap and03deWHITENESS;AD_RSRC5:002e COLORONCOLOR;two-stage native coordinate assays.')
