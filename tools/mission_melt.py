"""Literal math/paint commands for AD_MOD's original Melt, without raster claims.

The real Windows monochrome brush realization is intentionally left to a caller.
These are opaque paint commands, not alpha/fade values. Source AD_MOD46:1514,
15e8 and16c5; independently compared with the bounded original-code oracle.
"""
import math
import struct


def f32(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def gray_shade(level, resolution, index):
    """46:1514's ushort gray, including its float32 intermediate stores."""
    if not 2 <= resolution <= 32767 or not 0 <= index < resolution:
        raise ValueError('Melt requires resolution>=2 and an in-range ring index')
    if not 0 <= level <= 65535:
        raise ValueError('Melt level must be an unsigned16-bit value')
    weight = f32(index / (resolution - 1))
    extent = f32(level / 65535 * 2)
    value = f32(extent - math.sqrt(weight))
    return 65535 if value > 1 else 0 if value < 0 else int(value * 65535)


def gray_rect(bounds, resolution, index):
    """46:15e8's nested rectangle; arithmetic qualified for positive-size images."""
    if len(bounds) != 4 or any(not -32768 <= v <= 32767 for v in bounds):
        raise ValueError('Expected four signed16-bit bounds')
    left, top, right, bottom = bounds
    if right <= left or bottom <= top or right-left > 32767 or bottom-top > 32767:
        raise ValueError('Expected a positive signed16-bit image size')
    if not 2 <= resolution <= 32767 or not 0 <= index < resolution:
        raise ValueError('Expected an in-range ring index')
    inward = resolution-index-1
    x = (right-left)*inward//resolution//2
    y = (bottom-top)*inward//resolution//2
    return [left+x, top+y, right-x, bottom-y]


def mask_commands(bounds, level, resolution, seed=1):
    """46:16c5 paint sequence and updated *library* random state.

    DeviceContext sets viewport origin and brush origin, then paints the shifted
    rectangle. Thus rect+origin is the actual device rectangle. Brush phase must
    be preserved separately; random origin is not random rectangle displacement.
    AD_MOD uses its own LCG, separate from The Mission's otherwise identical LCG.
    """
    gray_rect(bounds, resolution, 0)
    gray_shade(level, resolution, 0)
    seed &= 0xffffffff
    operations = [dict(rect=list(bounds), color=[0, 0, 0], origin=[0, 0])]
    for index in range(resolution-1, -1, -1):
        shade = gray_shade(level, resolution, index)
        origin = []
        for _ in range(2):
            seed = (seed*0x15a4e35+1) & 0xffffffff
            origin.append(((seed >> 16) & 32767) % 64)
        rect = gray_rect(bounds, resolution, index)
        rect = [value-origin[i % 2] for i, value in enumerate(rect)]
        operations.append(dict(rect=rect, color=[shade]*3, origin=origin))
    return dict(operations=operations, finalRandom=seed)
