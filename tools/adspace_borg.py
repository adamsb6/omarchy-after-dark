"""Rebuild Borg's separate original color/mask planes against native GDI proof."""
import hashlib
import json
from pathlib import Path


def attach_space_borg(source, manifest):
    from adspace_ships import HASHES
    from adextract import extract
    from adstartrek import bitmap_data
    source = Path(source)
    for name, digest in HASHES.items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Borg banks require qualified original '+name)
    path = Path(__file__).with_name('data')/'space-borg-native.json'
    proof = json.loads(path.read_text())
    _, resources = extract(source/'ST_SVGA.DLL'); images = bitmap_data(resources)
    _, resources = extract(source/'ST_MASKS.DLL'); masks = bitmap_data(resources)
    lookup = {tuple(row['rgb']): row['indices'][0] for row in proof['sourceColorMap']}
    if any(len(row['indices']) != 1 for row in proof['sourceColorMap']):
        raise ValueError('Ambiguous original Borg color-to-device mapping')
    banks = []
    for expected in proof['nativeFrames']:
        image = images[expected['id']][0][1].convert('RGB')
        mask = masks[expected['id']][0][1].convert('L')
        if image.size != (expected['width'], expected['height']) or mask.size != image.size:
            raise ValueError('Unqualified Borg image/mask geometry')
        try:
            indices = bytes(lookup[c] for c in image.get_flattened_data())
        except KeyError as error:
            raise ValueError('Unqualified original Borg source color') from error
        mono = bytes(mask.get_flattened_data())
        if any(v not in (0,255) for v in mono):
            raise ValueError('Borg mask must remain monochrome')
        for values, name in ((indices,'indicesSha256'), (mono,'maskSha256')):
            if hashlib.sha256(values).hexdigest() != expected[name]:
                raise ValueError('Borg source differs from original native cached bank')
        packed = bytearray((len(mono)+7)//8)
        for i, value in enumerate(mono):
            if value: packed[i//8] |= 0x80 >> (i%8)
        banks.append(dict(w=image.width,h=image.height,indices=indices.hex(),mask=packed.hex()))
    manifest['spaceSource']['ships']['borgRaster'] = dict(profile=proof['profile'],
        palette=proof['devicePalette'],banks=banks,
        qualificationSha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        source='SPACE5:00f9/0158,3:02da/07d2; original live cached DDBs, native SRCAND then SRCPAINT.')
