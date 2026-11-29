"""Preserve opaque XEnterprise drawing banks used by AD_MOD33.

The generic sprite exporter deliberately keys borders. XEnterprise uses opaque
CopyPixels for its animation sheets, so its original nonblack border pixels
must survive. These are original resources, without redrawn or filled artwork.
"""
import hashlib
from pathlib import Path
from adextract import extract

HASHES = {'AD_MOD.DLL': 'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306',
          'ST_SVGA.DLL': '7af2aa7584e585d2095b4ef7f197f200fbea109138fb0341506d5f975546b9b9',
          'ST_MASKS.DLL': 'eec4950cdcdd8b53d1ea9ee65963dedb333bcc4a35d8b2ceab204f2873341f82'}


def attach_enterprise33(source, out, manifest):
    from adstartrek import bitmap_data, brain_stretch
    from PIL import Image, ImageOps
    source = Path(source)
    for name, digest in HASHES.items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest() != digest:
            raise ValueError('XEnterprise geometry requires the qualified original '+name)
    _, resources = extract(source/'ST_SVGA.DLL')
    bank = bitmap_data(resources); records = {}
    for rid in range(1810, 1821):
        resource, image, depth = max(bank[rid], key=lambda row: (row[2], row[0].type))
        key = 'enterprise33-'+str(rid); file = key+'.png'
        image.convert('RGBA').save(out/file)
        manifest['bitmaps'][key] = dict(file=file, w=image.width, h=image.height, monochrome=False)
        records[str(rid)] = dict(bitmap=key, depth=depth, sourceSha256=hashlib.sha256(resource.data).hexdigest(),
                                rgbSha256=hashlib.sha256(image.convert('RGB').tobytes()).hexdigest())
    _, mask_resources = extract(source/'ST_MASKS.DLL')
    masks = bitmap_data(mask_resources); mask_records = {}
    for rid in [1810, 1811]:
        resource, image, _ = masks[rid][0]
        size = bank[rid][0][1].size; key = 'enterprise33-mask-'+str(rid); file = key+'.png'
        alpha = ImageOps.invert(brain_stretch(image, size).convert('L'))
        rgba = Image.new('RGBA', size, 'white'); rgba.putalpha(alpha); rgba.save(out/file)
        manifest['bitmaps'][key] = dict(file=file, w=size[0], h=size[1], monochrome=False)
        mask_records[str(rid)] = dict(bitmap=key, sourceSize=list(image.size), canvasSize=list(size),
            sourceSha256=hashlib.sha256(resource.data).hexdigest(),
            alphaSha256=hashlib.sha256(alpha.tobytes()).hexdigest())
    manifest['enterprise33Source'] = dict(sourceHashes=HASHES, images=records, masks=mask_records,
        front=dict(body=1811, size=[180, 82], atlas=[48, 17],
            nacelles=[[21, 8, 32, 25]], frames=[[0, 0, 11, 17], [11, 0, 22, 17], [22, 0, 33, 17]],
            lamps=[[40, 26, 45, 29], [153, 14, 157, 17], [151, 39, 155, 42]],
            lampFrames=[[[33, 0, 38, 3], [38, 0, 43, 3]], [[33, 3, 37, 6], [37, 3, 41, 6]], [[33, 6, 37, 9], [37, 6, 41, 9]]],
            assembly=[dict(bitmap=1814, rect=[0, 0, 11, 17]), dict(bitmap=1815, rect=[11, 0, 22, 17]),
                dict(bitmap=1811, source=[21, 8, 32, 25], rect=[22, 0, 33, 17]),
                dict(bitmap=1816, rect=[33, 0, 38, 3]), dict(bitmap=1811, source=[40, 26, 45, 29], rect=[38, 0, 43, 3]),
                dict(bitmap=1817, rect=[33, 3, 37, 6]), dict(bitmap=1811, source=[153, 14, 157, 17], rect=[37, 3, 41, 6]),
                dict(bitmap=1818, rect=[33, 6, 37, 9]), dict(bitmap=1811, source=[151, 39, 155, 42], rect=[37, 6, 41, 9])]),
        side=dict(body=1810, size=[242, 75], atlas=[32, 13],
            nacelles=[[128, 7, 135, 20], [130, 29, 137, 42]], frames=[[0, 0, 7, 13], [7, 0, 14, 13], [14, 0, 21, 13]],
            lamps=[[171, 27, 174, 30], [169, 47, 173, 50]],
            lampFrames=[[[21, 0, 24, 3], [24, 0, 27, 3]], [[21, 3, 25, 6], [25, 3, 29, 6]]],
            assembly=[dict(bitmap=1812, rect=[0, 0, 7, 13]), dict(bitmap=1813, rect=[7, 0, 14, 13]),
                dict(bitmap=1810, source=[128, 7, 135, 20], rect=[14, 0, 21, 13]),
                dict(bitmap=1819, rect=[21, 0, 24, 3]), dict(bitmap=1810, source=[171, 27, 174, 30], rect=[24, 0, 27, 3]),
                dict(bitmap=1820, rect=[21, 3, 25, 6]), dict(bitmap=1810, source=[169, 47, 173, 50], rect=[25, 3, 29, 6])]),
        periodMilliseconds=333, initialPhase=2,
        source='AD_MOD33:0298 default initialization;02de/0b45 padded front/side atlas assembly;1680/1851 DrawSide/Front;1a22/1b0e offscreen updates;1cae/1e5a patch copies;1ff4/2186 flips;2362 strict unsigned timer.')
