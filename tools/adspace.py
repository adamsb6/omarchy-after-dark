"""Decode Space's original indexed sky artwork without losing palette indices."""
import hashlib
import struct
from pathlib import Path
from adextract import extract
from ne16 import NE

SPACE_SHA256 = '2b46e905f5876b410209ec03d2e51487deaeb2eaa6bfec9b462e45189daa2ea0'


def space_data(source, stretch):
    # Import lazily: the main exporter also calls this hook.
    from adstartrek import bitmap_data, resource_classes
    path = Path(source) / 'SPACE.AD'
    if hashlib.sha256(path.read_bytes()).hexdigest() != SPACE_SHA256:
        raise ValueError('Space controller offsets require the qualified original SPACE.AD')
    _, resources = extract(path)
    bank, classes = bitmap_data(resources), resource_classes(resources)
    indexed = {}
    for rid in [*range(40, 46), *range(50, 60)]:
        resource, image, depth = next(item for item in bank[rid] if classes[item[0].type] == 'SICT')
        if depth != 4 or image.mode != 'P':
            raise ValueError('Expected original four-bit Space artwork')
        indexed[str(rid)] = dict(w=image.width, h=image.height,
            pixels=''.join(format(value, 'x') for value in image.getdata()),
            sourceSha256=hashlib.sha256(resource.data).hexdigest())
    # The big in-cloud star uses the separate MICT mask. Its original mask
    # canvas is the AINF17x17 rectangle, then CopyPixelsMask reduces it to8x8.
    _, mask, _ = next(item for item in bank[40] if item[2] == 1)
    mask = stretch(stretch(mask.convert('RGBA'), (17, 17)), (8, 8)).convert('L')
    ne = NE(path)
    return dict(sourceSha256=SPACE_SHA256, indexedImages=indexed,
        insideStarMask=''.join('0' if value else '1' for value in mask.getdata()),
        redrawMilliseconds=list(struct.unpack_from('<8I', ne.segs[29]['data'], 0x52)),
        starAreaDivisor=1336, calibratedExtraStars=19,
        calibration=dict(viewport=[640, 480], target=229, observedDraws=[237, 256, 259, 233, 253],
            overshootRange=[4, 30], meanOvershoot=18.6,
            policy='Fixed19 extra draws approximates the measured guest CPU/GDI100ms batch overshoot; only640x480 is independently calibrated.'),
        source='SPACE15:0364..05e7 sky initialization;0848 palette chooser;0f14..16b7 cloud joins/rejection;16b8..1997 star sampler. Original4bpp SICT indices, before Windows display-palette realization.')
