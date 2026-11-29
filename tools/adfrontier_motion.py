#!/usr/bin/env python3
"""Bounded original Frontier arithmetic: stars, frame lateness and Borland RNG.

Uses the same isolated memory/import guards as adfrontier_verify. Execution
stops before any drawing/timer API; this is an offline research tool only.
"""
import argparse
import json
from pathlib import Path
import struct

from adextract import extract
from adfrontier_verify import OriginalSampler, FRONTIER_HASH
from adstartrek import resource_classes
from adstartrek_texture import original_segments


def samples(source):
    from unicorn import UC_HOOK_CODE
    import unicorn.x86_const as r
    _, resources = extract(source / 'FRONTIER.AD')
    classes = resource_classes(resources)
    # The sampler's row table is independent of the code fragments below.
    import adfrontier
    quarter = json.loads(adfrontier.TABLES.read_text())
    engine = OriginalSampler(source, quarter, {res.id: res.data for res in resources if classes.get(res.type) == 'CIRC'})
    u = engine.u
    segments = original_segments(source / 'FRONTIER.AD')
    for index, base in ((6, 0x20000), (10, 0x30000)):
        data = bytearray(segments[index][0])
        for offset, (width, target) in segments[index][1].items():
            kind, module, value = target
            if width == 3 and kind == 0 and module == 1:
                struct.pack_into('<HH', data, offset, value, 0x1000)
            elif width == 2 and kind == 0 and module in (14, 15):
                struct.pack_into('<H', data, offset, 0x4500 if module == 14 else 0x4000)
            elif width == 3:
                struct.pack_into('<HH', data, offset, 0xdead, 0xf000)
        u.mem_write(base, bytes(data))

    def run(segment, start, stops, interior=False):
        hit = []
        def stop(cpu, address, _size, _data):
            if address in stops:
                hit.append(address)
                cpu.emu_stop()
        hook = u.hook_add(UC_HOOK_CODE, stop)
        try:
            for register, value in ((r.UC_X86_REG_DS, 0x4000), (r.UC_X86_REG_SS, 0x8000),
                    (r.UC_X86_REG_SP, 0xfd00 if interior else 0xff00),
                    (r.UC_X86_REG_BP, 0xfe00 if interior else 0),
                    (r.UC_X86_REG_CS, segment), (r.UC_X86_REG_IP, start)):
                u.reg_write(register, value)
            engine.done = False
            u.emu_start(segment * 16 + start, 0xfffff, count=100000, timeout=1000000)
            if not hit and not engine.done:
                raise RuntimeError('Original arithmetic exceeded instruction/time budget')
        finally:
            u.hook_del(hook)

    radial, lateness, random = [], [], []
    u.mem_write(0x403ec, struct.pack('<4h', 0, 0, 640, 480))
    u.mem_write(0x403fc, struct.pack('<2h', 320, 240))
    u.mem_write(0x45000, struct.pack('<I', 800))
    for dx in (-150, -77, 0, 100, 150):
        for dy in (-70, 0, 70):
            for z in (400, 800):
                for speed in (1, 3):
                    u.mem_write(0x70000, bytes(24))
                    u.mem_write(0x70000, struct.pack('<2h', 320 + dx, 240 + dy))
                    u.mem_write(0x70010, struct.pack('<4h', z, speed, dx, dy))
                    u.mem_write(0x8ff00, struct.pack('<4H', 0, 0xf000, 0, 0x7000))
                    run(0x2000, 0x298, (0x20332,))
                    x, y = struct.unpack('<2h', u.mem_read(0x70000, 4))
                    next_z, = struct.unpack('<h', u.mem_read(0x70010, 2))
                    if 0 <= x < 640 and 0 <= y < 480:
                        radial.append(dict(dx=dx, dy=dy, z=z, speed=speed, nextX=x, nextY=y, nextZ=next_z))
    for speed in (1, 2, 3):
        for delta in (49, 50, 51, 99, 100, 101, 149, 150, 151, 199, 200, 201):
            u.mem_write(0x70000, bytes(0x300))
            u.mem_write(0x701fe, struct.pack('<4H', 1000, 0, speed, 9))
            u.mem_write(0x8fe06, struct.pack('<2H', 0, 0x7000))
            u.mem_write(0x8fdf4, struct.pack('<2H', 1000 + delta, 0))
            run(0x3000, 0x8ec, (0x30975, 0x309b4), True)
            _, _, next_speed, counter = struct.unpack('<4H', u.mem_read(0x701fe, 8))
            lateness.append(dict(speed=speed, milliseconds=delta, initialCounter=9,
                                 nextSpeed=next_speed, nextCounter=counter))
    u.mem_write(0x40354, struct.pack('<I', 1))
    for _ in range(32):
        u.mem_write(0x8ff00, struct.pack('<2H', 0, 0xf000))
        run(0x1000, 0x3fb, ())
        random.append(u.reg_read(r.UC_X86_REG_AX))
    return dict(sourceSha256=FRONTIER_HASH, radial=radial, lateness=lateness,
                randomSeed=1, random=random,
                code=dict(radial='7:0298-0332', lateness='11:08ec-0975', random='1:03fb-0420'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    encoded = json.dumps(samples(args.source), indent=2) + '\n'
    if args.output:
        args.output.write_text(encoded)
    else:
        print(encoded, end='')
