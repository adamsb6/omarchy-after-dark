"""Read hash-qualified original Spock motion data; never execute original code."""
import hashlib
from pathlib import Path
import struct
from ne16 import NE

HASHES = {'SPOCK.AD': '080ac3c72daeba2f9e85c38cdf2134e8b1e486688f2df3157ef8dc82cdce469f',
          'AD_MOD.DLL': 'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'}


def spock_source_data(source):
    source = Path(source)
    for name, digest in HASHES.items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Unqualified original ' + name)
    shared = NE(source/'AD_MOD.DLL')
    return dict(sourceHashes=HASHES, path=dict(
        source='SPOCK4:29d9 Initialize / 2ac2 GetPoint; AD_MOD43:00a6 FSINI, data63:030a',
        sineHalf=list(struct.unpack_from('<129H', shared.segs[62]['data'], 0x30a)),
        spacing=10, amplitude=75), horta=dict(source='SPOCK4:0a8b; three unscaled Horta frames',frames=[dict(id=1640,w=50,h=24),dict(id=1641,w=46,h=24),dict(id=1642,w=48,h=24)]))
