# Spock sprite composition and saved backgrounds

`spockSource.graphics` is reproduced by `tools/spock_graphics_layout_oracle.py`
from the hash-qualified1992 module and framework. The proof executes constructor
calls and the shared Sprite/list/validation instructions with canvas allocation
and raster sinks declared. It does not assert native Windows pixels.

The main figure's literal initial image, mask and screen rectangles are10×10
(`data15:01b8`, copied at5:059a). Its saved-image capacity is88×123: the maximum
3215–3218 torso resource bounds83×103, expanded by5/20. The scratch, white and
snapshot canvases (`13:+5c/+60/+64`) are also88×123. The ScreenBackground's
maximum dirty merge is300×300 (`5:01d6/01e2`, consumed at5:0850).

| Sprite | Initial image/mask extent | Saved-image capacity | Initial added extent |
| --- | --- | --- | --- |
| Figure |10×10|88×123|10×10|
| Horta |100×48|100×48|100×48|
| Lyre |26×55|26×55|26×55, offscreen|
| Flower |44×60|44×60|44×60|
| Poof |80×70; both bitmap pointers null|80×70|10×10|
| Nomad, depth≥4 |28×104|54×208|28×104, offscreen|
| Nomad, depth<4 |27×115|27×115|27×115, offscreen|

The figure's `Sprite+38` is its allocated saved-background canvas;
`Sprite+3c` is a **logical source rectangle inside that canvas**, not its
physical capacity. `51:01a0` initializes it by zero-basing the supplied image
rectangle. The initial figure saved rectangle is therefore10×10. Poof starts
with an80×70 saved rectangle even though AddSprite sets its screen extent to
10×10. AddSprite's direct SetSpriteRect does not mark a resize. On a later move,
AdvanceFrame updates the saved rectangle's right/bottom **only if the resize
flag is set**. A zero-distance/same-size move retains the previous logical
extent. Physical allocation remains unchanged.

Full Save (`51:09c6`) copies the committed screen rectangle into this logical
saved rectangle and clears the restore flag. SavePart/RestorePart retain their
separately qualified clip/flag behavior. During transport, Move→Validate can
commit a changed logical extent before later saved/snapshot copies; the renderer
must refresh the figure saved rectangle after that commit. Deriving it from the
fixed capacity, or unconditionally from the latest screen rectangle, loses
these source distinctions.

All six AddSprite call sites pass previous=NULL. The actual47/49 list code
inserts that sprite at the **forward head** and actual validation paints in
reverse. The resulting back-to-front order is Figure→prop. For the dropped
tricorder it is Figure→Flower→Poof. The source call sites are5:0940 (figure),
4:0676 (Horta),4:0ed9 (lyre),4:1607 (flower),4:1f06 (Poof),4:2fc7 (Nomad).

The six original vtables all use base slot16 (`51:0e01`), which does nothing.
All use base slot12 (`51:0d0f`), which installs its clip then calls the same
sprite's virtual slot8 exactly once. Their slot8 implementations are:

| Sprite | Slot8 |
| --- | --- |
| Figure |SPOCK4:012e|
| Horta |SPOCK4:0cab|
| Lyre |AD_MOD51:0c83|
| Flower |SPOCK4:1957|
| Poof |SPOCK4:22db|
| Nomad |SPOCK4:344c|

Nomad lamp randomness belongs on **both full and clipped draw callbacks**,
never slot16 or an independent animation clock. Retained background validation
must select those callbacks; a full-scene repaint each frame changes the random
stream and can erase persistent phaser damage.

The fixture contains17 sprite/canvas constructor records,56 storage/move
profiles (including restore disabled and same-size moves), five executed-source
list/paint orders and six relocation-derived vtable descriptions. Supplied
bitmap/canvas allocation and virtual raster contracts are explicit. Exact
native device-palette composition, dynamic flower resampling and the complete
scene's dirty/pixel/audio comparison remain separate qualifications.

```sh
node tests/startrek-spock-graphics-layout.mjs
PYTHONPATH=/path/to/unicorn:tools python tools/spock_graphics_layout_oracle.py \
  ORIGINAL --output /tmp/spock-layout.json \
  --metadata /tmp/spock-layout-metadata.json
```

`test_spock_graphics_layout.py` optionally regenerates both the source fixture
and importer metadata from original media. No executable bytes, guest memory,
disk images or native screenshots are included.

## Figure draw-only corrections

`spockSpriteDrawCommands(figure,suppress)` executes the ported4:012e drawing
choice over slots0–9. A nonzero DA/suppress flag emits no copies. A mirrored
bank7/frame0 tricorder has a special correction that changes only the draw
rectangle. Stored part rectangles, figure union bounds and saved-image extents
must remain untouched.

For direction1, each visible body bank3 image0/6 adds15 toX, image3 adds16;
other body images suppress the tricorder. Bend bank2 image0 adds12 toX,
image1 adds11 toX and2 toY, image2/3 adds15 toX; unsupported images suppress
it. The original scans all ten parts, so applicable offsets accumulate and any
suppressing body state remains decisive. Other parts and facing directions use
their unmodified draw rectangle.

`spock_figure_draw_oracle.py` executes the actual4:012e instruction stream with
original resource-size services. Its920 profiles include all source poses and
sequence columns, suppress states, word-coordinate overflow and body/bend
combinations:100 draw-only offsets and40 omitted mirrored tricorders are
exercised. The masked-copy source rectangles and order are qualified; native
palette realization, AND/OR raster and bitmap sampling remain separate.

```sh
node tests/startrek-spock-figure-draw.mjs
```

`spockPropDrawCommands(kind,sprite,viewport)` separately preserves the source
slot8 guards and full source/mask/destination rectangles for Horta, flower and
lyre. Flower frame0 emits no copy despite a nonempty constructor rectangle.
Horta copies only when `rect.right>viewport.left` and
`rect.left<viewport.right`; equality suppresses it. Its source guard has noY
condition. Base lyre drawing always emits its masked copy when invoked; the
background selects/clips actual draw callbacks. The720 original instruction
profiles cover those boundaries and separate image/mask rectangle origins.
Native stretching and indexed AND/OR composition remain outside this proof.

```sh
node tests/startrek-spock-prop-draw.mjs
```
