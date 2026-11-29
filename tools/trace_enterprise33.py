#!/usr/bin/env python3
"""Execute original AD_MOD33 XEnterprise drawing under bounded canvas contracts.

Only the original constructor, padded initializers, DrawFront/Side, Flip and
their helpers execute. Heap, images, timer and canvas operations are explicit
in-memory services. No Windows/host API runs. Unknown calls/interrupts fail.
The traces qualify source requests and clocks, not Windows palette realization.
Optional research dependency: Unicorn; original media is read only/hash pinned.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from adextract import extract
from adstartrek import bitmap_data
from ne16 import NE
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_CODE, UC_HOOK_INTR
from unicorn.x86_const import *

HASHES = {'AD_MOD.DLL': 'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306',
          'ST_SVGA.DLL': '7af2aa7584e585d2095b4ef7f197f200fbea109138fb0341506d5f975546b9b9',
          'ST_MASKS.DLL': 'eec4950cdcdd8b53d1ea9ee65963dedb333bcc4a35d8b2ceab204f2873341f82'}


class Enterprise33:
    def __init__(self, source, kind='front', flip=False):
        for name, digest in HASHES.items():
            if hashlib.sha256((source/name).read_bytes()).hexdigest() != digest:
                raise ValueError('Unqualified original '+name)
        self.ne = NE(source/'AD_MOD.DLL')
        _, resources = extract(source/'ST_SVGA.DLL')
        self.art = {str(rid): max(records, key=lambda row: row[2])[1]
                    for rid, records in bitmap_data(resources).items()}
        self.u = Uc(UC_ARCH_X86, UC_MODE_16); self.u.mem_map(0, 0x100000)
        self.u.reg_write(UC_X86_REG_FPCW, 0x037f); self.u.reg_write(UC_X86_REG_FPTAG, 0xffff)
        self.bases = {33: 0x10000, 63: 0x20000, 1: 0x30000}
        self.traps = {}; self.externals = {}; self.heap = 0x80000
        self.events = []; self.images = {}; self.bounds = {}; self.pen = {}; self.clock = 0
        exports = {pos: self.ne.names.get(ordinal, str(pos)) for ordinal, pos in self.ne.entries.items()}
        for seg, at in self.bases.items(): self.u.mem_write(at, self.ne.segs[seg-1]['data'])
        for seg, at in self.bases.items():
            record = self.ne.segs[seg-1]
            if not record['flags'] & 0x100: continue
            rp = record['offset']+record['size']
            for k in range(self.ne.u16(rp)):
                width, flags, off, _, _ = struct.unpack_from('<BB3H', self.ne.b, rp+2+8*k)
                target = self.ne.relocs[seg-1][off]
                if target[0] == 'internal' and target[1] in self.bases:
                    resolved = (target[2], self.bases[target[1]]//16)
                elif target[0] == 'osfixup': continue
                elif target[0] == 'internal' and target[1] == 16:
                    resolved = self.trap({0: 'catchptr', 57: 'catchpop'}[target[2]])
                elif target[0] == 'internal' and target[1:] in exports:
                    name = exports[target[1:]]
                    resolved = (0, 0x7000) if 'theirArtDatabase' in name else self.trap(name)
                else: resolved = self.trap('unqualified-'+repr(target))
                seen = set()
                while off != 65535:
                    if off in seen: raise RuntimeError('Relocation cycle')
                    seen.add(off)
                    value = {2: (resolved[1],), 3: resolved, 5: (resolved[0],)}[width]
                    self.u.mem_write(at+off, struct.pack('<'+'H'*len(value), *value))
                    if flags & 4: break
                    off = struct.unpack_from('<H', record['data'], off)[0]
        self.traps[0x30000+11147] = 'setjmp'
        self.canvas = self.alloc(4); self.vtable = self.alloc(192)
        self.u.mem_write(self.canvas, struct.pack('<2H', *self.ptr(self.vtable)))
        for slot in range(0, 192, 4):
            self.u.mem_write(self.vtable+slot, struct.pack('<2H', *self.trap('canvas-'+str(slot))))
        self.u.hook_add(UC_HOOK_CODE, self.hook)
        self.u.hook_add(UC_HOOK_INTR, lambda *args: (_ for _ in ()).throw(RuntimeError('Forbidden interrupt')))
        self.u.reg_write(UC_X86_REG_SS, 0xe000)
        self.kind = kind; self.obj = self.call(0, [0, 0])
        self.call(0x298, [*self.ptr(self.obj), *self.ptr(self.canvas)])
        if flip: self.call(0x2186 if kind == 'front' else 0x1ff4, self.ptr(self.obj))
        self.initial = self.events[:]; self.events.clear()

    def ptr(self, p): return p & 15, p >> 4
    def linear(self, ar, i=0): return ar[i]+16*ar[i+1]
    def far(self, p): return (p & 15) | ((p >> 4) << 16)
    def rect(self, p): return list(struct.unpack('<4h', self.u.mem_read(p, 8)))
    def alloc(self, n=1024):
        p = self.heap; self.heap += (n+15)//16*16
        if self.heap >= 0xd0000: raise RuntimeError('Private heap exhausted')
        return p
    def trap(self, name):
        if name not in self.externals:
            off = 0x100+8*len(self.externals); self.externals[name] = off; self.traps[0xf0000+off] = name
        return self.externals[name], 0xf000
    def ret(self, value=0, cleanup=0):
        sp = self.u.reg_read(UC_X86_REG_SP); at = 16*self.u.reg_read(UC_X86_REG_SS)+sp
        off, seg = struct.unpack('<2H', self.u.mem_read(at, 4))
        for reg, v in [(UC_X86_REG_SP, sp+4+cleanup), (UC_X86_REG_AX, value & 65535),
                       (UC_X86_REG_DX, value >> 16), (UC_X86_REG_CS, seg), (UC_X86_REG_IP, off)]:
            self.u.reg_write(reg, v)
    def hook(self, u, address, size, _):
        if address == 0xf0000: u.emu_stop(); return
        name = self.traps.get(address)
        if name is None:
            if not any(at <= address < at+len(self.ne.segs[seg-1]['data']) for seg, at in self.bases.items()):
                raise RuntimeError(('Forbidden code', hex(address)))
            return
        at = 16*u.reg_read(UC_X86_REG_SS)+u.reg_read(UC_X86_REG_SP)+4
        ar = struct.unpack('<16H', u.mem_read(at, 32)); p = self.linear(ar)
        # AD_MOD1:2b8b tail-jumps KERNEL55 Catch (Pascal retf4).
        # AD_MOD45 PUSHFARCATCH also consumes its single far-pointer argument.
        # The private catch-list access/pop helpers are ordinary retf0 calls.
        if name == 'setjmp' or 'PUSHFARCATCH' in name: self.ret(cleanup=4)
        elif name in ['catchptr', 'catchpop', 'service-image-delete'] or 'POPFARCATCH' in name: self.ret()
        elif name == '@XObject@0$bnew$qui': self.ret(self.far(self.alloc(ar[0])))
        elif name == '@XObject@0$bctr$qv': self.ret(self.far(p or self.alloc()))
        elif name == '@WinOffScreenCanvas@0$bctr$qv':
            p = p or self.alloc(); u.mem_write(p, struct.pack('<2H', *self.ptr(self.vtable))); self.ret(self.far(p))
        elif 'IOffScreenCanvas' in name:
            self.bounds[p] = self.rect(self.linear(ar, 2)); self.ret()
        elif name == '@XImage@0$bctr$qv':
            p = p or self.alloc(); vt = self.alloc(4)
            u.mem_write(vt, struct.pack('<2H', *self.trap('service-image-delete')))
            u.mem_write(p, struct.pack('<2H', *self.ptr(vt))); self.ret(self.far(p))
        elif '@XArtDatabase@0ArtFileExists' in name: self.ret(1)
        elif '@XImage@0Load' in name: self.images[p] = ('mask-' if 'LoadMask' in name else '')+str(ar[2]+ar[3]); self.ret(1)
        elif '@XImage@0GetBounds' in name:
            im = self.art[self.images[p].replace('mask-', '')]
            u.mem_write(self.linear(ar, 2), struct.pack('<4h', 0, 0, im.width, im.height)); self.ret()
        elif '@XCanvas@0GetDepth' in name: self.ret(8)
        elif name == 'canvas-24': self.pen[p] = list(struct.unpack('<3H', u.mem_read(self.linear(ar, 2), 6))); self.ret()
        elif name in ['canvas-68', 'canvas-72']: self.ret()
        elif name == 'canvas-76': u.mem_write(self.linear(ar, 2), struct.pack('<4h', *self.bounds[p])); self.ret()
        elif name == 'canvas-96': self.events.append(dict(kind='fillRect', canvas=p, rect=self.rect(self.linear(ar, 2)), colour=self.pen[p])); self.ret()
        elif name == 'canvas-144': self.events.append(dict(kind='image', canvas=p, bitmap=self.images[self.linear(ar, 2)], rect=self.rect(self.linear(ar, 4)))); self.ret()
        elif '@XCanvas@0CopyPixelsMask' in name:
            self.events.append(dict(kind='copyMask', canvas=p, fromCanvas=self.linear(ar, 2), maskCanvas=self.linear(ar, 4), source=self.rect(self.linear(ar, 6)), maskRect=self.rect(self.linear(ar, 8)), rect=self.rect(self.linear(ar, 10)))); self.ret()
        elif '@XCanvas@0CopyPixels$' in name:
            self.events.append(dict(kind='copy', canvas=p, fromCanvas=self.linear(ar, 2), source=self.rect(self.linear(ar, 4)), rect=self.rect(self.linear(ar, 6)))); self.ret()
        elif '@XCanvas@0FlipCanvas' in name:
            self.events.append(dict(kind='flip', canvas=p, rect=self.rect(self.linear(ar, 2)), xy=list(ar[4:6]))); self.ret()
        elif name == '_OffsetXRect':
            r = self.rect(p); dx, dy = [v if v < 32768 else v-65536 for v in ar[2:4]]
            u.mem_write(p, struct.pack('<4h', r[0]+dx, r[1]+dy, r[2]+dx, r[3]+dy)); self.ret(self.far(p))
        elif name == '_ZeroBaseXRect':
            r = self.rect(p); u.mem_write(p, struct.pack('<4h', 0, 0, r[2]-r[0], r[3]-r[1])); self.ret(self.far(p))
        elif 'GetMilliseconds' in name: self.ret(self.clock)
        else: raise RuntimeError(('Unqualified service', name, ar[:12]))
    def call(self, off, args):
        saved = [self.u.reg_read(reg) for reg in [UC_X86_REG_SI, UC_X86_REG_DI]]
        self.u.mem_write(0xeff00, struct.pack('<'+'H'*(2+len(args)), 0, 0xf000, *args))
        for reg, value in [(UC_X86_REG_SP, 0xff00), (UC_X86_REG_BP, 0), (UC_X86_REG_CS, 0x1000), (UC_X86_REG_IP, off)]: self.u.reg_write(reg, value)
        self.u.emu_start(0x10000+off, 0xfffff, count=1000000, timeout=1000000)
        if self.u.reg_read(UC_X86_REG_CS) != 0xf000: raise RuntimeError('Instruction/time budget exhausted')
        if saved != [self.u.reg_read(reg) for reg in [UC_X86_REG_SI, UC_X86_REG_DI]]:
            raise RuntimeError('Original call corrupted callee-saved SI/DI; verify declared service ABI')
        return self.u.reg_read(UC_X86_REG_AX)+16*self.u.reg_read(UC_X86_REG_DX)
    def draw(self, now, x=0, y=0, mode=0):
        self.clock = now; self.events.clear()
        self.call(0x1851 if self.kind == 'front' else 0x1680,
                  [*self.ptr(self.obj), *self.ptr(self.canvas), x & 65535, y & 65535, mode])
        raw = bytes(self.u.mem_read(self.obj, 264)); front = self.kind == 'front'
        body, atlas = [struct.unpack_from('<2H', raw, off) for off in ([4, 20] if front else [8, 24])]
        names = {self.canvas: 'output', self.linear(body): 'body', self.linear(atlas): 'atlas'}
        commands = [dict(target=names[e['canvas']], sourceCanvas=names[e['fromCanvas']], source=e['source'], rect=e['rect'], mask=e['kind'] == 'copyMask') for e in self.events]
        phase, off_phase = struct.unpack_from('<H', raw, 248 if front else 250)[0], struct.unpack_from('<H', raw, 252 if front else 254)[0]
        return dict(at=now, xy=[x, y], mode=mode, commands=commands,
                    state=dict(phase=phase, offPhase=off_phase, deadline=struct.unpack_from('<I', raw, 256 if front else 260)[0], position=list(struct.unpack_from('<2h', raw, 240 if front else 244))))


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('source', type=Path); parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(); profiles = []
    for kind in ['front', 'side']:
        for flip in [False, True]:
            oracle = Enterprise33(args.source, kind, flip)
            schedule = [(t, 0, 0, 0) for t in range(0, 6001, 20)]
            schedule += [(6001, 23, -7, 0), (6001, 23, -7, 1), (6334, 23, -7, 0), (6335, 23, -7, 0), (7000, -9, 41, 0), (7000, -9, 41, 1), (7333, -9, 41, 0), (7334, -9, 41, 0)]
            profiles.append(dict(kind=kind, flip=flip, rows=[oracle.draw(*v) for v in schedule]))
    args.output.write_text(json.dumps(dict(sourceHashes=HASHES, profiles=profiles), separators=(',', ':'))+'\n')
    print('Original AD_MOD33:', sum(len(p['rows']) for p in profiles), 'DrawFront/Side calls')


if __name__ == '__main__': main()
