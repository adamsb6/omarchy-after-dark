#!/usr/bin/env python3
"""Export the 1992 Star Trek modules' original bitmaps, controls and text.

Input is the expanded floppy tree produced by admedia.py. No original code runs.
"""
import argparse
from collections import defaultdict
import hashlib
import io
import json
from pathlib import Path
import re
import struct

from PIL import Image, ImageOps
from adextract import extract, dib_to_bmp
from adstartrek_actors import actor_data
from adspock import spock_source_data
from adkirk import attach_kirk_art
from admission import mission_view, attach_mission_banks
from adscotty import scotty_data
from adpanels import attach_shuttle, attach_clock, attach_intercom, attach_coolant, attach_m5, attach_spocks_screen, attach_food, attach_engineering, attach_panels_director
from adfrontier import projection_data as frontier_projection_data
from adspace import space_data
from adspace_ships import attach_space_ships
from adenterprise import attach_enterprise33
from adtholian import tholian_data, attach_tholian_ships
from adcomms import attach_comms
from adtribbles import tribbles_data, tribbles_control_fields

ROOT = Path(__file__).resolve().parents[1]
MODULES = {
    'BRAINCEL': ('brain-cells', 'Brain Cells'), 'COMMS': ('communications', 'Communications'),
    'FINAL': ('final-exam', 'Final Exam'), 'FRONTIER': ('final-frontier', 'Final Frontier'),
    'HORTA': ('horta', 'Horta'), 'IONSTORM': ('ion-storm', 'Ion Storm'), 'MISSION': ('mission', 'The Mission'),
    'PANELS': ('ship-panels', 'Ship Panels'), 'PLANETS': ('planetary-atlas', 'Planetary Atlas'),
    'SCOTTYS': ('scottys-files', "Scotty's Files"), 'SICKBAY': ('sickbay', 'Sickbay'),
    'SOUNDER': ('sounder', 'Sounder'), 'SPACE': ('space', 'Space'), 'SPOCK': ('spock', 'Spock'),
    'THOLIAN': ('tholian-web', 'Tholian Web'), 'TRIBBLE': ('tribbles', 'Tribbles')
}


def resource_classes(resources):
    classes = {}
    for resource in resources:
        if resource.type != 15: continue
        pos, data = 0, resource.data
        while pos + 6 <= len(data):
            size, kind, rid = struct.unpack_from('<HHH', data, pos)
            if size < 6 or pos + size > len(data): break
            classes[kind & 32767] = data[pos + 6:pos + size].split(b'\0')[0].decode('cp1252')
            pos += size
    return classes


def controls(resources):
    fields = []
    for resource in resources:
        if resource.type != 1000 or len(resource.data) < 32: continue
        data = resource.data; kind = struct.unpack_from('<H', data)[0]
        label = data[2:22].split(b'\0')[0].decode('cp1252', 'replace').rstrip(':')
        if kind not in (1, 3, 5) or not label: continue
        count, value = struct.unpack_from('<HH', data, 22)
        name = re.sub('[^a-z0-9]+', '-', label.lower()).strip('-')
        if kind == 5:
            fields.append(dict(name=name, label=label, type='boolean', default='yes' if value else 'no', values=[], editable=False))
        elif 0 < count <= 100:
            values = [data[32 + i * 16:48 + i * 16].split(b'\0')[0].decode('cp1252', 'replace') for i in range(count)]
            if any(not text or '\ufffd' in text for text in values): raise ValueError('Invalid control labels')
            if kind == 3: selected = min(value, count - 1)
            else:
                cuts = struct.unpack_from('<' + 'H' * count, data, 32 + 16 * count)
                selected = next((i for i, cut in enumerate(cuts) if value <= cut), count - 1)
            fields.append(dict(name=name, label=label, type='choice', default=values[selected], values=list(dict.fromkeys(values)), editable=False))
    return fields


def bitmap_data(resources):
    result = defaultdict(list)
    for resource in resources:
        data = resource.data if resource.data[:2] == b'BM' else dib_to_bmp(resource.data) if resource.type == 2 else None
        if data:
            image = Image.open(io.BytesIO(data)); image.load()
            result[resource.id].append((resource, image, struct.unpack_from('<H', data, 28)[0]))
    return result


