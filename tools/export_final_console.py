#!/usr/bin/env python3
"""Recover Final Exam's procedural console art from its native reference take.

The original module draws this artwork rather than supplying a console DIB.
Keep the input framebuffer private; export only the hardware artwork with its
question, answers and status prompt removed. No generated or painted substitute
pixels are used outside the live text rectangles.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
MODULE_SHA256 = '723dacbf2e579958073fcbf060381cd000d44f3b4a771fbee1b4f13615484c6d'
TEXT_RECT = (175, 76, 488, 356)
HEADING_RECT = (158, 84, 175, 104)  # wider instruction heading, inside rounded border


def extract_console(image):
    if image.size != (640, 480):
        raise ValueError('Use the original 640x480 full-screen console take')
    image = image.convert('RGB').copy()
    ImageDraw.Draw(image).rectangle((TEXT_RECT[0], TEXT_RECT[1],
                                     TEXT_RECT[2]-1, TEXT_RECT[3]-1), fill='black')
    ImageDraw.Draw(image).rectangle((HEADING_RECT[0], HEADING_RECT[1],
                                    HEADING_RECT[2]-1, HEADING_RECT[3]-1), fill='black')
    return image


def extract_indicators(frames):
    """Take the two stable original lamp states, excluding transition frames.

    FINAL 3:5912 uses twenty fixed-colour lamps and two intensity indices.
    The two most frequent complete rasters distinguish those states without
    mistaking a half-built console or an erased lamp for the unlit artwork.
    """
    atlas = Image.new('RGB', (98, 24 * 49))
    records = []
    for n in range(24):
        box = ((528 + n // 10 * 25, 83 + n % 10 * 27, 24, 24)
               if n < 20 else (64, 152 + (n - 20) * 49, 49, 49))
        x, y, w, h = box
        samples = Counter()
        sources = {}
        for name, image in frames:
            crop = image.crop((x, y, x+w, y+h))
            raster = crop.tobytes()
            samples[raster] += 1
            sources.setdefault(raster, name)
        stable = samples.most_common(2)
        if len(stable) != 2 or min(count for _, count in stable) < 3:
            raise ValueError('Both stable native lamp states must be observed')
        states = sorted((raster for raster, _ in stable),
                        key=lambda b: sum(max(b[i:i+3]) for i in range(0, len(b), 3)))
        if states[0] == states[1]:
            raise ValueError('Lamp did not change intensity')
        records.append(dict(rect=list(box), atlasY=n*49, sources=[sources[b] for b in states]))
        for state, raster in enumerate(states):
            atlas.paste(Image.frombytes('RGB', (w,h), raster), (state*49, n*49))
    return atlas, records


def extract_gauge(frames):
    """Recover the cleared clock and all sixteen native countdown wedges.

    FINAL3:2dde-2df7 paints the wedges only in interactive mode. The original
    uses sixteen clipped polygon regions (3:5e1d,610a,61cc), with a separately
    shaded backing, rather than a flat, smoothly rotating canvas arc.
    """
    rect = (56,70,122,136)
    samples = Counter(); sources = {}
    for name, image in frames:
        crop = image.crop(rect).convert('RGB'); pixels = list(crop.getdata())
        magenta = sum(r>g+50 and b>g+50 for r,g,b in pixels)
        cyan = sum(g>r+50 and b>r+50 for r,g,b in pixels)
        if cyan+magenta < 2400: continue  # blue review dial/unfinished console
        raster = crop.tobytes(); samples[(magenta,raster)] += 1
        sources.setdefault((magenta,raster),name)
    stable = sorted((key for key,count in samples.items() if count>=3),key=lambda key:key[0])
    if len(stable)!=17 or len({key[0] for key in stable})!=17:
        raise ValueError('Record a complete native timeout: all seventeen stable clock rasters are required')
    atlas = Image.new('RGB',(66*17,66)); records=[]
    for i,key in enumerate(stable):
        atlas.paste(Image.frombytes('RGB',(66,66),key[1]),(66*i,0))
        records.append(dict(tick=i,magentaPixels=key[0],source=sources[key]))
    return atlas,records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('frame', type=Path)
    parser.add_argument('--module', type=Path, required=True)
    parser.add_argument('--exam-frame', type=Path)
    parser.add_argument('--lamp-frames', type=Path)
    parser.add_argument('--intro-frame', type=Path)
    parser.add_argument('--gauge-frames', type=Path)
    args = parser.parse_args()
    if hashlib.sha256(args.module.read_bytes()).hexdigest() != MODULE_SHA256:
        parser.error('The frame must come from the supplied original Windows FINAL.AD')
    out = ROOT / 'all/art/startrek/final-exam/console.png'
    with Image.open(args.frame) as image:
        extract_console(image).save(out)
    provenance = dict(
        module='FINAL.AD', moduleSha256=MODULE_SHA256,
        sourceFrameSha256=hashlib.sha256(args.frame.read_bytes()).hexdigest(),
        source='Original Windows1992 full-screen Final Exam, Windows3.11 VGA16',
        canonicalSize=[640,480], removedTextRectangle=list(TEXT_RECT),
        removedHeadingRectangle=list(HEADING_RECT),
        file='console.png', sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
        scope='Static console hardware artwork; lamp animation remains separate',
        copyright='TM, ® & ©1992 Paramount Pictures. Berkeley Systems Authorized User. See NOTICE.')
    if bool(args.exam_frame) != bool(args.lamp_frames):
        parser.error('Supply both the interactive console and the lamp recording')
    if args.exam_frame:
        exam = out.with_name('console-exam.png')
        with Image.open(args.exam_frame) as image:
            extract_console(image).save(exam)
        paths = sorted(args.lamp_frames.glob('*.png'))
        frames = [(p.name, Image.open(p).convert('RGB')) for p in paths]
        atlas, records = extract_indicators(frames)
        atlas_path = out.with_name('indicators.png'); atlas.save(atlas_path)
        provenance['interactive'] = dict(file=exam.name,
            sha256=hashlib.sha256(exam.read_bytes()).hexdigest(),
            sourceFrameSha256=hashlib.sha256(args.exam_frame.read_bytes()).hexdigest())
        used = {name for record in records for name in record['sources']}
        provenance['indicators'] = dict(file=atlas_path.name, w=atlas.width, h=atlas.height,
            sha256=hashlib.sha256(atlas_path.read_bytes()).hexdigest(), lamps=records,
            sourceFrames={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.name in used},
            scope='Native off/on rasters. Twenty right-column lamps, then four answer buttons.')
    if args.intro_frame:
        intro_path = out.with_name('intro.png')
        rect = (175, 76, 488, 337)
        with Image.open(args.intro_frame) as image:
            image.convert('RGB').crop(rect).save(intro_path)
        provenance['intro'] = dict(file=intro_path.name, rect=list(rect),
            sha256=hashlib.sha256(intro_path.read_bytes()).hexdigest(),
            sourceFrameSha256=hashlib.sha256(args.intro_frame.read_bytes()).hexdigest(),
            scope='Original completed title, Starfleet delta and title border; footer is rendered live.')
    if args.gauge_frames:
        paths=sorted(args.gauge_frames.glob('*.png'))
        atlas,records=extract_gauge([(p.name,Image.open(p).convert('RGB')) for p in paths])
        path=out.with_name('gauge.png');atlas.save(path)
        used={record['source'] for record in records}
        provenance['gauge']=dict(file=path.name,rect=[56,70,66,66],frames=records,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            sourceFrames={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.name in used},
            scope='Seventeen native rasters from an interactive five-second timeout. Review dial remains blue and stationary.')
    (ROOT / 'tools/startrek-final-console.json').write_text(json.dumps(provenance, indent=2)+'\n')
    print(out)


if __name__ == '__main__':
    main()
