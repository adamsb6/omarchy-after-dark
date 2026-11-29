#!/usr/bin/env python3
"""Match Frontier's original VGA16 planet by texture indices, not RGB guesses.

Research dependencies: NumPy, SciPy and Pillow. The entire original projected
cap is compared for every possible512-column texture offset and both original
palette variants. One global color-index assignment accounts for VGA palette
realization; the result is a spatial/index match, not a claim of RGB equality.
No audio or guest access occurs.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

from adextract import extract
from adfrontier import projection_data
from adstartrek import bitmap_data, resource_classes


def compare(source, captures, frames, origin, kind='partial'):
    _, resources = extract(source / 'FRONTIER.AD')
    data = projection_data(resources, resource_classes(resources))
    uv = np.array(data[kind]['pixels'], dtype=int).reshape(-1, 3)
    source_bitmaps = bitmap_data(resources)[2011 if kind == 'crescent' else 2010]
    rows, columns = uv[:, 0] // 256, uv[:, 0] % 256
    result = dict(scope='Full original ' + kind + '-planet spatial/index correspondence; '
                       'VGA palette assignment is normalized globally, not RGB equality.',
                  sourceSha256=hashlib.sha256((source / 'FRONTIER.AD').read_bytes()).hexdigest(),
                  planetOrigin=list(origin), samples=[])
    palettes = []
    for frame in frames:
        path = captures / f'{frame:06}.png'
        if not path.exists():
            path = captures / 'frames' / path.name
        native = np.asarray(Image.open(path).convert('RGB'))
        observed = native[origin[1] + rows, origin[0] + columns]
        colors, labels = np.unique(observed, axis=0, return_inverse=True)
        matches = []
        for resource, image, _depth in source_bitmaps:
            pixels = np.asarray(image)
            if pixels.ndim != 2:
                raise ValueError('Expected original palette-index bitmap')
            for spin in range(512):
                x, y = (uv[:, 1] + spin) % 512, uv[:, 2]
                if kind == 'crescent':
                    lower = y >= 128
                    x, y = np.where(lower, 511 - x, x), np.where(lower, 255 - y, y)
                predicted = pixels[y, x]
                counts = np.bincount(predicted.astype(int) * len(colors) + labels,
                    minlength=16 * len(colors)).reshape(16, len(colors))
                source_ids, observed_ids = linear_sum_assignment(counts, maximize=True)
                correct = int(counts[source_ids, observed_ids].sum())
                assignment = {str(a): colors[b].tolist() for a, b in zip(source_ids, observed_ids)}
                matches.append((correct, resource.type, spin, assignment))
        matches.sort(key=lambda row: row[0], reverse=True)
        best = matches[0]
        palettes.append(best[3])
        result['samples'].append(dict(frame=frame, captureSha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            comparedPixels=len(uv), matchedPixels=best[0], fraction=best[0] / len(uv),
            bitmapResourceType=best[1], textureColumnOffset=best[2], paletteIndexToNativeRgb=best[3],
            runnerUp=dict(matchedPixels=matches[1][0], bitmapResourceType=matches[1][1], textureColumnOffset=matches[1][2])))
    result['samePaletteAssignmentAcrossFrames'] = all(row == palettes[0] for row in palettes)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('captures', type=Path)
    parser.add_argument('--frames', default='50,100,174')
    parser.add_argument('--origin', default='57,430')
    parser.add_argument('--kind', choices=('partial', 'crescent'), default='partial')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    encoded = json.dumps(compare(args.source, args.captures, [int(n) for n in args.frames.split(',')],
                                 tuple(int(n) for n in args.origin.split(',')), args.kind), indent=2) + '\n'
    if args.output:
        args.output.write_text(encoded)
    else:
        print(encoded, end='')
