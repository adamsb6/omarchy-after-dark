#!/usr/bin/env python3
"""Compare original Sickbay glyph placement/wrapping to a private native frame.

Usage: SCRIPT FRAME.png [--profile 112] [--jitter 4]. No native images are
exported. The oracle fixture supplies ordered text glyphs, independently matched
by the production text model. This compares a prefix's exact yellow mask with
the native text area; it does not infer wall-clock/AV synchronization, full-frame
RGB parity, or an original CPU cadence from a recording.
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageChops
ROOT = Path(__file__).resolve().parents[1]


def compare(frame, profile=112, jitter=4):
    native = Image.open(frame).convert('RGB')
    if native.size != (640, 480) or not 0 <= jitter < 6:
        raise ValueError('Qualified native layout is640x480, top placement, jitter0..5')
    folder = ROOT / 'all/art/startrek/sickbay'
    data = json.loads((folder / 'index.json').read_text())
    fixture = json.loads((ROOT / 'tests/fixtures/sickbay-original-text.json').read_text())
    case = next(c for c in fixture['controllers'] if c['profile'] == str(profile) and c['font'] == '101')
    font = data['fonts']['101']
    atlas = Image.open(folder / data['bitmaps'][font['bitmap']]['file']).getchannel('A')
    native_mask = Image.new('L', native.size)
    pixels = getattr(native, 'get_flattened_data', native.getdata)()
    native_mask.putdata([255 if pixel == (255, 255, 0) else 0 for pixel in pixels])
    # All monitor artwork ends above this text area in the qualified layout.
    bounds = (52, 328, 564, 480)
    target = native_mask.crop(bounds)
    canvas = Image.new('L', native.size)
    best = None
    for index, (clock, char, x, baseline) in enumerate(case['glyphs'], 1):
        i = ord(char) - font['first']
        if 0 <= i < len(font['offsets']):
            left = font['offsets'][i]
            right = font['offsets'][i + 1] if i + 1 < len(font['offsets']) else atlas.width
            canvas.paste(atlas.crop((left, 0, right, atlas.height)), (x, baseline + jitter - font['ascent']))
        expected = canvas.crop(bounds)
        mismatch = ImageChops.difference(expected, target).histogram()[255]
        if best is None or mismatch < best['mismatchedPixels']:
            best = dict(originalCommandPrefixRange=[index, index], declaredOracleClockMs=clock,
                        mismatchedPixels=mismatch, expectedYellowPixels=expected.histogram()[255],
                        nativeYellowPixels=target.histogram()[255])
        elif mismatch == best['mismatchedPixels']:
            best['originalCommandPrefixRange'][1] = index
    return dict(frameSha256=hashlib.sha256(frame.read_bytes()).hexdigest(), profile=profile, jitter=jitter,
                viewport=[640, 480], textBoundsExclusive=list(bounds), font='STFT101', **best,
                scope='Exact yellow text mask only. Prefix selection does not establish recording clock or audio/video synchronization.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('frame', type=Path)
    parser.add_argument('--profile', type=int, choices=range(106, 128), default=112)
    parser.add_argument('--jitter', type=int, choices=range(6), default=4)
    args = parser.parse_args()
    print(json.dumps(compare(args.frame, args.profile, args.jitter), indent=2))
