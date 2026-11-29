#!/usr/bin/env python3
"""Execute original AD_MOD51 saved-background copy geometry, without raster IO."""
import argparse
import json
from pathlib import Path
import struct
from background_validate_oracle import BackgroundOracle, SOURCE_SHA256, cases as background_cases


class SpockSavedCopyOracle(BackgroundOracle):
    def __init__(self, source):
        super().__init__(Path(source) / 'AD_MOD.DLL')
        self.obj = self.sprite_ptrs[0]
        self.saved = self.alloc(4)
        self.putptr(self.saved, self.canvas_table)
        self.clip = self.alloc(8)

    def hook(self, u, address, size, extra):
        if self.traps.get(address) == "('internal', 31, 2018)":
            a = self.args(8)
            role = lambda p: 'saved' if p == self.saved else 'mix' if p == self.canvas else None
            self.copies.append(dict(from_=role(self.linear(a, 2)), to=role(self.linear(a)),
                                    source=self.rect(self.linear(a, 4)), target=self.rect(self.linear(a, 6)),
                                    restore=struct.unpack('<H', self.u.mem_read(self.obj + 0x4e, 2))[0]))
        return super().hook(u, address, size, extra)

    def run(self, case):
        self.copies = []
        self.u.mem_write(self.obj, bytes(96))
        self.putrect(self.obj + 0x28, case['rect'])
        self.putrect(self.obj + 0x3c, case['savedRect'])
        self.putptr(self.obj + 0x38, self.saved if case['saved'] else 0)
        self.word(self.obj + 0x4e, case['restore'])
        self.putrect(self.clip, case['clip'])
        words = [*self.pointer(self.obj), *self.pointer(self.canvas)]
        if case['slot'] in [24, 32]:
            words.extend(self.pointer(self.clip))
        self.call(51, {20: 0xb68, 24: 0xbda, 28: 0x9c6, 32: 0xa7c}[case['slot']], words)
        return dict(copies=[{('from' if k == 'from_' else k): v for k, v in row.items()} for row in self.copies],
                    restore=struct.unpack('<H', self.u.mem_read(self.obj + 0x4e, 2))[0])


class SpockRemoveOracle(BackgroundOracle):
    def call(self, segment, offset, words):
        if segment == 47 and offset == 0x701:
            # Reuse the declared adversarial sprite setup, but execute the
            # actual RemoveSprite caller rather than ValidateRect alone.
            super().call(47, 0x406, [*self.pointer(self.bg), *words[4:6], words[6]])
        else:
            super().call(segment, offset, words)

    def run(self, case):
        result = super().run(case)
        order = []
        p = self.linear(struct.unpack('<2H', self.u.mem_read(self.lst + 4, 4)))
        while p:
            if len(order) >= len(case['sprites']):
                raise RuntimeError('Original remove list cycle')
            order.append(self.ids[p])
            p = self.linear(struct.unpack('<2H', self.u.mem_read(p + 4, 4)))
        result['order'] = order
        return result


def fixture(source):
    oracle = SpockSavedCopyOracle(source)
    cases = []
    for rect, saved_rect in [([0, 0, 10, 10], [0, 0, 80, 70]),
                             ([200, -40, 228, 64], [0, 0, 28, 104]),
                             ([-10, 20, 34, 80], [3, 7, 47, 67]),
                             ([32760, -32760, 32767, -32750], [-20, 20, -13, 30])]:
        for slot in [20, 24, 28, 32]:
            for clip in [rect, [rect[0] + 1, rect[1] + 2, rect[2] - 1, rect[3] - 2]]:
                for saved in [False, True]:
                    for restore in [0, 1]:
                        case = dict(rect=rect, savedRect=saved_rect, slot=slot, clip=clip, saved=saved, restore=restore)
                        cases.append(dict(input=case, output=oracle.run(case)))
    remove = SpockRemoveOracle(Path(source) / 'AD_MOD.DLL')
    removals = [dict(input=case, output=remove.run(case)) for case in background_cases()
                if case.get('request', {}).get('exclude') is not None]
    return dict(sourceSha256=SOURCE_SHA256,
                contracts=['Actual AD_MOD51:09c6/0a7c/0b68/0bda and42 rectangle arithmetic',
                           'CopyPixels recorded at the raster boundary; no native GDI output claim',
                           'Restore flag captured both at CopyPixels and after return',
                           'Actual47:0406 RemoveSprite, nested validation and49 unlink over excluded-sprite adversarial layouts'], cases=cases, removals=removals)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(fixture(args.source), separators=(',', ':')) + '\n')
