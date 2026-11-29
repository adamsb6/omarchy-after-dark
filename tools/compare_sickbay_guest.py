#!/usr/bin/env python3
"""Compare Sickbay's native VGA16 panel geometry with original QICT resources.

Usage: SCRIPT ORIGINAL/SICKBAY.AD NATIVE_FRAME.png [--jitter 4].
The production renderer retains the original SICT artwork for higher-depth
rendering. This comparison qualifies QICT Windows VGA16 layout separately;
it does not claim QICT and SICT are identical or fit a full diagnostic clock.
No original frames or duplicate artwork are written by this command.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
from PIL import Image
from adextract import extract
from adstartrek import bitmap_data, resource_classes

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SHA256 = '9ce03ecd5ed003b89e9aec70636e45ac3ec2913edf3c72d5094f5d824697b454'


def compare(source, frame, jitter=4):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError('Unqualified original Sickbay module')
    guest = Image.open(frame).convert('RGB')
    if guest.size != (640, 480):
        raise ValueError('This native comparison is qualified for640x480')
    _, resources = extract(source)
    classes = resource_classes(resources)
    art = bitmap_data(resources)
    manifest = json.loads((ROOT / 'all/art/startrek/sickbay/index.json').read_text())
    style = manifest['monitorLayout']['regular']
    left, top = 52, 42 + jitter
    rectangles, global_pairs = [], defaultdict(Counter)
    for rid, dx, dy in style['images']:
        resource, image, _ = next(item for item in art[rid] if classes[item[0].type] == 'QICT')
        image = image.convert('RGB')
        x, y = left + dx, top + dy
        pairs = defaultdict(Counter)
        for yy in range(image.height):
            for xx in range(image.width):
                color = image.getpixel((xx, yy))
                target = guest.getpixel((x + xx, y + yy))
                pairs[color][target] += 1
                global_pairs[color][target] += 1
        matched = sum(counts.most_common(1)[0][1] for counts in pairs.values())
        rectangles.append(dict(bitmap=rid, rect=[x, y, x + image.width, y + image.height],
            resourceSha256=hashlib.sha256(resource.data).hexdigest(),
            comparedPixels=image.width * image.height, paletteClassMatchedPixels=matched))
    font = manifest['fonts']['101']
    atlas = Image.open(ROOT / 'all/art/startrek/sickbay' / manifest['bitmaps'][font['bitmap']]['file']).convert('RGBA')
    glyphs = []
    texts = [('DIAGNOSIS: ', 72, 340 + jitter), (manifest['diagnosticCases']['22']['name'], 172, 340 + jitter),
             ('SYMPTOMS: ', 72, 355 + jitter), ('CURE: ', 72, 381 + jitter), ('NOTE:', 72, 396 + jitter)]
    for text, x, y in texts:
        px, compared, matched = x, 0, 0
        for char in text:
            index = ord(char) - font['first']
            offset = font['offsets'][index] if 0 <= index < len(font['offsets']) else None
            width = font['space'] if offset is None else (font['offsets'][index + 1] if index + 1 < len(font['offsets']) else atlas.width) - offset
            if offset is not None:
                for yy in range(atlas.height):
                    for xx in range(width):
                        if atlas.getpixel((offset + xx, yy))[3]:
                            compared += 1
                            matched += guest.getpixel((px + xx, y + yy)) == (255, 255, 0)
            px += width
        glyphs.append(dict(text=text, x=x, y=y, comparedOpaquePixels=compared, exactYellowPixels=matched))
    mapping = [dict(sourceRGB=color, nativeRGB=counts.most_common(1)[0][0], support=counts.most_common(1)[0][1],
                    compared=sum(counts.values())) for color, counts in sorted(global_pairs.items())]
    return dict(sourceSha256=SOURCE_SHA256, frameSha256=hashlib.sha256(frame.read_bytes()).hexdigest(),
                variant='QICT', viewport=[640, 480], bottom=False, jitter=jitter,
                rectangles=rectangles, paletteMapping=mapping,
                bijectivePaletteClasses=len({tuple(item['nativeRGB']) for item in mapping}) == len(mapping)
                    and all(item['support'] == item['compared'] for item in mapping),
                font='STFT101', glyphs=glyphs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('frame', type=Path)
    parser.add_argument('--jitter', type=int, choices=range(6), default=4)
    args = parser.parse_args()
    print(json.dumps(compare(args.source, args.frame, args.jitter), indent=2))
