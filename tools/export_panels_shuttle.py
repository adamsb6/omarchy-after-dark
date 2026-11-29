#!/usr/bin/env python3
"""Recover the original Shuttle Panel's stationary instrument artwork.

The local native recording stays outside the repository. Across 61 stationary
frames, the moving green scan line reveals the underlying panel. The 17 pixels
always covered by its fixed endpoint lie on the solid plot fill, as independently
established by PANELS11's drawing program. This does not qualify moving-line
rasterization, other instruments, or the whole screensaver.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FRAMES = Path('captures/star-trek-1992/ship-panels/vga16/default/take-001/frames')
# Native DAC colors to the original XRGBColor components (high bytes). These
# are literal PANELS11/3 graphics-state colors, not a new color scheme.
COLORS = {
    (32,32,32):(34,34,34), (168,168,168):(170,170,170),
    (119,119,119):(119,119,119), (71,71,71):(68,68,68),
    (184,184,184):(187,187,187), (16,16,16):(17,17,17),
    (255,255,255):(255,255,255), (255,207,0):(255,204,0),
    (103,152,0):(101,152,0), (192,119,0):(195,117,0),
}
HIDDEN = {(193,242),(193,243),(193,244),(194,244),(193,245),(194,245),
          (193,246),(194,246),(195,246),(194,247),(195,247),(194,248),
          (195,248),(196,248),(194,249),(195,249),(196,249)}


def recover(reference_root):
    images, sources = [], []
    for index in range(12,73):
        path = reference_root / FRAMES / f'{index:06}.png'
        sources.append(dict(frame=str(FRAMES/path.name),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        with Image.open(path) as image:
            if image.size != (640,480): raise ValueError('Unexpected native viewport')
            images.append(image.convert('RGB').crop((196,106,496,406)).load())
    output = Image.new('RGB',(300,300)); pixels = output.load(); hidden = set(); transient = []
    for y in range(300):
        for x in range(300):
            observed = Counter(image[x,y] for image in images)
            if 55 <= x < 255 and 50 <= y < 250:
                observed.pop((103,152,0),None)  # Only the moving ray uses green inside the plot.
            if not observed:
                hidden.add((x,y)); color = (255,207,0)
            elif len(observed) == 1:
                color = next(iter(observed))
            else:
                color,votes = observed.most_common(1)[0]
                if votes < 30 or votes/sum(observed.values()) < .98:
                    raise ValueError(f'Nonstationary artwork at {(x,y)}: {observed}')
                transient.append(dict(x=x,y=y,votes=votes,observations=sum(observed.values())))
            pixels[x,y] = COLORS[color]
    if hidden != HIDDEN: raise ValueError('Unobserved pixels changed; requalify the native recording')
    return output, sources, transient


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference_root',type=Path)
    args = parser.parse_args()
    image,sources,transient = recover(args.reference_root)
    target = ROOT/'all/art/startrek/ship-panels/shuttle.png'
    image.save(target)
    proof = dict(schema=1,scope='Stationary Shuttle Panel only',bitmap='shuttle.png',
        sha256=hashlib.sha256(target.read_bytes()).hexdigest(),crop=[196,106,496,406],
        sourceFrames=sources,nativeObservedPixels=90000-len(HIDDEN),
        nativeTransientPixels=transient,
        inferredSolidFillPixels=[list(p) for p in sorted(HIDDEN)],
        inference='PANELS11 draws a solid yellow plot here; all 17 pixels remain covered by the fixed ray endpoint.',
        palette=[dict(native=list(k),original=list(v)) for k,v in COLORS.items()],
        limitations=['The moving ray raster is not verified by this stationary extraction.',
                      'The original reference uses VGA16; original logical RGB colors are retained.',
                      'Other Ship Panels instruments remain reconstructed.'])
    (ROOT/'tools/startrek-panels-shuttle.json').write_text(json.dumps(proof,indent=2)+'\n')


if __name__=='__main__': main()
