# Spock indexed drawing services

The source controllers and these drawing services remain inactive in the
production Spock presentation until the retained renderer is connected and
compared against the original Windows module.

`spock_pen_oracle.py` executes the original `AD_MOD14:05f7`, `17:0ad1` and
`21:038a` instructions. Its declared GDI service records all eight pen modes
and sixteen identity/stretch bitmap requests. Pen enum2 selects R2_XORPEN,
while bitmap transfer enum2 selects NOT-XOR; enum6 exchanges those roles.
The fixture proves the requested GDI operations, not their rasterization.

The runtime services retain byte device indices between frames. A monochrome
mask expands to0/255; the two bitmap passes apply `(destination & mask) | color`
on indices. Hidden color under a white mask cannot be discarded as alpha.
B8 stencil operations use `(brush & ~mask) | (destination & mask)`. Physical
palette IDs must match for copies. Overlapping copies snapshot their source.
Target DC origins and clipping preserve the source sampling phase. Stretch
operations require an explicit, separately qualified sampling map.

`tools/data/spock-device-palette.json` retains the native device, canonical,
and display tables separately. `spockPaletteIndex` matches the actual246-entry
hMap using squared RGB8 distance and the first tie. `spockPaletteQuantize`
then performs the original canonical RGB16 lookup. The runtime regression
compares all75,520 directly measured burn-grid indices and101 explicit RGB
inputs. The grid's normalized index bytes hash to
`a9f79a3aa0ad31add1dbfb553c65351b5751424378426b8391a5c6be306e0e85`;
the complete native container hashes are recorded in
[`star-trek-spock-native-palette.json`](star-trek-spock-native-palette.json).

A displayed duplicate black still retains its index: inverting index23 gives
232, which displays black; a second inversion restores23. Reconstructing
indices from displayed RGB between frames would break that behavior.
Modern screenshot backgrounds have no Windows device indices. The compatibility
service preserves untouched RGBA exactly, and uses nearest display-palette
matching only where an indexed effect requires it. That policy is separate
from the measured native Canvas.ColorToIndex operation.

Native palette matching does not qualify image upload or cached resizing.
A direct comparison against the original cleared Spock/Nomad scene exposed
remaining Nomad cache differences. Those paths must be resolved independently
before switching the production presentation to the new retained renderer.

```sh
node tests/startrek-spock-pen.mjs
node tests/startrek-spock-palette.mjs
```
