# Spock indexed drawing services

The production Spock presentation now uses the original source controllers
and retained indexed drawing services. The fixed presentation loop is no longer
selected. Native component comparisons and their limits are recorded below.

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
The original cached Nomad body is now retained as26×104 separate indexed
color/mask planes, under the existing artwork NOTICE. Its complete32×104
backing was measured before flight; all3,328 raw device indices agree with
native GetPixel and the physical palette matches the qualified profile.
A separate original screenshot corroborates all2,660 non-lamp body pixels;
the Chromium indexed renderer matches that same ROI with zero differences.
The changing lamp regions are excluded from that body-only comparison.
The65 nonzero color values under white mask pixels remain intact.

The retained renderer now has a complete production factory, canvas arena,
source-event services and original destructor guards. Native source sizing
uses the original alignment flag: figure capacity93×123, Nomad26×104 and
Horta106/102/104×48. The module retains its screen/mix/global transport canvases;
action-owned canvases are recreated between encounters. Modern screenshot
colors are quantized lazily only when an indexed operation reads them.
Ten-second runs at30/60/144Hz produce identical controller/RNG/figure state
and output pixels under declared synthetic artwork; native artwork upload
and phaser triangle checks are separate. The factory uses an explicit20ms
modern callback cadence with the original internal timer comparisons.

All five unequal mask uploads and padded Flower/Horta sampling paths have
separate native GetPixel assays. The two phaser triangles and their mirrors
match all17,384 native mask pixels. The renderer runs all11 original actions
with the shipped artwork through natural completion. Complete native
whole-scene trajectories, host callback cadence and audio/video synchronization
remain outside these component comparisons.

```sh
node tests/startrek-spock-pen.mjs
node tests/startrek-spock-palette.mjs
```
