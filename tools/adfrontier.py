#!/usr/bin/env python3
"""Decode original Frontier CIRC masks and integer globe lookup data.

The application receives only lookup data. No original executable runs during
this import; adfrontier_verify.py independently checks the translation using a
bounded math-only original sampler and synthetic coordinate textures.
"""
import hashlib
import json
from pathlib import Path
import struct

TABLES = Path(__file__).with_name('startrek-frontier-tables.json')


def circle_rows(data, radius=128):
    """Original signed-word rows: run count followed by skip/run pairs."""
    if len(data) % 2:
        raise ValueError('Truncated CIRC word')
    words = struct.unpack('<' + 'h' * (len(data) // 2), data)
    rows, pos = [], 0
    for _ in range(radius):
        if pos >= len(words):
            raise ValueError('Truncated CIRC row')
        count = words[pos]
        pos += 1
        if not 0 <= count <= radius or pos + 2 * count > len(words):
            raise ValueError('Invalid CIRC run count')
        row = [list(words[i:i + 2]) for i in range(pos, pos + 2 * count, 2)]
        pos += 2 * count
        if any(not 0 <= n <= radius for pair in row for n in pair):
            raise ValueError('Invalid CIRC skip/run')
        if row and sum(sum(pair) for pair in row) != radius:
            raise ValueError('CIRC row does not cover its quarter-circle stride')
        rows.append(row)
    if any(words[pos:]):
        raise ValueError('Unexpected CIRC trailing data')
    return rows


def lookup_maps(widths, equator, circles):
    """Translate FRONTIER 6:0155 and 2:03d0, preserving discrete UVs."""
    radius = 128
    coord = [equator[(x * 256 + width // 2) // width] if x < width else 255
             for width in widths for x in range(radius)]
    partial = {}
    for y in range(50):
        for x in range(widths[y]):
            u = coord[y * radius + x]
            partial[y * 256 + 128 + x] = [u, y]
            partial[y * 256 + 127 - x] = [(-u) % 512, y]
    crescent, pos = {}, 0
    # Constructor2:00a1/00e9 loads resource1001 first, then1000. Reversing
    # the apparent numeric order changes the illuminated mask.
    for y, row in enumerate(circles[1001]):
        x = radius
        if not row:
            pos += radius
        for skip, run in row:
            pos += skip
            x += skip
            for _ in range(run):
                crescent[y * 256 + x] = [coord[pos], y]
                pos += 1
                x += 1
    for y, row in enumerate(circles[1000]):
        pos, x = (y + 1) * radius, 0
        for skip, run in row:
            pos -= skip
            x += skip
            for _ in range(run):
                pos -= 1
                crescent[y * 256 + x] = [(-coord[pos]) % 512, y]
                x += 1
    pos = radius * radius
    for y, row in enumerate(circles[1002]):
        x = 0
        for skip, run in row:
            pos -= skip
            x += skip
            for _ in range(run):
                pos -= 1
                crescent[(128 + y) * 256 + x] = [(-coord[pos]) % 512, 128 + y]
                x += 1
    return {name: [number for index, uv in sorted(points.items()) for number in [index, *uv]]
            for name, points in [('partial', partial), ('crescent', crescent)]}


def projection_data(resources, classes):
    original = json.loads(TABLES.read_text())
    raw = {r.id: r.data for r in resources if classes.get(r.type) == 'CIRC'}
    for rid, expected in original['circleHashes'].items():
        if int(rid) not in raw or hashlib.sha256(raw[int(rid)]).hexdigest() != expected:
            raise ValueError('Frontier projection requires original CIRC ' + rid)
    circles = {rid: circle_rows(raw[rid]) for rid in (1000, 1001, 1002)}
    maps = lookup_maps(original['rowHalfWidths'], original['equatorOffsets'], circles)
    result = dict(mapWidth=512, radius=128, sineQ16=original['sineQ16'])
    for name, pixels in maps.items():
        digest = hashlib.sha256(struct.pack('<' + 'H' * len(pixels), *pixels)).hexdigest()
        if digest != original['originalSamplerHashes'][name]:
            raise ValueError('Translated Frontier UVs differ from original sampler: ' + name)
        result[name] = dict(w=256, h=50 if name == 'partial' else 256,
                            pixels=pixels, sha256=digest)
    return result
