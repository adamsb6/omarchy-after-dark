#!/usr/bin/env python3
"""Verify Horta cave plans against bounded original Windows integer code.

Optional research dependency: Unicorn. Executes only hash-checked HORTA7 cave
layout and compiler arithmetic, in private1MiB memory. Drawing/rectangle helpers
expose no host API; unknown imports, interrupts and escaped code fail. The six
post-cave egg Sprite bounds are fixed16x10 placeholders: their positions are not
qualified, but their PRNG consumption and resulting cave walking path are.
No original code runs in the application or asset importer.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from adstartrek_texture import original_segments, SOURCE_HASHES

def original_names(path):
    data = path.read_bytes()
    ne = struct.unpack_from('<I', data, 60)[0]
    tables = [ne + struct.unpack_from('<H', data, ne + 38)[0], struct.unpack_from('<I', data, ne + 44)[0]]
    names = {}
    for offset in tables:
        while data[offset]:
            length = data[offset]
            name = data[offset + 1:offset + 1 + length].decode('cp1252')
            ordinal = struct.unpack_from('<H', data, offset + 1 + length)[0]
            names[ordinal] = name
            offset += length + 3
    return names

def build_oracle(source, width=640, height=480):
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_CODE, UC_HOOK_INTR
    import unicorn.x86_const as r
    if hashlib.sha256((source / 'AD_MOD.DLL').read_bytes()).hexdigest() != SOURCE_HASHES['AD_MOD.DLL']:
        raise ValueError('Original Horta qualification needs the supplied AD_MOD.DLL')
    if not 200 <= width <= 0x1000 or not 200 <= height <= 2160:
        raise ValueError('Viewport outside bounded original qualification limits')
    names = original_names(source / 'AD_MOD.DLL')
    SOURCE_HASHES['HORTA.AD'] = 'f30e779b6eec06c14dbadfcb73e7d0dbc9b220ab6280de5fa6de54af111abbeb'
    segments = original_segments(source / 'HORTA.AD')
    u = Uc(UC_ARCH_X86, UC_MODE_16)
    u.mem_map(0, 0x100000)
    callbacks = {}
    log = []
    finished = False
    actor_testing = False
    hatch_success = False
    now = 1000
    nextcb = 0xf0100
    # Canonical private-memory far pointers: low16offset and paragraph segment.
    ptr = lambda a: struct.pack('<HH', a & 0xffff, a - (a & 0xffff) >> 4)

    def argword(n):
        return struct.unpack('<H', u.mem_read(0x80000 + u.reg_read(r.UC_X86_REG_SP) + 4 + n * 2, 2))[0]

    def argptr(n):
        return argword(n) + argword(n + 1) * 16

    def rect(p):
        return list(struct.unpack('<4h', u.mem_read(p, 8)))

    def putrect(p, v):
        u.mem_write(p, struct.pack('<4h', *v))

    def cb(name, fn):
        nonlocal nextcb
        a = nextcb
        nextcb += 1
        callbacks[a] = (name, fn)
        u.mem_write(a, b'\xcb')
        return ptr(a)

    def offset():
        p = argptr(0)
        v = rect(p)
        x, y = (argword(2), argword(3))
        x = x - 0x10000 if x > 0x7fff else x
        y = y - 0x10000 if y > 0x7fff else y
        putrect(p, [v[0] + x, v[1] + y, v[2] + x, v[3] + y])
        return 0

    def inset():
        p = argptr(0)
        v = rect(p)
        x, y = (argword(2), argword(3))
        x = x - 0x10000 if x > 0x7fff else x
        y = y - 0x10000 if y > 0x7fff else y
        putrect(p, [v[0] + x, v[1] + y, v[2] - x, v[3] - y])
        return 0

    def zero():
        p = argptr(0)
        v = rect(p)
        putrect(p, [0, 0, v[2] - v[0], v[3] - v[1]])
        return 0

    def getbounds():
        frame = argword(4)
        shape = argptr(0)
        if shape in (0x7f000, 0x7f100):
            bounds = [0, frame * 13, (11, 11, 18)[frame], frame * 13 + (11, 12, 13)[frame]]
        elif shape == 0x7f200:
            bounds = [0, frame * 11, 22, (frame + 1) * 11]
        elif shape in (0x7d000, 0x7d100):
            bounds = [0, 0, 30, 30] if frame == 0 else [0, 30, 43, 64]
        elif shape in (0x7d200, 0x7d300):
            bounds = [0, frame * 24, (50, 46, 48)[frame], (frame + 1) * 24]
        else:
            bounds = [0, 0, 16, 10] if frame == 0 else [0, 10, 12, 18]
        putrect(argptr(2), bounds)
        return 0

    def canvas():
        address = argptr(0)
        low = address & 0xffff
        return low | address - low >> 4 << 16

    def draw():
        image = argptr(2)
        log.append(dict(id=struct.unpack('<H', u.mem_read(image + 4, 2))[0], rect=rect(argptr(4))))
        return 0

    def spritebounds():
        putrect(argptr(2), [0, 0, 16, 10])
        return 0

    def copymask():
        src = rect(argptr(6))
        if argptr(2) == 0x7e000:
            log.append(dict(egg=rect(argptr(10))))
            return 0
        log.append(dict(id=1660 + int(src[1] == 10), flip=argptr(2) == 0x7b100, rect=rect(argptr(10))))
        return 0
    def strip_copy():
        log.append(dict(source=rect(argptr(4)), destination=rect(argptr(6))))
        return 0
    def sprite_rect():
        putrect(argptr(2), rect(argptr(0) + 0x28))
        return 0
    def move_sprite():
        putrect(argptr(0) + 0x28, rect(argptr(2)))
        putrect(argptr(0) + 0x30, rect(argptr(2)))
        return 0
    def move_sprite_delta():
        delta = [(argword(i) + 32768) % 65536 - 32768 for i in (2, 3)]
        value = [v + delta[i % 2] for i, v in enumerate(rect(argptr(0) + 0x28))]
        putrect(argptr(0) + 0x28, value)
        putrect(argptr(0) + 0x30, value)
        return 0
    def set_image_rect():
        putrect(argptr(0) + 0x14, rect(argptr(2)))
        return 0
    def set_mask_rect():
        putrect(argptr(0) + 0x20, rect(argptr(2)))
        return 0
    helpers = {'@Sprite@0GetImageRect$qn5XRect': cb('SpriteBounds', spritebounds), '_InsetXRect': cb('InsetXRect', inset), '_OffsetXRect': cb('OffsetXRect', offset), '_ZeroBaseXRect': cb('ZeroBaseXRect', zero), '@XCanvas@0CopyPixelsMask$qn7XCanvast1nx5XRectt3t3': cb('Mask', copymask), '@XCanvas@0CopyPixels$qn7XCanvasnx5XRectt2': cb('StripCopy', strip_copy)}
    for name, fn in {
        '@XTimer@0GetMilliseconds$qv': lambda: now,
        '@Sprite@0GetSpriteRect$qn5XRect': sprite_rect,
        '@Sprite@0MoveSprite$qss': move_sprite_delta,
        '@Sprite@0SetImage$qn7XCanvas': lambda: 0,
        '@Sprite@0SetMask$qn7XCanvas': lambda: 0,
        '@Sprite@0SetImageRect$qn5XRect': set_image_rect,
        '@Sprite@0SetMaskRect$qn5XRect': set_mask_rect,
        '@XCanvas@0GetDepth$qv': lambda: 8,
        '_SetXRect': lambda: (putrect(argptr(0), [(argword(i) + 32768) % 65536 - 32768 for i in range(2, 6)]) or 0),
    }.items():
        helpers[name] = cb(name, fn)
    allowed_code = []
    for index, base in [(0, 0x10000), (6, 0x20000), (2, 0x30000), (7, 0xb0000), (5, 0xc0000)]:
        data = bytearray(segments[index][0])
        allowed_code.append((base, base + len(data)))
        for at, (reloc_width, target) in segments[index][1].items():
            kind, module, value = target
            if reloc_width == 2 and kind == 0:
                struct.pack_into('<H', data, at, {12: 0x4000, 15: 0x5000, 13: 0x6000, 16: 0x6800}.get(module, 0x4000))
            elif reloc_width == 2 and kind == 1 and module == 2 and value == 91:
                struct.pack_into('<H', data, at, 0x7a00)
            elif reloc_width == 3:
                if kind == 0 and module == 1:
                    replacement = struct.pack('<HH', value, 0x1000)
                elif kind == 0 and module == 7:
                    replacement = struct.pack('<HH', value, 0x2000)
                elif kind == 0 and module == 3:
                    replacement = struct.pack('<HH', value, 0x3000)
                elif kind == 0 and module == 6:
                    replacement = struct.pack('<HH', value, 0xc000)
                elif kind == 0 and module == 4 and (value == 2437):
                    replacement = cb('ShapeBounds', getbounds)
                elif kind == 0 and module == 4 and (value == 2417):
                    replacement = cb('ShapeCanvas', canvas)
                elif kind == 0 and module == 8 and value == 2387:
                    replacement = cb('Hatch', lambda: (log.append(dict(hatch=[argword(i) for i in range(3)])) or int(hatch_success)))
                elif kind == 0 and module == 5 and value in (32, 133):
                    replacement = cb('PrivateSpriteHideOrPosition', lambda: 0)
                else:
                    replacement = helpers.get(names.get(value)) if kind == 1 and module == 2 else None
                data[at:at + 4] = replacement or ptr(0xfdead)
        u.mem_write(base, bytes(data))
    u.mem_write(0x70000, ptr(0x72000))
    u.mem_write(0x72090, cb('DrawImage', draw))
    u.mem_write(0x402fe, ptr(0x70000))
    u.mem_write(0x402f0, struct.pack('<4h', 0, 0, width, height))
    for slot, id, w, h in [(36, 1670, 24, 64), (44, 1671, 64, 65), (48, 1672, 19, 65), (40, 1673, 17, 64), (52, 1674, 48, 43), (24, 1676, 194, 150)]:
        address = 0x74000 + id * 8
        u.mem_write(address + 4, struct.pack('<H', id))
        u.mem_write(0x50000 + slot, ptr(address))
    for off, w, h in [(56, 24, 64), (72, 64, 65), (80, 19, 65), (64, 17, 64), (88, 48, 43), (28, 194, 150)]:
        putrect(0x50000 + off, [0, 0, w, h])
    u.mem_write(0x50060, ptr(0x7b000))
    u.mem_write(0x50064, ptr(0x7b100))
    u.mem_write(0x50068, ptr(0x7b200))
    u.mem_write(0x5006c, ptr(0x7b300))
    u.mem_write(0x79004, cb('SpritePosition', lambda: 0))
    for i in range(6):
        u.mem_write(0x50088 + 4 * i, ptr(0x76000 + i * 256))
        u.mem_write(0x76000 + i * 256, ptr(0x79000))

    def hook(cpu, a, size, data):
        nonlocal finished
        if actor_testing and a == 0x314ed:
            # The supplied path has already been selected. Do not claim to
            # qualify the chooser or base Sprite visibility side effects.
            cpu.reg_write(r.UC_X86_REG_IP, 0x158f)
        elif a in (0xf0000, 0x20ea4, 0x30c3b, 0x30ea6):
            finished = True
            cpu.emu_stop()
        elif a in callbacks:
            name, fn = callbacks[a]
            v = fn()
            u.reg_write(r.UC_X86_REG_AX, v & 0xffff)
            u.reg_write(r.UC_X86_REG_DX, v >> 16)
        elif not any(start <= a < end for start, end in allowed_code):
            raise RuntimeError('ForbiddenPC ' + hex(a))
    u.hook_add(UC_HOOK_CODE, hook)
    u.hook_add(UC_HOOK_INTR, lambda cpu, n, d: (_ for _ in []).throw(RuntimeError('interrupt ' + str(n))))

    def initial(seed=1, index=0):
        nonlocal finished
        finished = False
        log.clear()
        u.mem_write(0x402d6, struct.pack('<I', seed))
        u.mem_write(0x402f8, struct.pack('<2h', width, height))
        u.mem_write(0x50000, struct.pack('<h', 2))
        u.mem_write(0x60000, struct.pack('<3h', 50, 0, 24))
        u.mem_write(0x71008, ptr(0x90000))
        u.mem_write(0x5000e, ptr(0x78000))
        u.mem_write(0x78000, ptr(0x71000))
        u.mem_write(0x8ff00, struct.pack('<2H', 0, 0xf000) + ptr(0x71000) + struct.pack('<h', index))
        for reg, v in [(r.UC_X86_REG_DS, 0x4000), (r.UC_X86_REG_SS, 0x8000), (r.UC_X86_REG_SP, 0xff00), (r.UC_X86_REG_BP, 0), (r.UC_X86_REG_CS, 0x2000), (r.UC_X86_REG_IP, 2752)]:
            u.reg_write(reg, v)
        u.emu_start(0x20ac0, 0xfffff, count=500000, timeout=2000000)
        if not finished:
            raise RuntimeError('Original Horta exceeded instruction/time budget')
        count = struct.unpack('<H', u.mem_read(0x7100c, 2))[0]
        return dict(commands=[x for x in log if 'id' in x], path=[list(struct.unpack('<2h', u.mem_read(0x90000 + n * 4, 4))) for n in range(count)], randomState=struct.unpack('<I', u.mem_read(0x402d6, 4))[0])
    def candidate(seed=1):
        """First generated path, stopping before7:1b05 collision rejection."""
        nonlocal finished
        finished = False
        log.clear()
        u.mem_write(0x402d6, struct.pack('<I', seed))
        u.mem_write(0x402f8, struct.pack('<2h', width, height))
        u.mem_write(0x50000, struct.pack('<3h', 2, 0, max(40, min(150, width // 4))))
        u.mem_write(0x60000, struct.pack('<3h', 50, 0, 24))
        u.mem_write(0x71008, ptr(0x90000))
        u.mem_write(0x8ff00, struct.pack('<2H', 0, 0xf000) + ptr(0x71000) + struct.pack('<2h', 2, 5))
        for reg, v in [(r.UC_X86_REG_DS, 0x4000), (r.UC_X86_REG_SS, 0x8000),
                       (r.UC_X86_REG_SP, 0xff00), (r.UC_X86_REG_BP, 0),
                       (r.UC_X86_REG_CS, 0x2000), (r.UC_X86_REG_IP, 0xac0)]:
            u.reg_write(reg, v)
        u.emu_start(0x20ac0, 0xfffff, count=500000, timeout=2000000)
        if not finished:
            raise RuntimeError('Original Horta candidate exceeded instruction/time budget')
        count = struct.unpack('<H', u.mem_read(0x7100c, 2))[0]
        return dict(path=[list(struct.unpack('<2h', u.mem_read(0x90000 + n * 4, 4))) for n in range(count)],
                    randomState=struct.unpack('<I', u.mem_read(0x402d6, 4))[0])

    initial.candidate = candidate
    def choose(paths, seed=1, previous=-1, redshirts=(), clear=True):
        """Actual3:03ff,7:19ba and6:155a/164b chooser/clearance code.

        Supplied paths and ten redshirt records are bounded memory inputs.
        Image bounds and timer are named services, not native raster proof.
        Unavailable slots have type2 and no path. Keep failed-call mutations.
        """
        nonlocal finished
        if not 1 <= len(paths) <= 22 or len(redshirts) > 10:
            raise ValueError('Chooser slot count outside original bounds')
        finished = False
        log.clear()
        u.mem_write(0x402d6, struct.pack('<I', seed))
        u.mem_write(0x40000, struct.pack('<H', int(clear)))
        putrect(0x402f0, [0, 0, width, height])
        u.mem_write(0x50006, struct.pack('<H', len(paths)))
        u.mem_write(0x5000e, ptr(0x78000))
        for index, spec in enumerate(paths):
            record, buffer = 0x71000 + index * 0x100, 0x90000 + index * 0x1000
            points = spec.get('path', [[0, 0]])
            if not 1 <= len(points) <= 1024:
                raise ValueError('Chooser path exceeds private range')
            u.mem_write(record, bytes(0x30))
            u.mem_write(record + 8, ptr(buffer))
            u.mem_write(record + 12, struct.pack('<7h', len(points), spec.get('type', 0),
                        spec.get('visits', 0), spec.get('active', 0), 0, 0, 0))
            u.mem_write(buffer, b''.join(struct.pack('<2h', *point) for point in points))
            u.mem_write(0x78000 + index * 4, ptr(record))
        # AD_MOD's imported global holds a module object with ten pointers at+6.
        u.mem_write(0x7a000, ptr(0x7a100))
        for index in range(10):
            record = 0x7b000 + index * 0x100
            spec = redshirts[index] if index < len(redshirts) else dict(path=-1, state=0)
            u.mem_write(record, bytes(0x80))
            for off, key in [(0x62, 'reverse'), (0x66, 'path'), (0x68, 'cursor'), (0x6a, 'state')]:
                u.mem_write(record + off, struct.pack('<h', spec.get(key, 0)))
            u.mem_write(0x7a106 + index * 4, ptr(record))
        u.mem_write(0x73000, bytes(0xa4))
        putrect(0x7e000, [0, 0, 0, 0])
        u.mem_write(0x7309e, struct.pack('<h', previous))
        u.mem_write(0x60016, ptr(0x7d000))
        u.mem_write(0x8ff00, struct.pack('<2H', 0, 0xf000) + ptr(0x73000) + ptr(0x7e000))
        for reg, value in [(r.UC_X86_REG_DS, 0x4000), (r.UC_X86_REG_SS, 0x8000),
                           (r.UC_X86_REG_SP, 0xff00), (r.UC_X86_REG_BP, 0),
                           (r.UC_X86_REG_CS, 0x3000), (r.UC_X86_REG_IP, 0x3ff)]:
            u.reg_write(reg, value)
        u.emu_start(0x303ff, 0xfffff, count=500000, timeout=2000000)
        if not finished:
            raise RuntimeError('Original Horta chooser exceeded instruction/time budget')
        word = lambda address: struct.unpack('<h', u.mem_read(address, 2))[0]
        return dict(success=bool(u.reg_read(r.UC_X86_REG_AX)), selected=word(0x7309c),
                    previous=word(0x7309e), reverse=word(0x7306a), interval=word(0x73066),
                    digging=word(0x73074), rect=rect(0x7e000),
                    paths=[dict(active=word(0x71012 + i * 0x100), cursor=word(0x71016 + i * 0x100),
                                reverse=word(0x71018 + i * 0x100)) for i in range(len(paths))],
                    randomState=struct.unpack('<I', u.mem_read(0x402d6, 4))[0])
    initial.choose = choose
    def collision(path, others=(), opening_rects=()):
        """Original7:1b05 predicates, using supplied private path records."""
        nonlocal finished
        finished = False
        paths = [*others, path]
        if len(paths) > 21 or len(opening_rects) > min(2, len(others)):
            raise ValueError('Too many private original path records')
        u.mem_write(0x50000, struct.pack('<4h', len(opening_rects), 0, 150, len(paths)))
        u.mem_write(0x5000e, ptr(0x78000))
        u.mem_write(0x60000, struct.pack('<3h', 50, 0, 24))
        for index, points in enumerate(paths):
            if not 1 <= len(points) <= 4096:
                raise ValueError('Path outside private bounds')
            record, buffer = 0x71000 + index * 0x100, 0x90000 + index * 0x4000
            u.mem_write(record, bytes(0x30))
            u.mem_write(record + 8, ptr(buffer))
            u.mem_write(record + 12, struct.pack('<2h', len(points), 1 if index < len(opening_rects) else 0))
            u.mem_write(buffer, b''.join(struct.pack('<2h', *point) for point in points))
            if index < len(opening_rects):
                putrect(record + 0x1a, opening_rects[index])
            u.mem_write(0x78000 + index * 4, ptr(record))
        u.mem_write(0x8ff00, struct.pack('<2H', 0, 0xf000) + ptr(record) + struct.pack('<h', len(others)))
        for reg, v in [(r.UC_X86_REG_DS, 0x4000), (r.UC_X86_REG_SS, 0x8000),
                       (r.UC_X86_REG_SP, 0xff00), (r.UC_X86_REG_BP, 0),
                       (r.UC_X86_REG_CS, 0x2000), (r.UC_X86_REG_IP, 0x1b05)]:
            u.reg_write(reg, v)
        u.emu_start(0x21b05, 0xfffff, count=4000000, timeout=2000000)
        if not finished:
            raise RuntimeError('Original Horta collision exceeded instruction/time budget')
        return bool(u.reg_read(r.UC_X86_REG_AX))

    initial.collision = collision
    def strips(path, cursor, reverse=False):
        """Original3:0a89..0c3b progressive4pixel tube-strip copies."""
        nonlocal finished
        finished = False
        log.clear()
        if not 1 <= len(path) <= 4096 or not 0 <= cursor < len(path):
            raise ValueError('Tube strip sample outside private bounds')
        u.mem_write(0x71008, ptr(0x90000))
        u.mem_write(0x7100c, struct.pack('<H', len(path)))
        u.mem_write(0x71016, struct.pack('<H', cursor))
        u.mem_write(0x7306a, struct.pack('<H', int(reverse)))
        u.mem_write(0x90000, b''.join(struct.pack('<2h', *point) for point in path))
        u.mem_write(0x60036, ptr(0x7c000))
        putrect(0x6003a, [0, 0, 4, 34])
        u.mem_write(0x8fdfc, ptr(0x71000))
        u.mem_write(0x8fe06, ptr(0x73000) + ptr(0x70000))
        for reg, value in [(r.UC_X86_REG_DS, 0x4000), (r.UC_X86_REG_SS, 0x8000),
                           (r.UC_X86_REG_SP, 0xfda0), (r.UC_X86_REG_BP, 0xfe00),
                           (r.UC_X86_REG_CS, 0x3000), (r.UC_X86_REG_IP, 0xa89)]:
            u.reg_write(reg, value)
        u.emu_start(0x30a89, 0xfffff, count=100000, timeout=1000000)
        if not finished:
            raise RuntimeError('Original Horta strips exceeded instruction/time budget')
        return list(log)

    initial.strips = strips
    def transition(path, phase, reverse=False, digging=False):
        """Six original entry/exit rect states after a path was selected."""
        nonlocal finished, actor_testing
        if phase not in (0, 1) or not 32 <= len(path) <= 4096:
            raise ValueError('Transition outside bounded original state')
        actor_testing = True
        u.mem_write(0x73000, bytes(0xa4))
        u.mem_write(0x73000, ptr(0x79000))
        u.mem_write(0x79004, cb('MoveSprite', move_sprite))
        u.mem_write(0x71000, bytes(0x30))
        u.mem_write(0x71008, ptr(0x90000))
        u.mem_write(0x7100c, struct.pack('<H', len(path)))
        u.mem_write(0x90000, b''.join(struct.pack('<2h', *point) for point in path))
        u.mem_write(0x5000e, ptr(0x78000))
        u.mem_write(0x78000, ptr(0x71000))
        u.mem_write(0x60000, struct.pack('<H', 50))
        for off, address in [(0x16, 0x7d000), (0x1a, 0x7d100), (0x1e, 0x7d000), (0x22, 0x7d100),
                             (6, 0x7d200), (10, 0x7d300), (14, 0x7d200), (18, 0x7d300)]:
            u.mem_write(0x60000 + off, ptr(address))
        u.mem_write(0x73066, struct.pack('<H', 100))
        u.mem_write(0x7306a, struct.pack('<H', int(reverse)))
        u.mem_write(0x73070, struct.pack('<H', phase))
        u.mem_write(0x73074, struct.pack('<H', int(digging)))
        oriented = list(reversed(path)) if reverse else path
        u.mem_write(0x73078, struct.pack('<2h', oriented[0][0], oriented[-1][0]))
        # Exit follows a complete walk; its first step reinitializes all the
        # transition rects which are read afterward.
        results = []
        try:
            if phase == 1:
                u.mem_write(0x71016, struct.pack('<H', (len(path) - 1) // 4 * 4))
                u.mem_write(0x8ff00, struct.pack('<2H', 0, 0xf000) + ptr(0x73000))
                for reg, value in [(r.UC_X86_REG_DS, 0x4000), (r.UC_X86_REG_SS, 0x8000),
                                   (r.UC_X86_REG_SP, 0xff00), (r.UC_X86_REG_BP, 0),
                                   (r.UC_X86_REG_CS, 0x3000), (r.UC_X86_REG_IP, 0x1ae9)]:
                    u.reg_write(reg, value)
                finished = False
                u.emu_start(0x31ae9, 0xfffff, count=100000, timeout=1000000)
                if not finished:
                    raise RuntimeError('Original Horta final walk exceeded budget')
                u.mem_write(0x73072, bytes(2))
            for tick in range(6):
                finished = False
                u.mem_write(0x8ff00, struct.pack('<2H', 0, 0xf000) + ptr(0x73000))
                for reg, value in [(r.UC_X86_REG_DS, 0x4000), (r.UC_X86_REG_SS, 0x8000),
                                   (r.UC_X86_REG_SP, 0xff00), (r.UC_X86_REG_BP, 0),
                                   (r.UC_X86_REG_CS, 0x3000), (r.UC_X86_REG_IP, 0x14d9 if phase == 0 else 0xfa6)]:
                    u.reg_write(reg, value)
                u.emu_start(0x314d9 if phase == 0 else 0x30fa6, 0xfffff, count=100000, timeout=1000000)
                if not finished:
                    raise RuntimeError('Original Horta transition exceeded budget')
                results.append(dict(phase=struct.unpack('<H', u.mem_read(0x73070, 2))[0],
                                    frame=struct.unpack('<H', u.mem_read(0x73072, 2))[0],
                                    cursor=struct.unpack('<H', u.mem_read(0x71016, 2))[0],
                                    cap=rect(0x7308c), hole=rect(0x73084), body=rect(0x73094),
                                    flags=list(struct.unpack('<3H', u.mem_read(0x7307e, 6))),
                                    image=rect(0x73014), sprite=rect(0x73028)))
                u.mem_write(0x7307e, bytes(6))
            return results
        finally:
            actor_testing = False
    initial.transition = transition
    def fertility(path, seed=1, cursor=64, visits=1, opening=False, reverse=False,
                  planned=0, period=148, success=False):
        """Original3:0cf9 egg decision/placement, with a bounded baby-slot mock."""
        nonlocal finished, hatch_success
        if not 1 <= len(path) <= 4096 or not 0 <= cursor <= len(path) + 4:
            raise ValueError('Fertility path/cursor outside private bounds')
        if not 0 <= planned <= 5 or not 0 <= period <= 301 or not 0 <= visits <= 1000:
            raise ValueError('Fertility state outside original bounds')
        finished = False
        hatch_success = bool(success)
        log.clear()
        u.mem_write(0x402d6, struct.pack('<I', seed))
        u.mem_write(0x73000, bytes(0xa4))
        u.mem_write(0x71000, bytes(0x30))
        u.mem_write(0x7306a, struct.pack('<H', int(reverse)))
        u.mem_write(0x730a0, struct.pack('<H', planned))
        u.mem_write(0x71008, ptr(0x90000))
        u.mem_write(0x7100c, struct.pack('<6H', len(path), int(opening), visits, 0, 0, cursor))
        u.mem_write(0x90000, b''.join(struct.pack('<2h', *point) for point in path))
        u.mem_write(0x6802a, struct.pack('<2H', 5, period))
        u.mem_write(0x60000, struct.pack('<H', 50))
        putrect(0x6002e, [0, 0, 11, 11])
        u.mem_write(0x60026, ptr(0x7e000))
        u.mem_write(0x6002a, ptr(0x7e100))
        u.mem_write(0x8fdfc, ptr(0x71000))
        u.mem_write(0x8fe06, ptr(0x73000) + ptr(0x70000))
        for reg, value in [(r.UC_X86_REG_DS, 0x4000), (r.UC_X86_REG_SS, 0x8000),
                           (r.UC_X86_REG_SP, 0xfda0), (r.UC_X86_REG_BP, 0xfe00),
                           (r.UC_X86_REG_CS, 0x3000), (r.UC_X86_REG_IP, 0xcf9)]:
            u.reg_write(reg, value)
        u.emu_start(0x30cf9, 0xfffff, count=100000, timeout=1000000)
        if not finished:
            raise RuntimeError('Original Horta fertility exceeded budget')
        return dict(commands=list(log), planned=struct.unpack('<H', u.mem_read(0x730a0, 2))[0],
                    randomState=struct.unpack('<I', u.mem_read(0x402d6, 4))[0])
    initial.fertility = fertility

    def baby(path, seed=1, cursor=100, reverse=False, ticks=30):
        """Original8:09c5 initialization and8:05ac updates after each deadline.

        Shape dimensions are the unchanged supplied bitmap dimensions. Source
        atlas row positions are private placeholders; only destination/state
        arithmetic, delay and RNG consumption are returned as qualifications.
        """
        nonlocal finished, now
        if not 1 <= len(path) <= 4096 or not 0 <= cursor < len(path) or not 1 <= ticks <= 512:
            raise ValueError('Baby sample outside private bounds')
        now = 1000
        u.mem_write(0x402d6, struct.pack('<I', seed))
        u.mem_write(0x73000, bytes(0xa4))
        u.mem_write(0x73000, ptr(0x79000))
        u.mem_write(0x79004, cb('MoveSprite', move_sprite))
        u.mem_write(0x71000, bytes(0x30))
        u.mem_write(0x71008, ptr(0x90000))
        u.mem_write(0x7100c, struct.pack('<H', len(path)))
        u.mem_write(0x90000, b''.join(struct.pack('<2h', *point) for point in path))
        u.mem_write(0x5000e, ptr(0x78000))
        u.mem_write(0x78000, ptr(0x71000))
        for offset, address in [(0, 0x7f000), (4, 0x7f100), (8, 0x7f000), (12, 0x7f100), (16, 0x7f200), (20, 0x7f200)]:
            u.mem_write(0x68000 + offset, ptr(address))
        u.mem_write(0x68022, struct.pack('<2I', 20000, 15000))
        putrect(0x6002e, [0, 0, 11, 11])
        u.mem_write(0x60026, ptr(0x7e000))
        u.mem_write(0x6002a, ptr(0x7e100))
        def execute(ip, arguments=b''):
            nonlocal finished
            finished = False
            u.mem_write(0x8ff00, struct.pack('<2H', 0, 0xf000) + ptr(0x73000) + arguments)
            for reg, value in [(r.UC_X86_REG_DS, 0x4000), (r.UC_X86_REG_SS, 0x8000),
                               (r.UC_X86_REG_SP, 0xff00), (r.UC_X86_REG_BP, 0),
                               (r.UC_X86_REG_CS, 0xb000), (r.UC_X86_REG_IP, ip)]:
                u.reg_write(reg, value)
            u.emu_start(0xb0000 + ip, 0xfffff, count=100000, timeout=1000000)
            if not finished:
                raise RuntimeError('Original Horta baby exceeded budget')
        execute(0x9c5, struct.pack('<3H', 0, cursor, int(reverse)))
        initial_deadline = struct.unpack('<I', u.mem_read(0x73062, 4))[0]
        states = []
        for _ in range(ticks):
            now = struct.unpack('<I', u.mem_read(0x73062, 4))[0]
            execute(0x5ac)
            states.append(dict(phase=struct.unpack('<H', u.mem_read(0x73066, 2))[0],
                               frame=struct.unpack('<H', u.mem_read(0x73068, 2))[0],
                               cursor=struct.unpack('<H', u.mem_read(0x73070, 2))[0],
                               rect=rect(0x73028)))
        now = 1000
        return dict(initialDelay=initial_deadline - 1000,
                    randomState=struct.unpack('<I', u.mem_read(0x402d6, 4))[0], states=states)
    initial.baby = baby
    return initial

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--index', type=int, choices=(0, 1), default=0)
    args = parser.parse_args()
    print(json.dumps(build_oracle(args.source)(args.seed, args.index), indent=2))
