# Spock sprite composition and saved backgrounds

`spockSource.graphics.native` is reproduced by
`tools/spock_bank_layout_oracle.py` from the hash-qualified1992 module and
framework. It executes the original sizing caller, nested bank geometry and
prop constructors with resource bounds and raster sinks declared. It does not
assert native Windows pixels. The older `graphics.sprites` and
`spock_graphics_layout_oracle.py` retain their explicitly unrounded bitmap-bank
service contract for isolated regression fixtures; they do not determine the
normal renderer profile.

The main figure's literal initial image, mask and screen rectangles are10×10
(`data15:01b8`, copied at5:059a). Its saved-image capacity is93×123: the maximum
3215–3218 torso resource width83 rounds to88 before the caller adds5; height103
is expanded by20. The scratch, white and snapshot canvases
(`13:+5c/+60/+64`) are also93×123. The ScreenBackground's
maximum dirty merge is300×300 (`5:01d6/01e2`, consumed at5:0850).

| Sprite | Initial image/mask extent | Saved-image capacity | Initial added extent |
| --- | --- | --- | --- |
| Figure |10×10|93×123|10×10|
| Horta |106×48|106×48|106×48|
| Lyre |26×55|26×55|26×55, offscreen|
| Flower |44×60|44×60|44×60|
| Poof |80×70; both bitmap pointers null|80×70|10×10|
| Nomad, depth≥4 |26×104|56×208|26×104, offscreen|
| Nomad, depth<4 |27×115|32×115|27×115, offscreen|

Source5:01ca unconditionally sets the bank-padding flag before initialization.
Actual5:01a1–0357 with all eight nested3:0166 calls establishes the figure
capacity and placement margin93/123. Nomad's maximum54×208 becomes56×208;
quarter-insets14/52 then produce26×104 frames in32×104 cached canvases. Horta's
maximum50×24 becomes56×24; negative half-insets28/12 expand its three frames to
106/102/104×48, stacked in112×144 canvases. Flower's cached canvas is48×60,
but its actual sprite/saved extent remains44×60. Lyre retains26×55, with
image/mask rectangle `[0,6,26,61]` in the bank after the preceding3300 frame.
Physical bank padding does not unconditionally expand a sprite's saved image.

The48 bank profiles, ten nested prop constructors (including low-color Nomad)
and sizing caller are reproducible. `services.bankAlignment=false` exists only
to replay the older isolated, unrounded service contracts; the normal scene
uses the original initialized profile.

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

## Retained background adapter

`spockGraphicsCreate(scene)` builds `scene.spriteBackground` and adds the
persistent10×10 figure. `spockGraphicsAdd` takes a metadata profile name (or an
actual constructor profile) and the AddSprite rectangle. It inserts at the
forward head. `spockGraphicsMove` queues the original move; `Validate` commits
it through the shared, source-qualified Background algorithm. Image/mask
pointer and rectangle changes can use `tholianBackgroundSprite` against this
same container. All six slot16 callbacks remain no-ops. Slot8/12 callbacks
perform drawing once, including Nomad's drawing-side randomness.

The adapter emits explicit `copy`, `restore`, `save`, `draw` and `finish`
callbacks. Copy requests name their source/target canvas roles and rectangles;
draw requests identify the sprite, virtual slot, image/mask rectangles, current
or pending draw rectangle and clip. Optional `event` receives the original
numeric scheduling event. The adapter owns no pixels or palette policy.
After commits it refreshes the figure's `scene.spriteRect` and logical
`scene.savedRect`; the physical capacity remains separate.

`spockGraphicsCopy` describes a saved-background copy. The companion
`spockGraphicsSavedCopy` performs its flag timing around a supplied copy sink.
Full slots20/28 use the entire logical saved rectangle and can stretch, whereas
partial slots24/32 translate the supplied clip without resizing it. A full
SavePart clears restore **before** copying; full Save clears it **after**
copying. `spock_saved_copy_oracle.py` executes these four actual51 functions
and records128 source/target/flag boundary cases, including the initial
Poof10×10→80×70 distinction and nonzero saved origins.

`spockGraphicsRemove` validates the committed screen rectangle while excluding
the sprite, then unlinks it and marks its saved image for restoration. A pending
move does not replace that removal rectangle. It returns `{sprite,events}`;
an absent ID returns null. Normal validation returns the ordered original
events. Removal preserves the background's pending flag, matching47:0406.

The adapter regression replays all1,517 existing original Background cases,
including192 direct/excluded requests,56 saved-storage/move profiles and the
five source layer orders. It also checks that save/draw callbacks see committed
figure extents and that removal uses committed rather than pending bounds.
These are geometry, bookkeeping and callback proofs; native raster, palette,
sampling and full-scene audio/cadence remain separately qualified.

The same saved-copy fixture also executes144 complete original
`47:0406` RemoveSprite calls, including nested validation and49 unlinking.
Their ordered callbacks, all retained/removed sprite flags, pending state and
final list order match the adapter. This independently checks cleanup behavior
beyond simply replaying the excluded ValidateRect service.

## Art selection and cleanup

`spock_art_selector_oracle.py` executes actual framework6 selection over the
original52 search paths and class flags in72 profiles. At8bpp, local Spock
color artwork selects SICT32517 and shared artwork selects the SICT art file
`ST_SVGA.DLL`; masks select MICT/`ST_MASKS.DLL`. Choosing between equal-depth
QICT/SICT resources by decoded dimensions would change artwork. The explicit
resolved-class and existing-file services are recorded in the fixture; native
DIB/DDB realization is a separate boundary.

Bank construction draws each full mask DIB into the color frame's destination
rectangle. The unequal source masks3230 (15×13→12×13),3237
(11×13→11×11),3258 (25×26→25×25) and3301 (27×55→26×55)
therefore require actual GDI resizing, rather than cropping the extra pixels.
Bank1 also mirrors every cached head color/mask frame before later actor
mirroring. Exact resampling and indexed AND/OR composition require their own
native proofs.

`spock_cleanup_oracle.py` executes all five prop destructors and the Drop
destructor in56 states. An attached prop with an existing background sets the
figure's DA/suppress flag to1, calls RemoveSprite, calls Validate, then writes
suppress0. Flower and lyre pass drawExcluded0; Horta, Poof and Nomad pass1.
Nomad's final excluded drawing can therefore consume lamp randomness. Drop
deletes its scanner first, then Flower, then Poof, independently of list-head
order. Source child bank/path pointers are zero and scanner teardown is a
declared non-drawing service in this bounded destructor proof.

```sh
node tests/startrek-spock-native-layout.mjs
```

```sh
node tests/startrek-spock-background.mjs
PYTHONPATH=/path/to/unicorn:tools python tools/spock_saved_copy_oracle.py \
  ORIGINAL --output /tmp/spock-saved-copy.json
```
