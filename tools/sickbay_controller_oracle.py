#!/usr/bin/env python3
"""Execute isolated original Sickbay clinical and treatment branches.

Usage: SCRIPT ORIGINAL_DIRECTORY [OUTPUT.json]. Optional dependency: Unicorn.
The pinned layout oracle supplies private memory and fails on unknown calls.
Text is disabled and audio is explicitly empty for these arithmetic fixtures;
this qualifies controller branches, not line wrapping or audiovisual timing.
No original executable bytes, media, or guest framebuffers are exported.
"""
import json
from pathlib import Path
import struct
import sys
import sickbay_layout_oracle as p

p.stop_at = None
choice = 0
p.trap_handlers['@PortableModule@0GetControlValue$qs'] = lambda ar: p.ret(0)
p.trap_handlers['random'] = lambda ar: p.ret(6 if ar[0] == 22 else min(choice, ar[0] - 1))
obj = p.call(3, 0x6f, [0, 0])
p.call(3, 0x146e, list(p.ptr(obj)))
for clock in (0, 50, 100):
    p.clock = clock
    p.call(3, 0x146e, list(p.ptr(obj)))
original = bytes(p.u.mem_read(0, 0x100000))
heap = p.newptr
children = [p.lin(struct.unpack('<2H', p.u.mem_read(obj + 0x12a + 4 * n, 4))) for n in range(6)]
word_fields = {'main': 0xa, 'phase': 0xfe, 'treatment': 0xfc, 'pulsePreset': 0x100, 'respirationEnabled': 0x4f7}
clock_fields = {'pulseInterval': 0x102, 'respirationInterval': 0x106, 'pulseNext': 0x116,
                'respirationNext': 0x11a, 'phaseNext': 0x11e, 'caseNext': 0x122, 'treatmentNext': 0x126}


def run(inputs):
    p.u.mem_write(0, original)
    p.newptr = heap
    p.events.clear()
    p.clock = inputs['now']
    for key, offset in word_fields.items():
        if key in inputs:
            p.ww(obj + offset, inputs[key])
    for key, offset in clock_fields.items():
        if key in inputs:
            p.u.mem_write(obj + offset, struct.pack('<I', inputs[key]))
    # Isolate arithmetic from a new case selection or diagnostic thread.
    p.ww(obj + 0xfa, 0)
    p.ww(obj + 0x4f3, 6)
    p.ww(obj + 0xa4, inputs.get('mode', 3))
    p.call(3, 0x146e, list(p.ptr(obj)))
    result = {key: p.rw(obj + offset) for key, offset in word_fields.items()}
    result.update({key: struct.unpack('<I', p.u.mem_read(obj + offset, 4))[0] for key, offset in clock_fields.items()})
    result['gauges'] = []
    for event in p.events:
        if event['kind'] != 'configure' or event['method'] != hex(p.base(4) + 0x7dd):
            continue
        args = event['args']
        index = children.index(p.lin(args))
        result['gauges'].append([index, *args[2:5]])
    return {'input': inputs, 'output': result}


cases = []
for choice in range(4):
    for phase in range(1, 8):
        for now in (999, 1000, 1001):
            inputs = dict(now=now, main=3, phase=phase, treatment=0, pulsePreset=4,
                          phaseNext=1000, caseNext=1000000, treatmentNext=0,
                          pulseNext=2000, respirationNext=2000)
            case = run(inputs)
            case['choice'] = choice
            cases.append(case)
choice = 0
for step in range(5):
    for pulse_next in (500, 1000, 2000):
        for respiration_next in (500, 1000, 2000):
            inputs = dict(now=1000, main=2, phase=5, treatment=step,
                          phaseNext=1000, caseNext=1000000, treatmentNext=0,
                          pulseNext=pulse_next, respirationNext=respiration_next)
            cases.append(run(inputs))
quote_cases = []
quote_scenarios = [(indices, previous, None)
    for indices in ([0], [2], [3], [5], [8], [9], [0, 2, 3, 5, 8], [9, 8, 5, 3, 2, 0])
    for previous in ([0, 0, 0, 0], [1, 3, 4, 5], [3, 4, 5, 6], [6, 6, 6, 6])]
# Exercise every signed table entry, including the zero sound ID that the
# original positive-ID check excludes. These are bounded input patterns,
# not a claim that an original patient uses each uniform pattern.
quote_scenarios += [([0], previous, [index] * 10) for index in range(12)
    for previous in ([0, 0, 0, 0], [1, 3, 4, 5], [3, 4, 5, 6], [6, 6, 6, 6])]
for indices, previous, weights in quote_scenarios:
    p.u.mem_write(0, original)
    p.newptr = heap
    p.events.clear()
    if weights is not None:
        for index, value in enumerate(weights):
            p.ww(obj + 0xe2 + 2 * index, value)
    for index, value in enumerate(previous):
        p.ww(obj + 0x513 + 2 * index, value)
    draws = []
    def quote_random(args):
        value = indices[min(len(draws), len(indices) - 1)]
        draws.append(value)
        p.ret(value)
    p.trap_handlers['random'] = quote_random
    target = p.lin(struct.unpack('<2H', p.u.mem_read(obj + 6, 4)))
    p.call(3, 0x6d93, [*p.ptr(obj), *p.ptr(target)])
    loads = [e['id'] for e in p.events if e['kind'] == 'soundload']
    quote_cases.append(dict(indices=indices, previous=previous, weights=weights, draws=draws,
        cue=loads[-1] if loads else None,
        history=[p.rw(obj + 0x513 + 2 * index) for index in range(4)]))
result = dict(sourceSha256=p.HASHES['SICKBAY.AD'], sharedSha256=p.HASHES['AD_MOD.DLL'],
              routines=['SICKBAY 3:4d48..5f26', 'SICKBAY 3:3612..482c'],
              qualification='129 isolated original clinical/treatment branches; explicit disabled diagnostic text and empty audio contracts. Pointer dynamics, native raster, text thread, and audio timing are separate qualifications.',
              profile=112, cases=cases, quoteCases=quote_cases)
output = json.dumps(result, separators=(',', ':')) + '\n'
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(output)
else:
    print(output, end='')
