#!/usr/bin/env python3
"""Validate the private NOMADB01 live-cache capture without exporting heap slack."""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def read(path):
    raw = Path(path).read_bytes()
    if raw[:8] != b'NOMADB01' or raw[-8:] != b'COMPLETE':
        raise ValueError('Incomplete native cache capture')
    metadata = struct.unpack_from('<12H', raw, 8)
    seed = struct.unpack_from('<I', raw, 32)[0]
    # The captured original objects have allocation limits32/160 bytes. The
    # original probe requested34/162: Win16 _lwrite returned those short counts.
    at = 36 + 32
    sprite = raw[at:at + 160]
    at += 160
    capacity = struct.unpack_from('<I', raw, at)[0]
    at += 4
    count = metadata[8]
    if count != 1 or capacity < count * 8:
        raise ValueError('Unexpected cached frame allocation')
    rectangle = list(struct.unpack_from('<4h', raw, at))
    at += capacity  # Ignore unused handle capacity, never publish it.
    palette = [list(v[:3]) for v in struct.iter_unpack('<4B', raw[at:at + 1024])]
    at += 1024
    planes = []
    for kind in range(2):
        h = struct.unpack_from('<12H', raw, at)
        at += 24
        n = h[6] + (h[7] << 16)
        if h[:6] != (kind, 32, 104, 32 if kind == 0 else 4, 1, 8 if kind == 0 else 1) or n != h[2] * h[3]:
            raise ValueError('Unexpected original cached bitmap')
        bits = raw[at:at + n]
        at += n
        colors = list(struct.unpack_from('<' + 'I' * (h[1] * h[2]), raw, at))
        at += h[1] * h[2] * 4
        if kind == 0:
            expected = [palette[v] for v in bits]
        else:
            expected = [[255 * ((bits[y*h[3]+x//8] >> (7-x%8)) & 1)] * 3
                        for y in range(h[2]) for x in range(h[1])]
        actual = [[v & 255, (v >> 8) & 255, (v >> 16) & 255] for v in colors]
        if actual != expected:
            raise ValueError('Raw device indices do not match native GetPixel')
        planes.append(dict(bits=bits, stride=h[3], sha256=hashlib.sha256(bits).hexdigest()))
    after, wrapperOffset, wrapperSelector = struct.unpack_from('<I2H', raw, at)
    at += 8
    if at != len(raw)-8 or seed != after or [wrapperOffset, wrapperSelector] != list(metadata[1:3]):
        raise ValueError('Original controller changed during cache read')
    if rectangle != [0, 0, 26, 104] or list(struct.unpack_from('<4h', sprite, 0x14)) != rectangle:
        raise ValueError('Unexpected logical image rectangle')
    color = bytes(planes[0]['bits'][y*32+x] for y in range(104) for x in range(26))
    mask = bytearray(planes[1]['bits'])
    # Native32-wide padding is not part of the26-wide source image.
    for y in range(104):
        mask[y*4+3] &= 0xc0
    return dict(width=26, height=104, colorIndicesHex=color.hex(), maskBitsHex=mask.hex(),
                maskStride=4, nativeBinarySha256=hashlib.sha256(raw).hexdigest(), seed=seed,
                devicePaletteRgbBytesSha256=hashlib.sha256(bytes(c for rgb in palette for c in rgb)).hexdigest(),
                colorPlaneSha256=planes[0]['sha256'], maskPlaneSha256=planes[1]['sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(read(args.binary), indent=2) + '\n')
