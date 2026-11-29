#!/usr/bin/env python3
"""Build shared XEnterprise control/painter fixtures from original instructions.

The canvas replay uses source RGB and original monochrome masks; it does not
emulate Windows DAC realization. No captured guest artwork is checked in.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from PIL import Image, ImageOps
from adextract import extract
from adstartrek import bitmap_data
from trace_enterprise33 import Enterprise33, HASHES


def painter_profiles(source):
    _, resources = extract(source/'ST_MASKS.DLL')
    masks = {str(rid): records[0][1].convert('RGB') for rid, records in bitmap_data(resources).items()}
    views = []
    for kind in ['front', 'side']:
        for flip in [False, True]:
            for phase in range(3):
                o = Enterprise33(source, kind, flip); surfaces = {}
                def replay(events):
                    for e in events:
                        p = e['canvas']; bounds = o.bounds.get(p)
                        if p not in surfaces:
                            surfaces[p] = Image.new('RGB', (bounds[2]-bounds[0], bounds[3]-bounds[1]))
                        target = surfaces[p]; r = e['rect']; xy = tuple(r[:2]); size = (r[2]-r[0], r[3]-r[1])
                        if e['kind'] == 'fillRect':
                            target.paste(tuple(v >> 8 for v in e['colour']), tuple(r))
                        elif e['kind'] == 'image':
                            rid = e['bitmap']; image = masks[rid[5:]] if rid.startswith('mask-') else o.art[rid].convert('RGB')
                            target.paste(image.resize(size, Image.Resampling.NEAREST), xy)
                        elif e['kind'] == 'copy':
                            target.paste(surfaces[e['fromCanvas']].crop(e['source']).resize(size, Image.Resampling.NEAREST), xy)
                        elif e['kind'] == 'flip':
                            image = target.crop(r)
                            if e['xy'][0]: image = ImageOps.mirror(image)
                            if e['xy'][1]: image = ImageOps.flip(image)
                            target.paste(image, xy)
                        else: raise ValueError(('Unexpected source painter operation', e))
                replay(o.initial)
                raw = bytes(o.u.mem_read(o.obj, 264)); body = o.linear(struct.unpack_from('<2H', raw, 4 if kind == 'front' else 8))
                mask = o.linear(struct.unpack_from('<2H', raw, 12 if kind == 'front' else 16))
                zero = o.alloc(4); o.u.mem_write(zero, bytes(4)); o.events.clear()
                o.call(0x1e5a if kind == 'front' else 0x1cae,
                       [*o.ptr(o.obj), *o.ptr(body), *o.ptr(zero), phase])
                replay(o.events)
                for masked in [False, True]:
                    rgba = surfaces[body].convert('RGBA')
                    if masked: rgba.putalpha(ImageOps.invert(surfaces[mask].convert('L')))
                    number = len(views); views.append(dict(kind=kind, phase=phase, flip=flip, masked=masked,
                        x=250*(number % 4), y=90*(number//4), size=list(rgba.size),
                        rgbaSha256=hashlib.sha256(rgba.tobytes()).hexdigest()))
    return dict(background='#172839', views=views)


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('source', type=Path); parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); profiles = []
    for kind in ['front', 'side']:
        for flip in [False, True]:
            o = Enterprise33(args.source, kind, flip)
            schedule = [(t, 0, 0, 0) for t in range(0, 6001, 20)]
            schedule += [(6001, 23, -7, 0), (6001, 23, -7, 1), (6334, 23, -7, 0), (6335, 23, -7, 0), (7000, -9, 41, 0), (7000, -9, 41, 1), (7333, -9, 41, 0), (7334, -9, 41, 0)]
            profiles.append(dict(kind=kind, flip=flip, rows=[o.draw(*v) for v in schedule]))
    args.output.write_text(json.dumps(dict(sourceHashes=HASHES, profiles=profiles,
        painter=painter_profiles(args.source)), separators=(',', ':'))+'\n')
    print('Original AD_MOD33: 1236 callbacks and24 sourceRGB/mask painter profiles')


if __name__ == '__main__': main()
