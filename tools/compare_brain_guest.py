#!/usr/bin/env python3
"""Compare an original Windows Brain Cells frame with decoded source pieces.

The user supplies BRAINCEL.AD and the guest screenshot. No guest recordings or
duplicate source artwork are saved in the repository. Palette-class agreement
establishes geometry independently of the guest's selected VGA palette; direct
RGB agreement is reported separately. Resized body banks use the independently
matched Windows integer-run reduction; original raw artwork remains unchanged.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageOps
from adextract import extract
from adstartrek import bitmap_data, brain_resample, brain_stretch, brain_flash_rgb

ROOT = Path(__file__).resolve().parents[1]


def compare(module, frame, variant, state, center, halves='0:0', white=0, dac=False):
    recipe = json.loads((ROOT / 'tools/startrek-brain-composition.json').read_text())
    _, resources = extract(module)
    bitmaps = bitmap_data(resources)
    pose = recipe['poses'][recipe['variants'][halves][state]]
    guest = Image.open(frame).convert('RGB')
    canvas = Image.new('RGBA', guest.size)
    used = {}
    for rid, sx, sy, sw, sh, x, y, w, h, flip in pose:
        resource, image, _ = next(item for item in bitmaps[rid] if item[0].type == variant)
        mask_resource, mask, _ = next(item for item in bitmaps[rid] if item[0].type == 32514)
        image = image.convert('RGBA')
        image.putalpha(mask.convert('L').point(lambda value: 255 - value))
        image = image.crop((sx, sy, sx + sw, sy + sh))
        if flip & 1:
            image = ImageOps.mirror(image)
        if flip & 2:
            image = ImageOps.flip(image)
        resized = (brain_resample if state in (5, 6, 8) else brain_stretch)(image, (w, h))
        canvas.alpha_composite(resized, (center[0] + x, center[1] + y))
        for item in (resource, mask_resource):
            used[(item.id, item.type)] = dict(id=item.id, type=item.type, sha256=hashlib.sha256(item.data).hexdigest())
    pairs = defaultdict(Counter)
    compared = within_three = raw_exact = 0
    max_difference = 0
    source_pixels, guest_pixels = canvas.load(), guest.load()
    guest_nonblack = sum(pixel != (0, 0, 0) for pixel in guest.getdata())
    pixels = ((source_pixels[x, y], guest_pixels[x, y]) for y in range(guest.height) for x in range(guest.width))
    for source, target in pixels:
        if not source[3]:
            continue
        compared += 1
        color = brain_flash_rgb(source[:3], white) if white else source[:3]
        if dac:
            # Observed QEMU VGA6→8 expansion: replicate the low DAC bit.
            color = tuple(((value >> 2) << 2) | (3 if value & 4 else 0) for value in color)
        pairs[color][target] += 1
        difference = max(abs(a - b) for a, b in zip(color, target))
        max_difference = max(max_difference, difference)
        within_three += difference <= 3
        raw_exact += difference == 0
    mapping = [(source, counts.most_common(1)[0][0], counts.most_common(1)[0][1]) for source, counts in sorted(pairs.items())]
    bijective = all(len(counts) == 1 for counts in pairs.values()) and len({target for _, target, _ in mapping}) == len(mapping)
    return dict(
        moduleSha256=hashlib.sha256(module.read_bytes()).hexdigest(),
        frameSha256=hashlib.sha256(frame.read_bytes()).hexdigest(),
        resourceType=variant, state=state, halves=halves, center=center, whiteStep=white, vgaDac=dac,
        bounds=canvas.getchannel('A').getbbox(), comparedOpaquePixels=compared,
        guestNonblackPixels=guest_nonblack,
        bijectivePaletteClasses=bijective,
        paletteClassMatchedPixels=sum(count for _, _, count in mapping),
        exactRgbPixels=raw_exact, rgbWithinThreePixels=within_three, maxRgbDifference=max_difference,
        paletteMapping=[dict(sourceRGB=source, guestRGB=target, support=count) for source, target, count in mapping],
        resources=list(used.values()),
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('module', type=Path)
    parser.add_argument('frame', type=Path)
    parser.add_argument('--variant', choices=('QICT', 'SICT'), default='SICT')
    parser.add_argument('--state', type=int, required=True)
    parser.add_argument('--center', nargs=2, type=int, required=True)
    parser.add_argument('--halves', choices=('0:0', '0:1', '1:0', '1:1'), default='0:0')
    parser.add_argument('--white', type=int, choices=range(11), default=0)
    parser.add_argument('--vga-dac', action='store_true', help='Apply the observed native QEMU VGA DAC mapping')
    args = parser.parse_args()
    print(json.dumps(compare(args.module, args.frame, {'QICT': 32516, 'SICT': 32517}[args.variant], args.state, args.center, args.halves, args.white, args.vga_dac), indent=2))