def brain_composition_data(bitmaps):
    """Original CellSprite geometry; the image resources are individual parts.

    BRAINCEL 4:2377 constructs up to four source/destination RECTs, then
    4:2140 copies those parts with their masks. It never treats all 17 image
    resources as successive complete cells. The compact table is derived
    from those arithmetic instructions with original HBITMAP dimensions;
    no original code or emulation dependency runs during import.
    """
    data = json.loads((Path(__file__).with_name('startrek-brain-composition.json')).read_text())
    for rid, expected in data['sourceSizes'].items():
        bitmap = bitmaps.get(rid)
        if not bitmap or [bitmap['w'], bitmap['h']] != expected:
            raise ValueError('Brain Cells composition does not match original bitmap ' + rid)
    return data


def brain_sample_axis(source, destination):
    """VGA stretch reduction: discard evenly spaced integer-run scanlines.

    Original Windows native state8 establishes all four reduced dimensions:
    56→54,96→92,45→43,84→80. Center-nearest differs at the deletion boundaries.
    Enlargement retains the nearest sampling independently matched in states5/6.
    """
    if source == destination:
        return list(range(source))
    if destination > source:
        return [((2 * i + 1) * source) // (2 * destination) for i in range(destination)]
    missing = source - destination
    period = source // missing
    first = (period - 1) // 2
    discarded = {first + i * period for i in range(missing)}
    return [i for i in range(source) if i not in discarded]


def brain_resample(image, size):
    image = image.convert('RGBA')
    xx, yy = brain_sample_axis(image.width, size[0]), brain_sample_axis(image.height, size[1])
    pixels = image.load()
    result = Image.new('RGBA', size)
    result.putdata([pixels[x, y] for y in yy for x in xx])
    return result


def brain_flash_rgb(rgb, step):
    """Original XColor16 palette triangle, before display-DAC quantization."""
    return tuple(((value << 8) + (65535 - (value << 8)) * step // 11) >> 8 for value in rgb)


def brain_stretch(image, size):
    """CopyPixelsMask/WinPixels runtime stretch, distinct from loader banks.

    Reduction discards source scanlines around evenly spaced centers. Horizontal
    boundary ties choose the earlier source column; vertical ties choose the
    later row. Native states10/11/16/18 distinguish these from generic nearest
    sampling and from the loader's integer-period bank reduction.
    """
    image = image.convert('RGBA')
    def axis(source, destination, horizontal):
        if destination >= source:
            return [((2 * i + 1) * source) // (2 * destination) for i in range(destination)]
        missing = source - destination
        dropped = {((2 * i + 1) * source - missing - int(horizontal)) // (2 * missing) for i in range(missing)}
        return [i for i in range(source) if i not in dropped]
    xx, yy = axis(image.width, size[0], True), axis(image.height, size[1], False)
    pixels = image.load(); result = Image.new('RGBA', size)
    result.putdata([pixels[x, y] for y in yy for x in xx])
    return result


def attach_brain_banks(out, manifest):
    """Reproduce the source loader's resized copies; preserve all raw PNGs."""
    recipe = manifest['cellComposition']
    manifest['cellBanks'] = {}
    for sequence in recipe['variants'].values():
        for state in (5, 6, 8):
            for rid, sx, sy, sw, sh, x, y, w, h, flip in recipe['poses'][sequence[state]]:
                if (sw, sh) == (w, h):
                    continue
                key = f'{rid}:{w}x{h}'
                if key in manifest['cellBanks']:
                    continue
                name = f'brain-bank-{rid}-{w}x{h}'
                with Image.open(out / manifest['bitmaps'][str(rid)]['file']) as image:
                    brain_resample(image, (w, h)).save(out / (name + '.png'))
                manifest['cellBanks'][key] = name
                manifest['bitmaps'][name] = dict(file=name + '.png', w=w, h=h, monochrome=False, derivedFrom=str(rid))
    manifest['cellStretches'] = {}
    for sequence in recipe['variants'].values():
        for state, pose in enumerate(sequence):
            if state in (5, 6, 8):
                continue
            for rid, sx, sy, sw, sh, x, y, w, h, flip in recipe['poses'][pose]:
                if (sw, sh) == (w, h):
                    continue
                key = f'{rid}:{w}x{h}:{flip}'
                if key in manifest['cellStretches']:
                    continue
                name = f'brain-stretch-{rid}-{w}x{h}-flip{flip}'
                with Image.open(out / manifest['bitmaps'][str(rid)]['file']) as raw:
                    image = raw.convert('RGBA')
                    if flip & 1: image = ImageOps.mirror(image)
                    if flip & 2: image = ImageOps.flip(image)
                    brain_stretch(image, (w, h)).save(out / (name + '.png'))
                manifest['cellStretches'][key] = name
                manifest['bitmaps'][name] = dict(file=name + '.png', w=w, h=h, monochrome=False, derivedFrom=str(rid), flip=flip)


def brain_controller_data(resources):
    """Keep raw original slider values, labels and annotations losslessly."""
    sliders = {}
    for rid, name in ((1, 'max-cells'), (2, 'clear-every')):
        resource = next(r for r in resources if r.type == 1000 and r.id == rid)
        data = resource.data
        count, default = struct.unpack_from('<HH', data, 22)
        labels = [data[32 + i * 16:48 + i * 16].split(b'\0')[0].decode('cp1252') for i in range(count)]
        cuts = list(struct.unpack_from('<' + 'H' * count, data, 32 + count * 16))
        selected = next((i for i, cut in enumerate(cuts) if default <= cut), count - 1)
        positions = [min(100, 0 if i == 0 else cuts[i - 1] + 1) for i in range(count)]
        if name == 'clear-every':
            positions = []
            for label in labels:
                match = re.fullmatch(r'(\d+)\s+(sec|min)', label)
                seconds = int(match[1]) * (60 if match[2] == 'min' else 1)
                positions.append(0 if seconds <= 15 else round(seconds / 6))
        positions[selected] = default
        sliders[name] = dict(labels=labels, annotations=cuts, default=default, defaultLabel=selected, legacyPositions=positions)
    return dict(version=1, source='BRAINCEL.AD:3:04ad..0554 population;4:1c77..2131 controller;4:3c83..48be paths',
        tickMs=75, movingLimit=2, normalStep=30, purgeStep=40, cellWidth=85, cellHeight=81, edgeThickness=17, sliders=sliders)


def brain_control_fields(resources):
    fields = controls(resources)
    for field in fields:
        slider = brain_controller_data(resources)['sliders'].get(field['name'])
        if not slider:
            continue
        field.update(type='range', default=str(slider['default']), values=[], minimum=0, maximum=100, step=1,
            annotations=[dict(value=value, label=label) for value, label in zip(slider['annotations'], slider['labels'])],
            legacyValues={label: str(value) for label, value in zip(slider['labels'], slider['legacyPositions'])})
        if field['name'] == 'clear-every':
            field.update(displayUnit='seconds', displayScale=6, displayMinimum=15)
    return fields


def horta_controller_data(resources):
    """Keep the original fertility range and effective population controls.

    HORTA2:105c..10b8 converts raw0..100 to1..3 Horta,0..10 redshirts,
    and fertility301-3*raw (zero disables). Count choices already represent
    every distinct result; retain them to avoid ambiguous numeric migrations.
    """
    sliders = {}
    for rid, name, expected_count in ((1, 'horta', 3), (2, 'red-shirts', 11), (3, 'fertility', 7)):
        data = next(r.data for r in resources if r.type == 1000 and r.id == rid)
        count, default = struct.unpack_from('<HH', data, 22)
        if struct.unpack_from('<H', data)[0] != 1 or count != expected_count or default > 100:
            raise ValueError('Unexpected original Horta slider ' + name)
        labels = [data[32 + i * 16:48 + i * 16].split(b'\0')[0].decode('cp1252') for i in range(count)]
        cuts = list(struct.unpack_from('<' + 'H' * count, data, 32 + 16 * count))
        selected = next((i for i, cut in enumerate(cuts) if default <= cut), count - 1)
        positions = [min(100, 0 if i == 0 else cuts[i - 1] + 1) for i in range(count)]
        positions[selected] = default
        sliders[name] = dict(default=default, labels=labels, annotations=cuts, legacyPositions=positions)
    return dict(version=1, source='HORTA2:105c..10b8 controls;3:0cf9..0ea6 eggs;8:05ac..0c43 hatchlings',
        sliders=sliders, populationDefault=min(3, 1 + sliders['horta']['default'] * 3 // 101),
        redshirtDefault=sliders['red-shirts']['default'] // 10, babySlots=3,
        hatchDelayMilliseconds=20000, hatchDelayRandom=15000, babyTickMilliseconds=200,
        fertilityPeriod='raw == 0 ? 0 : 301 - 3*raw')


def horta_control_fields(resources):
    fields = controls(resources)
    data = horta_controller_data(resources)
    for field in fields:
        if field['name'] == 'horta':
            field['default'] = str(data['populationDefault'])
        elif field['name'] == 'red-shirts':
            field['default'] = str(data['redshirtDefault'])
        elif field['name'] == 'fertility':
            slider = data['sliders']['fertility']
            field.update(type='range', default=str(slider['default']), values=[], minimum=0, maximum=100, step=1,
                annotations=[dict(value=value, label=label) for value, label in zip(slider['annotations'], slider['labels'])],
                legacyValues={label: str(value) for label, value in zip(slider['labels'], slider['legacyPositions'])})
    return fields


def sickbay_data(resources, classes):
    """Decode the two original Sickbay record formats without assigning units.

    SKDI contains four Pascal strings. SKSD contains selectors, six rows of
    five 16-bit values, a mode byte, a Pascal tag and six rows of five bytes.
    BRAINCEL-style numeric assumptions do not apply: Sickbay loads diagnostic
    text by the SKSD tag through its RT_NAMETABLE alias, not by profile ID.
    """
    cases, profiles, aliases = {}, {}, {}
    for resource in resources:
        if resource.type != 15: continue
        pos, data = 0, resource.data
        while pos + 6 <= len(data):
            size, kind, rid = struct.unpack_from('<3H', data, pos)
            if size < 6 or pos + size > len(data): break
            names = data[pos + 6:pos + size].split(b'\0')
            if len(names) > 1 and names[0] == b'SKDI' and names[1]:
                aliases[names[1].decode('cp1252').upper()] = str(rid & 32767)
            pos += size
    def pascal(data, pos):
        if pos >= len(data) or pos + 1 + data[pos] > len(data):
            raise ValueError('Truncated Sickbay Pascal string')
        end = pos + 1 + data[pos]
        return data[pos + 1:end].decode('cp1252'), end
    for resource in resources:
        kind, data, rid = classes.get(resource.type), resource.data, str(resource.id)
        if kind == 'SKDI':
            record, pos = {}, 0
            for field in ('name', 'symptoms', 'treatment', 'notes'):
                record[field], pos = pascal(data, pos)
            if any(data[pos:]): raise ValueError('Unexpected trailing SKDI data')
            cases[rid] = record
        elif kind == 'SKSD':
            if len(data) < 72: raise ValueError('Truncated Sickbay profile')
            tag, pos = pascal(data, 71)
            if len(data) < pos + 30: raise ValueError('Truncated Sickbay pattern')
            values = struct.unpack_from('<30H', data, 10)
            profiles[rid] = dict(selectors=list(data[:10]),
                gauges=[list(values[i:i + 5]) for i in range(0, 30, 5)],
                mode=data[70], tag=tag,
                pattern=[list(data[pos + i:pos + i + 5]) for i in range(0, 30, 5)])
            if any(data[pos + 30:]): raise ValueError('Unexpected trailing SKSD data')
    for profile in profiles.values():
        if profile['tag'].upper() in aliases:
            profile['diagnosticId'] = aliases[profile['tag'].upper()]
    layout = json.loads((ROOT / 'tools/startrek-sickbay-layout.json').read_text())
    return dict(diagnosticCases=cases, medicalProfiles=profiles, diagnosticAliases=aliases,
                monitorLayout=layout['styles'])


def attach_sickbay_art(out, manifest, resources):
    """Original opaque panel rectangles; tiny legends have yellow borders.

    Generic border-color keying erases the main PULSE/LUNGS letter strokes.
    Sickbay3 draws complete image rectangles/CopyPixels onto black, not keyed
    sprites. Preserve every source pixel and the selected original SICT colors.
    """
    for rid, variants in bitmap_data(resources).items():
        _, image, _ = max(variants, key=lambda item: (item[2], item[0].type))
        image.convert('RGBA').save(out / manifest['bitmaps'][str(rid)]['file'])


def animation_groups(resources, classes, bitmaps):
    """Keep the AINF header and each original RECT, including empty frames.

    Header word six is a flags field, not a palette resource ID. RECTs are
    literal source bounds (left, top, right, bottom); they are not character
    attachment offsets, and need not equal the decoded bitmap's padded size.
    """
    groups = {}
    for resource in resources:
        if classes.get(resource.type) != 'AINF': continue
        data = resource.data
        if len(data) < 14: raise ValueError('Truncated AINF header')
        version, x, y, w, h, count, flags = struct.unpack_from('<7H', data)
        if count >= 500 or 14 + count * 8 > len(data): raise ValueError('Invalid AINF frame count')
        rects = {str(resource.id + i): list(struct.unpack_from('<4h', data, 14 + i * 8)) for i in range(count)}
        groups[str(resource.id)] = dict(version=version, origin=[x, y], w=w, h=h,
            flags=flags, frameCount=count, frameRects=rects,
            frames=[str(resource.id + i) for i in range(count) if str(resource.id + i) in bitmaps])
    return groups


def export_fonts(resources, images, out, manifest, ids):
    """Decode original STFT glyph positions and their monochrome atlas."""
    manifest['fonts'] = {}
    for resource in resources:
        if resource.type != 32515 or resource.id not in images or resource.id not in ids: continue
        image = images[resource.id][0][1]
        ascent, descent, max_width = struct.unpack_from('<3H', resource.data)
        if ascent + descent != image.height - 2: raise ValueError('Unexpected bitmap font registration footer')
        offsets = list(struct.unpack_from('<94H', resource.data, 8))
        if offsets != sorted(offsets) or offsets[-1] >= image.width: raise ValueError('Invalid bitmap font offsets')
        key = 'font' + str(resource.id)
        # The last two source rows are registration marks at every glyph
        # start, not visible glyph strokes. STFT supplies ascent + descent.
        glyphs = image.crop((0, 0, image.width, ascent + descent))
        rgba = Image.new('RGBA', glyphs.size, 'white')
        rgba.putalpha(glyphs.convert('L').point(lambda value: 255-value))
        rgba.save(out / (key + '.png'))
        manifest['bitmaps'][key] = dict(file=key+'.png', w=rgba.width, h=rgba.height, monochrome=False)
        # XFont::Load copies the STFT header to object+0c; MeasureText at
        # AD_MOD34:05c3..05cd uses object+10 / 2 for nonprinting characters.
        manifest['fonts'][str(resource.id)] = dict(bitmap=key, offsets=offsets, first=33,
            ascent=ascent, descent=descent, sourceHeight=image.height, registrationRows=2,
            maxWidth=max_width, space=max_width//2)


def attach_final_console(out, manifest):
    """Retain the console artwork recovered by export_final_console.py."""
    provenance = json.loads(Path(__file__).with_name('startrek-final-console.json').read_text())
    image = out / provenance['file']
    if hashlib.sha256(image.read_bytes()).hexdigest() != provenance['sha256']:
        raise ValueError('Final Exam console differs from its recorded native extraction')
    manifest['bitmaps']['console'] = dict(file=provenance['file'], w=640, h=480, monochrome=False)
    for field, key in [('interactive', 'console-exam'), ('indicators', 'indicators'), ('intro', 'exam-intro'), ('gauge', 'exam-gauge')]:
        if field not in provenance: continue
        asset = provenance[field]
        if hashlib.sha256((out / asset['file']).read_bytes()).hexdigest() != asset['sha256']:
            raise ValueError('Final Exam ' + field + ' differs from its recorded native extraction')
        with Image.open(out / asset['file']) as image:
            manifest['bitmaps'][key] = dict(file=asset['file'], w=image.width, h=image.height, monochrome=False)
    manifest['console'] = provenance


def planet_metadata(resources, classes):
    """PLNT is five words, copied into the module object at offset 0x1f0.

    PLANETS segment 3 uses +0x1f4 as both dimensions of the globe's RECT,
    +0x1f8 to choose procedural/image paths, and +0x1f2 to load either TXTR
    or XImage group 2000. It replaces the TXTR seed with the first word.
    """
    result = {}
    for resource in resources:
        if classes.get(resource.type) != 'PLNT': continue
        if len(resource.data) < 10: raise ValueError('Truncated PLNT record')
        record, texture, size, reserved, procedural = struct.unpack_from('<5H', resource.data)
        result[resource.id] = dict(recordId=record, textureId=texture,
            renderSize=size, procedural=bool(procedural), textureSeed=record,
            staticBitmap=None if procedural else str(2000 + texture))
    return result


def export_metadata(source):
    """Refresh decoded record metadata without touching artwork or UI defaults."""
    _, font_resources = extract(source / 'ST_RESDB.DLL')
    font_images = bitmap_data(font_resources)
    for original, (slug, _) in MODULES.items():
        _, resources = extract(source / (original + '.AD'))
        classes = resource_classes(resources)
        path = ROOT / 'all/art/startrek' / slug / 'index.json'
        manifest = json.loads(path.read_text())
        manifest['groups'] = {
            **animation_groups(font_resources, resource_classes(font_resources), manifest['bitmaps']),
            **animation_groups(resources, classes, manifest['bitmaps'])}
        if original == 'SPACE': manifest['spaceSource'] = space_data(source, brain_stretch)
        if original == 'SPACE': attach_space_ships(source, path.parent, manifest)
        if original in ('SPACE', 'THOLIAN'): attach_enterprise33(source, path.parent, manifest)
        if original == 'THOLIAN':
            manifest['webSource'] = tholian_data(source)
            attach_tholian_ships(source, path.parent, manifest)
        if original == 'BRAINCEL':
            manifest['cellComposition'] = brain_composition_data(manifest['bitmaps'])
            manifest['cellController'] = brain_controller_data(resources)
            attach_brain_banks(path.parent, manifest)
        export_fonts(font_resources, font_images, path.parent, manifest,
            range(100, 106) if original in ('COMMS', 'FINAL') else
            (100, 101, 102, 105) if original == 'PANELS' else range(100, 103))
        if original == 'FINAL': attach_final_console(path.parent, manifest)
        if original == 'COMMS': attach_comms(source, manifest)
        if original == 'PANELS':
            attach_shuttle(source, path.parent, manifest)
            attach_clock(source, path.parent, manifest)
            attach_intercom(source, path.parent, manifest)
            attach_coolant(source, path.parent, manifest)
            attach_spocks_screen(source, path.parent, manifest)
            attach_engineering(source, path.parent, manifest)
            attach_panels_director(source, manifest)
            attach_m5(source, path.parent, manifest)
            attach_food(source, path.parent, manifest)
        if original in ('MISSION', 'SPOCK'): manifest['actorData'] = actor_data(source / (original+'.AD'))
        if original == 'SPOCK': manifest['spockSource'] = spock_source_data(source)
        if original == 'MISSION':
            manifest['missionSource'] = mission_view(source / 'MISSION.AD')
            attach_mission_banks(path.parent, manifest, brain_stretch)
            attach_kirk_art(path.parent, manifest, brain_stretch)
        if original == 'SCOTTYS': manifest['scottySource'] = scotty_data(source / 'SCOTTYS.AD', manifest)
        if original == 'FRONTIER': manifest['frontierProjection'] = frontier_projection_data(resources, classes)
        if original == 'HORTA': manifest['hortaController'] = horta_controller_data(resources)
        if original == 'TRIBBLE': manifest['tribblesSource'] = tribbles_data(source, resources)
        if original == 'SICKBAY':
            manifest.update(sickbay_data(resources, classes))
            attach_sickbay_art(path.parent, manifest, resources)
        if original == 'PLANETS':
            records = planet_metadata(resources, classes)
            for planet in manifest['planets']: planet.update(records[planet['id']])
            # Geographic maps are opaque rectangles, not keyed sprites.
            _, shared_resources = extract(source / 'ST_SVGA.DLL')
            maps = bitmap_data(shared_resources)
            for rid in (2000, 2001, 2002):
                max(maps[rid], key=lambda item: item[2])[1].convert('RGBA').save(path.parent / (str(rid) + '.png'))
        path.write_text(json.dumps(manifest, ensure_ascii=False, separators=(',', ':')) + '\n')
    print('16 Star Trek manifests refreshed with AINF bounds and Sickbay records')


def export(source):
    destination = ROOT / 'all/art/startrek'; destination.mkdir(parents=True, exist_ok=True)
    _, shared_resources = extract(source / 'ST_SVGA.DLL')
    _, masks_resources = extract(source / 'ST_MASKS.DLL')
    shared, masks = bitmap_data(shared_resources), bitmap_data(masks_resources)
    _, font_resources = extract(source / 'ST_RESDB.DLL')
    font_images = bitmap_data(font_resources)
    catalog, inventory = [], []
    for original, (slug, title) in MODULES.items():
        path = source / (original + '.AD'); _, resources = extract(path)
        classes = resource_classes(resources); local = bitmap_data(resources)
        out = destination / slug; out.mkdir(exist_ok=True)
        manifest = {'module': original, 'title': title, 'bitmaps': {}, 'groups': {}, 'strings': {}, 'texts': {}, 'planets': [], 'palettes': {}}
        for rid, variants in (shared | local).items():
            resource, image, depth = max(variants, key=lambda item: (item[2], item[0].type))
            rgba = image.convert('RGBA')
            own_masks = [item[1] for item in variants if item[2] == 1 and item[1].size == image.size] if depth > 1 else []
            mask = own_masks[0] if own_masks else masks.get(rid, [(None, None, None)])[0][1] if rid in shared and rid not in local else None
            if original == 'SICKBAY' and rid in local or original == 'PLANETS' and rid in (2000, 2001, 2002):
                pass  # Opaque Sickbay panel or geographic map, not a keyed sprite.
            elif mask and mask.size == rgba.size:
                rgba.putalpha(mask.convert('L').point(lambda value: 255 - value))
            elif depth > 1:
                # Classic artwork has a flat transparent palette index around its border.
                indices = image.convert('P'); pixels = list(indices.getdata()); w, h = image.size
                from collections import Counter
                edge = pixels[:w] + pixels[-w:] + pixels[::w] + pixels[w - 1::w]
                border = Counter(edge).most_common(1)[0][0]
                rgba.putalpha(Image.frombytes('L', image.size, bytes(0 if pixel == border else 255 for pixel in pixels)))
            file = str(rid) + '.png'; rgba.save(out / file)
            manifest['bitmaps'][str(rid)] = {'file': file, 'w': image.width, 'h': image.height, 'monochrome': depth == 1}
        for resource in resources:
            kind, data, rid = classes.get(resource.type), resource.data, str(resource.id)
            if resource.type == 2000: manifest['texts'][rid] = data.split(b'\0')[0].decode('cp1252', 'replace')
            elif kind == 'STRINGLIST':
                count = struct.unpack_from('<H', data)[0]
                if 0 < count < 1000: manifest['strings'][rid] = [item.decode('cp1252', 'replace') for item in data[2:].split(b'\0')[:count]]
            elif kind == 'PAL' and len(data) >= 4:
                count = struct.unpack_from('<H',data,2)[0]
                if 0 < count <= 256 and 4+count*4 <= len(data): manifest['palettes'][rid] = [list(data[4+i*4:7+i*4]) for i in range(count)]
        manifest['groups'] = {
            **animation_groups(font_resources, resource_classes(font_resources), manifest['bitmaps']),
            **animation_groups(resources, classes, manifest['bitmaps'])}
        if original == 'SPACE': manifest['spaceSource'] = space_data(source, brain_stretch)
        if original == 'SPACE': attach_space_ships(source, out, manifest)
        if original in ('SPACE', 'THOLIAN'): attach_enterprise33(source, out, manifest)
        if original == 'THOLIAN':
            manifest['webSource'] = tholian_data(source)
            attach_tholian_ships(source, out, manifest)
        if original == 'BRAINCEL':
            manifest['cellComposition'] = brain_composition_data(manifest['bitmaps'])
            manifest['cellController'] = brain_controller_data(resources)
            attach_brain_banks(out, manifest)
        export_fonts(font_resources, font_images, out, manifest,
            range(100, 106) if original in ('COMMS', 'FINAL') else
            (100, 101, 102, 105) if original == 'PANELS' else range(100, 103))
        if original == 'FINAL': attach_final_console(out, manifest)
        if original == 'COMMS': attach_comms(source, manifest)
        if original == 'PANELS':
            attach_shuttle(source, out, manifest)
            attach_clock(source, out, manifest)
            attach_intercom(source, out, manifest)
            attach_coolant(source, out, manifest)
            attach_spocks_screen(source, out, manifest)
            attach_engineering(source, out, manifest)
            attach_panels_director(source, manifest)
            attach_m5(source, out, manifest)
            attach_food(source, out, manifest)
        if original in ('MISSION', 'SPOCK'): manifest['actorData'] = actor_data(source / (original+'.AD'))
        if original == 'SPOCK': manifest['spockSource'] = spock_source_data(source)
        if original == 'MISSION':
            manifest['missionSource'] = mission_view(source / 'MISSION.AD')
            attach_mission_banks(out, manifest, brain_stretch)
            attach_kirk_art(out, manifest, brain_stretch)
        if original == 'SCOTTYS': manifest['scottySource'] = scotty_data(source / 'SCOTTYS.AD', manifest)
        if original == 'FRONTIER': manifest['frontierProjection'] = frontier_projection_data(resources, classes)
        if original == 'HORTA': manifest['hortaController'] = horta_controller_data(resources)
        if original == 'TRIBBLE': manifest['tribblesSource'] = tribbles_data(source, resources)
        if original == 'PLANETS':
            records = planet_metadata(resources, classes)
            texts = {r.id: r.data.split(b'\0')[0].decode('cp1252', 'replace') for r in resources if classes.get(r.type) == 'TEXT'}
            textures = {r.id: list(struct.unpack_from('<' + 'H' * 20, r.data)) for r in resources if classes.get(r.type) == 'TXTR'}
            for resource in resources:
                if classes.get(resource.type) != 'PLNT': continue
                palette, text, angle = struct.unpack_from('<3H', resource.data)
                attributes = manifest['strings'].get(str(resource.id), [])
                manifest['planets'].append({'id': resource.id, 'name': attributes[0] if attributes else '', 'attributes': attributes,
                    'description': texts.get(text, ''), 'angle': angle, 'palette': palette, 'texture': textures.get(resource.id, []),
                    **records[resource.id]})
        if original == 'SICKBAY': manifest.update(sickbay_data(resources, classes))
        (out / 'index.json').write_text(json.dumps(manifest, ensure_ascii=False, separators=(',', ':')) + '\n')
        fields = brain_control_fields(resources) if original == 'BRAINCEL' else horta_control_fields(resources) if original == 'HORTA' else controls(resources)
        if original == 'TRIBBLE': fields = tribbles_control_fields(resources, controls, manifest['tribblesSource'])
        def choice(name, label, values, default, editable=False): fields.append(dict(name=name,label=label,type='choice',values=values,default=default,editable=editable))
        if original == 'COMMS': choice('custom-message', 'Custom message', ['Live long and prosper.'], 'Live long and prosper.', True)
        if original == 'SOUNDER':
            choice('sounds', 'Sounds', ['Jim clip', 'Star Trek library'], 'Jim clip')
            choice('sound-directory', 'WAV folder (optional)', [''], '', True)
        if original in ['BRAINCEL','COMMS','FINAL','FRONTIER','HORTA','MISSION','PANELS','SICKBAY','SOUNDER','SPOCK','TRIBBLE']:
            fields.append(dict(name='sound',label='Sound effects',type='boolean',default='yes',values=[],editable=False))
        interaction = 'numlock' if original == 'FINAL' else 'toggle' if original == 'SPOCK' else 'action' if original in ['IONSTORM', 'PLANETS'] else ''
        uses_desktop = original in ['BRAINCEL','HORTA','SOUNDER','SPOCK','THOLIAN','TRIBBLE']
        ident = 'star-trek-' + slug
        page = f'''<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Star Trek: {title}</title><link rel="stylesheet" href="base.css"></head><body style="margin:0;overflow:hidden;background:#000"><after-dark-star-trek module="{slug}" art="art/startrek/{slug}" style="position:absolute;inset:0"></after-dark-star-trek><script src="ad.js"></script><script src="modules/startrek.js"></script></body></html>\n'''
        (ROOT / 'all' / (ident + '.html')).write_text(page)
        manifest['defaults'] = {field['name']:field['default'] for field in fields}
        (out / 'index.json').write_text(json.dumps(manifest, ensure_ascii=False, separators=(',', ':')) + '\n')
        catalog.append(dict(id=ident,name='Star Trek: ' + title,file='all/' + ident + '.html',edition=original + '.AD · Star Trek 1992',
                            kind='ripped',fields=fields,usesDesktop=uses_desktop,interaction=interaction))
        inventory.append(dict(id=ident,source=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),images=len(local),groups=len(manifest['groups']),fields=fields,description=manifest['texts'].get('30','')))
    (ROOT / 'desktop/extra-modules.json').write_text(json.dumps({'schemaVersion':1,'modules':catalog},ensure_ascii=False,indent=2)+'\n')
    (ROOT / 'docs/star-trek-inventory.json').write_text(json.dumps({'source':'1992 Star Trek Edition, two Windows floppies','modules':inventory},ensure_ascii=False,indent=2)+'\n')
    print(len(catalog),'Star Trek modules exported')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('source',type=Path)
    parser.add_argument('--metadata-only', action='store_true', help='Refresh decoded record metadata without artwork, pages or catalog changes')
    args = parser.parse_args()
    (export_metadata if args.metadata_only else export)(args.source)
