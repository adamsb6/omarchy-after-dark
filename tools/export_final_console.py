#!/usr/bin/env python3
"""Recover Final Exam's procedural console art from its native reference take.

The original module draws this artwork rather than supplying a console DIB.
Keep the input framebuffer private; export only the hardware artwork with its
question, answers and status prompt removed. No generated or painted substitute
pixels are used outside that black text rectangle.
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
MODULE_SHA256 = '723dacbf2e579958073fcbf060381cd000d44f3b4a771fbee1b4f13615484c6d'
TEXT_RECT = (175, 76, 488, 356)  # right and bottom exclusive


def extract_console(image):
    if image.size != (640, 480):
        raise ValueError('Use the original 640x480 full-screen console take')
    image = image.convert('RGB').copy()
    ImageDraw.Draw(image).rectangle((TEXT_RECT[0], TEXT_RECT[1],
                                     TEXT_RECT[2]-1, TEXT_RECT[3]-1), fill='black')
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('frame', type=Path)
    parser.add_argument('--module', type=Path, required=True)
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
        file='console.png', sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
        scope='Static console hardware artwork; lamp animation remains separate',
        copyright='TM, ® & ©1992 Paramount Pictures. Berkeley Systems Authorized User. See NOTICE.')
    (ROOT / 'tools/startrek-final-console.json').write_text(json.dumps(provenance, indent=2)+'\n')
    print(out)


if __name__ == '__main__':
    main()
