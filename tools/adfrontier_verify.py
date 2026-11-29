#!/usr/bin/env python3
"""Verify Frontier's translated UVs with bounded original pixel samplers.

Research dependency: Unicorn, plus the normal importer dependencies. Only the
hash-verified integer pixel routines and compiler arithmetic run, in private
1MiB memory. Known canvas/handle callbacks expose synthetic in-memory surfaces;
all other imports and interrupts fail. No host OS, guest, audio or network API
is exposed. The application never loads this tool or original executable code.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from adextract import extract
from adfrontier import projection_data, TABLES
from adstartrek import resource_classes
from adstartrek_texture import original_segments, SOURCE_HASHES, GlobeProjectionEmulator

FRONTIER_HASH = '0f73ec0fedfd072212593624be594071b6816a459dee6e2bd580f7aa292c7663'


class OriginalSampler:
    def __init__(self, source, quarter, circles):
        from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_CODE, UC_HOOK_INTR
        self.r = __import__('unicorn.x86_const', fromlist=['UC_X86_REG_AX'])
        SOURCE_HASHES['FRONTIER.AD'] = FRONTIER_HASH
        segments = original_segments(source / 'FRONTIER.AD')
        self.u = u = Uc(UC_ARCH_X86, UC_MODE_16)
        u.mem_map(0, 0x100000)
        self.callbacks, self.next_callback = {}, 0xf0100

        def callback(name, function, pointer=False):
            address = self.next_callback
            self.next_callback += 1
            self.callbacks[address] = (name, function, pointer)
            u.mem_write(address, b'\xcb')  # Return to original caller; cdecl stack.
            return struct.pack('<HH', address - 0xf0000, 0xf000)

        no_op = lambda: 0
        imports = {
            430: callback('GetPixels', lambda: {0x71000: 0x71400, 0x71100: 0x71500}[self.argument(0)], True),
            415: callback('ResourceLock', lambda: {0x71600: 0x50000, 0x71700: 0x53000, 0x71800: 0x55000}[self.argument(0)], True),
            303: callback('ReleasePixelMemory', no_op),
            304: callback('AccessPixelMemory', no_op),
            414: callback('ResourceUnlock', no_op),
        }
        for index, base in ((0, 0x10000), (1, 0x20000), (5, 0x30000)):
            data = bytearray(segments[index][0])
            for address, (width, target) in segments[index][1].items():
                kind, module, offset = target
                if width == 2 and kind == 0 and module in (13, 15):
                    struct.pack_into('<H', data, address, 0x4500 if module == 13 else 0x4000)
                elif width == 3 and kind == 0 and module == 1:
                    struct.pack_into('<HH', data, address, offset, 0x1000)
                elif width == 5 and target == (1, 3, 113):
                    struct.pack_into('<H', data, address, 12)  # __AHSHIFT in private real memory.
                elif width == 3:
                    replacement = imports.get(offset) if kind == 1 and module == 2 else None
                    data[address:address + 4] = replacement or struct.pack('<HH', 0xdead, 0xf000)
            u.mem_write(base, bytes(data))

        # Original virtual calls receive fixed, typed private-memory objects.
        u.mem_write(0x7200c, callback('HandleData', lambda: {0x71200: 0x90000, 0x71300: 0xa0000}[self.argument(0)], True))
        u.mem_write(0x72014, callback('HandleUnlock', no_op))
        for address in (0x71200, 0x71300):
            u.mem_write(address, struct.pack('<HH', 0x2000, 0x7000))

        def bounds():
            width = 512 if self.argument(0) == 0x71400 else 256
            height = 256 if self.kind == 'crescent' else 50
            u.mem_write(self.argument(1), struct.pack('<4h', 0, 0, width, height))
            return 0

        for offset, name, function, pointer in (
                (12, 'PixelBounds', bounds, False),
                (28, 'PixelRow', lambda: 0xd0000 if self.argument(0) == 0x71400 else 0xc0000, True),
                (68, 'PixelStride', lambda: (512 if self.argument(0) == 0x71400 else 256) * self.depth // 8, False),
                (16, 'PixelUnlock', no_op, False)):
            u.mem_write(0x72100 + offset, callback(name, function, pointer))
        for address in (0x71400, 0x71500):
            u.mem_write(address, struct.pack('<HH', 0x2100, 0x7000))
        for offset, address in ((4, 0x71200), (8, 0x71300), (12, 0x71000), (16, 0x71100)):
            u.mem_write(0x70000 + offset, struct.pack('<HH', address & 65535, 0x7000))
        for index, (rid, address) in enumerate(((1001, 0x50000), (1000, 0x53000), (1002, 0x55000))):
            u.mem_write(0x45000 + index * 4, struct.pack('<HH', 0x1600 + index * 256, 0x7000))
            u.mem_write(address, circles[rid])
        u.mem_write(0x7003c, struct.pack('<HH', 512, 128))
        coord, rows = [], []
        for width in quarter['rowHalfWidths']:
            coord.extend(quarter['equatorOffsets'][(x * 256 + width // 2) // width] if x < width else 255 for x in range(128))
            rows.extend((width + 1, 128 - width))
        u.mem_write(0x90000, bytes(coord))
        u.mem_write(0xa0000, bytes(rows))

        def instruction(cpu, address, _size, _data):
            if address == 0xf0000:
                self.done = True
                cpu.emu_stop()
            elif address >= 0xf0000:
                if address not in self.callbacks:
                    raise RuntimeError('Forbidden original sampler import ' + hex(address))
                _name, function, pointer = self.callbacks[address]
                result = function()
                ax = result & 65535
                dx = (result - ax) >> 4 if pointer else result >> 16
                cpu.reg_write(self.r.UC_X86_REG_AX, ax)
                cpu.reg_write(self.r.UC_X86_REG_DX, dx)
            elif not 0x10000 <= address < 0x40000:
                raise RuntimeError('Original sampler escaped allowed code')

        def interrupt(_cpu, number, _data):
            raise RuntimeError('Forbidden original sampler interrupt ' + str(number))

        u.hook_add(UC_HOOK_CODE, instruction)
        u.hook_add(UC_HOOK_INTR, interrupt)

    def argument(self, index):
        r, u = self.r, self.u
        address = u.reg_read(r.UC_X86_REG_SS) * 16 + u.reg_read(r.UC_X86_REG_SP) + 4 + index * 4
        offset, segment = struct.unpack('<HH', u.mem_read(address, 4))
        return segment * 16 + offset

    def channel(self, kind, channel, spin, depth=8):
        r, u = self.r, self.u
        self.kind, self.done, self.depth = kind, False, depth
        height = 256 if kind == 'crescent' else 50
        u.mem_write(0x70024, struct.pack('<4h', 0, 0, 512, height))
        u.mem_write(0x70014, struct.pack('<4h', 0, 0, 256, height))
        u.mem_write(0x70046, struct.pack('<H', spin))
        u.mem_write(0x70048, struct.pack('<4H', depth, 2 if depth == 4 else 1,
                                       1 if depth == 4 else 0, 1 if depth == 4 else 0))
        u.mem_write(0xc0000, b'\xff' * 65536)
        if depth == 8:
            source = bytes(x & 255 if channel == 0 else x >> 8 if channel == 1 else y
                           for y in range(256) for x in range(512))
        else:
            source = bytes((((y * 512 + x) >> (channel * 4)) & 15) << 4
                           | (((y * 512 + x + 1) >> (channel * 4)) & 15)
                           for y in range(256) for x in range(0, 512, 2))
        u.mem_write(0xd0000, source)
        u.mem_write(0x8ff00, struct.pack('<4H', 0, 0xf000, 0, 0x7000))
        segment, offset = (0x2000, 0x3d0 if depth == 8 else 0xada) if kind == 'crescent' else (0x3000, 0x155 if depth == 8 else 0x49e)
        for register, value in ((r.UC_X86_REG_DS, 0x4000), (r.UC_X86_REG_SS, 0x8000),
                (r.UC_X86_REG_SP, 0xff00), (r.UC_X86_REG_BP, 0),
                (r.UC_X86_REG_CS, segment), (r.UC_X86_REG_IP, offset)):
            u.reg_write(register, value)
        u.emu_start(segment * 16 + offset, 0xfffff, count=10000000, timeout=5000000)
        if not self.done:
            raise RuntimeError('Original sampler exceeded instruction/time budget')
        raw = u.mem_read(0xc0000, 65536 if depth == 8 else 32768)
        return raw if depth == 8 else [nibble for value in raw for nibble in (value >> 4, value & 15)]

    def mapping(self, kind, spin=0, depth=8):
        channels = [self.channel(kind, channel, spin, depth) for channel in range(3 if depth == 8 else 5)]
        if depth == 4:
            points = []
            for index in range(65536):
                if channels[4][index] not in (0, 1):
                    continue
                value = sum(channels[channel][index] << (4 * channel) for channel in range(5))
                points.extend((index, value % 512, value // 512))
            return points
        return [number for index in range(65536) if channels[1][index] in (0, 1)
                for number in (index, channels[0][index] + channels[1][index] * 256, channels[2][index])]


def verify(source, spins=(0, 1, 127, 511)):
    math = GlobeProjectionEmulator(source)
    quarter = math.generate(256)
    original = json.loads(TABLES.read_text())
    for key in ('rowHalfWidths', 'equatorOffsets'):
        if quarter[key] != original[key]:
            raise ValueError('Original quarter-circle table differs: ' + key)
    math.code_segment = 0x4000
    for angle, expected in enumerate(original['sineQ16']):
        math.call(0xa6, [angle])
        actual = math.u.reg_read(math.registers.UC_X86_REG_AX) | math.u.reg_read(math.registers.UC_X86_REG_DX) << 16
        if actual != expected:
            raise ValueError('Original FSINI differs at angle ' + str(angle))
    _, resources = extract(source / 'FRONTIER.AD')
    classes = resource_classes(resources)
    data = projection_data(resources, classes)
    circles = {r.id: r.data for r in resources if classes.get(r.type) == 'CIRC'}
    sampler = OriginalSampler(source, quarter, circles)
    report = dict(sourceSha256=FRONTIER_HASH, samples=[])
    for kind in ('partial', 'crescent'):
        for spin in spins:
            expected = data[kind]['pixels'].copy()
            for index in range(1, len(expected), 3):
                expected[index] = (expected[index] + spin) % 512
            for depth in (8, 4):
                actual = sampler.mapping(kind, spin, depth)
                if actual != expected:
                    raise ValueError(f'Original {kind}/{depth}bit sampler differs at spin {spin}')
                digest = hashlib.sha256(struct.pack('<' + 'H' * len(actual), *actual)).hexdigest()
                report['samples'].append(dict(kind=kind, bitDepth=depth, spin=spin, pixels=len(actual) // 3, sha256=digest))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    encoded = json.dumps(verify(args.source), indent=2) + '\n'
    if args.output:
        args.output.write_text(encoded)
    else:
        print(encoded, end='')
