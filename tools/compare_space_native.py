#!/usr/bin/env python3
"""Compare the production Nomad painter with qualified native Space frame100.

The private Windows capture is supplied by path; no guest screenshot is copied
into the repository. Only opaque body pixels outside the five live lamp boxes
are compared. The declared guest DAC mapping is separate from logical RGB.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from PIL import Image
from trek_snapshot import snapshot

ROOT = Path(__file__).resolve().parents[1]


def compare(native, output=None):
    proof = json.loads((ROOT/'docs/star-trek-space-ships.json').read_text())
    if hashlib.sha256(native.read_bytes()).hexdigest() != proof['sampleFramesSha256']['100']:
        raise ValueError('Expected the independently qualified native Space frame100')
    data = json.loads((ROOT/'all/art/startrek/space/index.json').read_text())
    original = Image.open(ROOT/'all/art/startrek/space'/data['bitmaps']['space-ship-11']['file']).convert('RGBA')
    guest = Image.open(native).convert('RGB')
    quant = json.loads((ROOT/'docs/star-trek-space.json').read_text())['guestQuantization']
    dac = lambda rgb: tuple(quant.get(str(v), v) for v in rgb)
    colours = [dac(c) for c in data['spaceSource']['ships']['nomadColours']]
    lamps = data['spaceSource']['ships']['nomadLamps']; x0, y0 = 556, 229
    selected = [colours.index(guest.getpixel((x0+p['rect'][0], y0+p['rect'][1]))) for p in lamps]
    pose = {'ships': [dict(factory=11, rect=[556, 229, 610, 437], lamps=selected)]}
    with tempfile.TemporaryDirectory(prefix='space-native-') as directory:
        image = output or Path(directory)/'production.png'
        snapshot('space', image, width=640, height=480, space_ships_pose=pose)
        browser = Image.open(image).convert('RGB')
        count = source_errors = native_errors = 0
        for y in range(original.height):
            for x in range(original.width):
                if not original.getpixel((x, y))[3] or any(p['rect'][0] <= x < p['rect'][2]
                        and p['rect'][1] <= y < p['rect'][3] for p in lamps): continue
                colour = browser.getpixel((x0+x, y0+y)); count += 1
                source_errors += colour != original.getpixel((x, y))[:3]
                native_errors += dac(colour) != guest.getpixel((x0+x, y0+y))
        result = dict(pixels=count, sourceMismatches=source_errors, nativeMismatches=native_errors,
            nativeSha256=hashlib.sha256(native.read_bytes()).hexdigest(),
            browserPngSha256=hashlib.sha256(image.read_bytes()).hexdigest(), pose=pose,
            scope='Opaque non-lamp body only; declared Windows DAC mapping; no whole-frame/timing claim')
    if count != 7774 or source_errors or native_errors: raise AssertionError(result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('native', type=Path); parser.add_argument('--image', type=Path)
    parser.add_argument('--report', type=Path); args = parser.parse_args()
    result = compare(args.native, args.image); text = json.dumps(result, indent=2)+'\n'
    if args.report: args.report.write_text(text)
    print(text)
