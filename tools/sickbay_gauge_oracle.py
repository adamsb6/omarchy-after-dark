#!/usr/bin/env python3
"""Regenerate bounded Sickbay pointer-arithmetic cases from the supplied original.

Usage: SCRIPT ORIGINAL_DIRECTORY [OUTPUT.json]. Optional dependency: Unicorn.
Reuses the hash-pinned, private-memory layout audit. Only the original4:0518
pointer update and already trapped graphics/clock calls run for these cases.
This qualifies arithmetic, not the full disease-phase scheduler or RNG clock.
"""
import json
from pathlib import Path
import struct
import sys
import sickbay_layout_oracle as p

obj = p.call(3, 0x6f, [0, 0])
p.events.clear()
p.call(3, 0x146e, list(p.ptr(obj)))
child = p.lin(list(struct.unpack('<2H', p.u.mem_read(obj + 0x12a, 4))))
cases = []
for temperature in (True, False):
    for pos, velocity, target, spring, damping in [(166, 0, 144, 3, 2), (100, 0, 100, 8, 3),
            (150, -9, 90, 15, 10), (120, 3, 180, 6, 4), (250, 10, 400, 3, 2), (70, -10, 0, 3, 2)]:
        p.call(4, 0x6f1, [*p.ptr(child), 64, 268])
        p.call(4, 0x7dd, [*p.ptr(child), target, spring, damping])
        for offset, value in [(0x12, pos), (0x3a, velocity), (0x18, not temperature), (4, 0), (6, 0)]:
            p.ww(child + offset, value)
        steps = []
        for index in range(20):
            p.clock = (index + 1) * 101
            p.call(4, 0x518, list(p.ptr(child)))
            signed = lambda offset: struct.unpack('<h', p.u.mem_read(child + offset, 2))[0]
            steps.append([signed(0x12), signed(0x3a)])
        cases.append(dict(temperature=temperature, pos=pos, velocity=velocity, target=target,
                          spring=spring, damping=damping, min=64, max=268, steps=steps))
random_cases = []
p.traps.pop(p.base(3) + 0x13)
p.traps[p.base(1) + 0x3db] = 'raw-random'
for count in [2, 6, 10, 22]:
    for raw in [0, 1, 127, 1000, 12345, 16384, 32766, 32767]:
        p.raw_random = raw
        random_cases.append(dict(count=count, raw=raw, value=p.call(3, 0x13, [count])))
result = dict(sourceSha256=p.HASHES['SICKBAY.AD'], routine='SICKBAY4:0518..06ee;3:0013..006e',
              qualification='Isolated source-executed100ms damped integer pointer updates and scaled random arithmetic. Native layout/palette and full clinical scheduling are separate qualifications.', cases=cases, randomCases=random_cases)
output = json.dumps(result, separators=(',', ':')) + '\n'
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(output)
else:
    print(output, end='')
