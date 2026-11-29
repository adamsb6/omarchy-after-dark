#!/usr/bin/env python3
"""Execute the original bounded COMMS6 signed-character message hash loop.

Uses the pinned, private one-MiB Communications adapter. No Windows API,
graphics, audio or host API is exposed. Each input executes the actual6:07f9
through084f and COMMS1:0f00 lowercase helper, with a100,000-instruction bound.
Output contains only256 derived byte values and hashes, never original code.
"""
import json
import struct

import comms_canvas_oracle as p

obj=p.alloc(0xdc);text=p.alloc(4096);frame=0xefe00


def message_hash(data):
    if len(data)>2048 or b'\0'in data:raise ValueError('Bounded non-NUL hash input')
    p.u.mem_write(text,data+b'\0')
    p.u.mem_write(frame+6,struct.pack('<2H',*p.ptr(obj)))
    p.u.mem_write(frame+0x14,struct.pack('<2H',*p.ptr(text)))
    p.ww(frame-0x28,0)
    for register,value in [(p.UC_X86_REG_SP,0xfd80),(p.UC_X86_REG_BP,0xfe00),
                           (p.UC_X86_REG_DS,p.sel(14)),(p.UC_X86_REG_CS,p.sel(6)),
                           (p.UC_X86_REG_IP,0x7f9)]:p.u.reg_write(register,value)
    p.u.emu_start(p.base(6)+0x7f9,p.base(6)+0x84f,count=100000,timeout=1000000)
    if p.u.reg_read(p.UC_X86_REG_CS)!=p.sel(6)or p.u.reg_read(p.UC_X86_REG_IP)!=0x84f:
        raise RuntimeError('Original hash escaped its bounded loop')
    return struct.unpack('<I',p.u.mem_read(obj+0xa2,4))[0]


values=[0]+[message_hash(bytes([byte]))for byte in range(1,256)]
cases=['ASCII 123 mixed-CASE!','Café, ÉCOLE: naïve Straße 123','€ “Œuvre”—Ÿ…','A'*2048]
result=dict(schemaVersion=1,sourceHashes=p.SOURCE_HASHES,
            entry=dict(segment=6,start=0x7f9,stop=0x84f,lowercaseSegment=1,lowercase=0xf00),
            hashByByte=values,cases=[dict(text=text,hash=message_hash(text.encode('cp1252')))for text in cases])
p.options.output.write_text(json.dumps(result,indent=2)+'\n')
