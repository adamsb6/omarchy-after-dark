"""Original SPACE actor constants and masked, padded bitmap canvases.

The thirteen qualified actors retain original image pixels and mask dimensions.
Independent native-raster limits remain documented per artwork family.
"""
import hashlib
from pathlib import Path
import struct
from PIL import Image, ImageOps
from adextract import extract
from ne16 import NE

HASHES = {
    'SPACE.AD': '2b46e905f5876b410209ec03d2e51487deaeb2eaa6bfec9b462e45189daa2ea0',
    'AD_MOD.DLL': 'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306',
    'ST_SVGA.DLL': '7af2aa7584e585d2095b4ef7f197f200fbea109138fb0341506d5f975546b9b9',
    'ST_RESDB.DLL': '6d877ba1d72b901e1f97ad1d3c95bfb42a4edb7653f0b26539fa4b20a5907656',
    'ST_MASKS.DLL': 'eec4950cdcdd8b53d1ea9ee65963dedb333bcc4a35d8b2ceab204f2873341f82'}


def attach_space_ships(source, out, manifest):
    from adstartrek import bitmap_data
    source = Path(source)
    for name, digest in HASHES.items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Space actors require the qualified original '+name)
    definitions = [
        dict(factory=0, segment=12, name='Klingon zoom', weight=100, order=0, zoom=True),
        dict(factory=1, segment=19, name='Enterprise zoom', weight=100, order=1, zoom=True),
        dict(factory=2, segment=20, name='Rolling Enterprise', weight=15, order=4, rolling=True, size=[68,27]),
        dict(factory=3, segment=11, name='Enterprise warp', weight=100, order=7, warp=True),
        dict(factory=4, segment=4, name='Shuttle', weight=100, order=10, period=32, size=[200, 59], bitmap=3007, initialFlip=0),
        dict(factory=5, segment=7, name='Enterprise side', weight=100, order=6, period=32, size=[242, 75], enterprise=True, initialFlip=0),
        dict(factory=6, segment=23, name='Romulan', weight=100, order=8, period=32, size=[80, 26], bitmap=2405, initialFlip=0),
        dict(factory=7, segment=22, name='Tholian', weight=100, order=8, period=32, size=[56, 55], bitmap=2404, initialFlip=0),
        dict(factory=8, segment=5, name='Borg cube', weight=30, order=11, period=100, size=[0, 0],
            frames=[dict(bitmap=3008, size=[60, 54]), dict(bitmap=3009, size=[50, 55]), dict(bitmap=3010, size=[47, 54])]),
        dict(factory=9, segment=21, name='Space Station', weight=30, order=3, period=100, size=[176, 118], bitmap=3004, initialFlip=0),
        dict(factory=10, segment=6, name='Comet', weight=8, order=2, period=50, size=[216, 53], bitmap=3005, initialFlip=1),
        dict(factory=11, segment=16, name='Nomad', weight=15, order=12, period=0, size=[54, 208], bitmap=3006, initialFlip=0),
        dict(factory=12, segment=18, name='Melting Klingon', weight=100, order=9, melt=True, size=[112, 95], bitmap=3000)]
    _, resources = extract(source/'ST_SVGA.DLL'); images = bitmap_data(resources)
    _, mask_resources = extract(source/'ST_MASKS.DLL'); masks = bitmap_data(mask_resources)
    for row in definitions:
        if row.get('rolling') or row.get('enterprise') or row.get('zoom') or row.get('warp'): continue
        if row['factory'] == 8:
            for index, frame in enumerate(row['frames']):
                rid = frame['bitmap']; resource, image, _ = images[rid][0]; mask_resource, mask, _ = masks[rid][0]
                if list(image.size) != frame['size'] or mask.size != image.size: raise ValueError('Unqualified Borg image/mask dimensions')
                image = image.convert('RGBA'); image.putalpha(ImageOps.invert(mask.convert('L')))
                key = 'space-ship-8-'+str(index); file = key+'.png'; image.save(out/file)
                manifest['bitmaps'][key] = dict(file=file, w=image.width, h=image.height, monochrome=False)
                frame.update(art=key, rgbaSha256=hashlib.sha256(image.tobytes()).hexdigest(),
                    imageSha256=hashlib.sha256(resource.data).hexdigest(), maskSha256=hashlib.sha256(mask_resource.data).hexdigest())
            continue
        rid = row['bitmap']; resource, original, _ = max(images[rid], key=lambda r: (r[2], r[0].type))
        mask_resource, mask, _ = masks[rid][0]
        if mask.size != original.size: raise ValueError('Unqualified Space actor mask expansion')
        rgba = original.convert('RGBA'); rgba.putalpha(ImageOps.invert(mask.convert('L')))
        # Source13 rounds the backing canvas width to eight pixels; mirror the
        # complete padded canvas, not just the visible DIB. Unpainted padding
        # is transparent here; original uninitialized GDI padding is not claimed.
        canvas = Image.new('RGBA', tuple(row['size'])); canvas.paste(rgba, (0, 0))
        key = 'space-ship-'+str(row['factory']); file = key+'.png'; canvas.save(out/file)
        manifest['bitmaps'][key] = dict(file=file, w=canvas.width, h=canvas.height, monochrome=False)
        row.update(art=key, sourceSize=list(original.size),
            imageSha256=hashlib.sha256(resource.data).hexdigest(), maskSha256=hashlib.sha256(mask_resource.data).hexdigest(),
            rgbaSha256=hashlib.sha256(canvas.tobytes()).hexdigest())
    ne = NE(source/'AD_MOD.DLL')
    manifest['spaceSource']['ships'] = dict(sourceHashes=HASHES, definitions=definitions,
        sineHalf=list(struct.unpack_from('<129H', ne.segs[62]['data'], 0x30a)),
        nomadLamps=[dict(rect=[x, y, x+w, y+h]) for x, y, w, h in
                    [(32, 110, 3, 8), (36, 110, 3, 8), (20, 145, 2, 3), (26, 150, 2, 3), (20, 155, 2, 3)]],
        nomadColours=[[0, 0, 0], [255, 0, 0], [0, 255, 0], [0, 0, 255], [176, 176, 0]],
        callbackMilliseconds=50,
        spriteMaximum=[252, 216],
        borgJitter=[list(pair) for pair in struct.iter_unpack('<2h', NE(source/'SPACE.AD').segs[29]['data'][0x100:0x10c])],
        qualifications=[
            'All thirteen original actor factories are enabled with their original chooser weights. Individual native raster/palette limits remain documented separately.',
            'Original Borg initialization deliberately begins with a zero-size Sprite rectangle. Its three-frame phase and previous rectangle dimensions persist across respawns.',
            'Original Time/Draw ordering, per-actor timers and RNG are retained. Untimed Nomad movement is normalized to20Hz on modern displays; native guest cadence is workload/CPU dependent.',
            'Original padded canvas geometry is retained. Unpainted GDI padding is transparent as a modern compatibility policy; its uninitialized guest memory contents are unqualified.'],
        source='SPACE2:090d director,8:0111/0151/01f1 eligibility/collision/insertion,13:03dd/0530 movement/baseSpawn;4/7/23/22/21/6 specific spawns;16/17 Nomad;AD_MOD43:00a6/012a fixed sine.')
    from adspace_zoom import attach_space_zoom
    attach_space_zoom(source, manifest)
    from adspace_warp import attach_space_warp
    attach_space_warp(source, manifest)
    from adspace_borg import attach_space_borg
    attach_space_borg(source, manifest)
    from adspace_melt import attach_space_melt
    attach_space_melt(manifest)
    from adspace_rolling import attach_space_rolling
    attach_space_rolling(source, manifest)
