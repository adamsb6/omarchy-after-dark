# Original Tholian ship controllers

`THOLIAN5` movement and `THOLIAN2:18a9`'s two ship phase machines are
translated separately from the web raster and scene wrapper. These helpers do
not yet establish complete scene fidelity or native audiovisual timing.

`tholianShipCreate(large, mode, rowFill)` creates the persistent ship state.
The original first ship begins with rowFill=1; the second begins with0.
The shared director supplies the original complementary diagonal-choice flags.
`tholianShipOperation` uses original segment5 entry offsets to identify the
qualified geometry operation. It preserves signed16-bit rectangle arithmetic,
strict boundaries, the half-speed diagonal steps, row changes, direction changes
and both diagonal turn procedures. Size changes preserve the current rectangle
until the following movement initializer, as in the original.

Original small geometry is46×46 diagonally and62×22 horizontally; large geometry
is55×55 and74×26. The caches are64×24/48×48 and80×32/56×56, respectively.
The recorded padding amounts are not image origins: each selected mode has its
own image/mask rectangle and flips. `--mode art` records the actual ordered
image, mask, offscreen, copy, pen-mode and flip operations for all12 combinations.
The initial right-side placement also preserves the original extra pixel.

`tholianShipPhase(director,index,callbacks)` uses persistent fields
phase/direction/counter/rowFill/diag/large/inactive/mode and shared rowCount and
maximumRows. Its callbacks are operation(offset,index,args), validate(),
play(cue) and warp(). The latter performs the original1001 cue and Enterprise
reordering. Callback order matters: validation can invoke original drawing and
consume the shared module random stream. The two ships have distinct post-warp
paths and the second has two additional horizontal phases.

The checked-in fixtures compare1,800 executed-source geometry cases,12 initial
placements, both real size presets and6,528 phase/guard cases. The phase oracle
supplies the segment5 query results and independently executes original segment2;
the geometry oracle executes actual segment5 code. This separates controller
sequencing from the drawing contract. All instructions run in private bounded
memory, with hash-qualified read-only originals and no Windows APIs or audio.

```sh
PYTHONPATH=/path/to/unicorn:tools python tools/trace_tholian_controller.py ORIGINAL \
  --mode branches --output /tmp/tholian-branches.json
PYTHONPATH=/path/to/unicorn:tools python tools/trace_tholian_controller.py ORIGINAL \
  --mode geometry --output /tmp/tholian-geometry.json
PYTHONPATH=/path/to/unicorn:tools python tools/trace_tholian_controller.py ORIGINAL \
  --mode art --output /tmp/tholian-art.json
node tests/startrek-tholian-controller.mjs
```

The oracle preserves Win16 calling conventions: PUSHFARCATCH returns with four
argument bytes removed (`AD_MOD45:0035`); Kernel55 Catch/setjmp has the same
four-byte Pascal argument. The module8 catchptr/catchpop and POPFARCATCH return
without removing argument bytes. Treating all four as generic C calls corrupts
callee-saved registers during image construction. Art profiles explicitly verify
color/color/mask/mask offscreen depths8/8/1/1 as an ABI regression.

Timeline mode invokes actual drawing at every *declared* validation and
reproduces original AddSprite/ReorderSprite insertion and reverse painting order.
Original Windows dirty-region selection and the blocking dissolve's wall time
remain separate contracts. A timeline that draws every sprite at every Validate
must not be called an exact native whole-scene random-stream proof. The optional
`--dirty` timeline instead executes literal AD_MOD47 validation and real base
Sprite setters/SavePart/RestorePart in a separate bounded original-code memory.

The master deadline API is also separate: `tholianDirectorTick(state, now,
callbacks)` preserves the source50ms ship,400ms blink,200ms palette and dynamic
Enterprise deadlines. A speed change configures both ships and validates each
in order, then returns before any other callbacks. Refresh prepares the cache,
initializes stars and validates before normal updates. Enterprise drawing is
requested on every normal callback; movement and phase progression have their
own deadline. Its director phases are0/2/3/100, not a generic movie timeline.

The master callbacks are control(),speed(index,slider),invalidate(index),
validate(),background(),stars(),palette(now),blink(),operation(offset,index,args),
play(cue),warp(),enterpriseMove(large,due),enterpriseDeadline(now),
enterpriseDraw(),removeEnterprise(),departure() and reset(now). Source geometry,
palette and background helpers implement these boundaries independently.
The departure returns zero after the original blocking dissolve request.
The complete scene-reset rebuild is an explicit callback boundary; it must
preserve original sprite/list operations and shared random draws.
`tholianDirectorResetTimers` reproduces original2:0000's deadlines, refresh flag,
16-bit clock seed and six-to-fifteen row limit; it does not reset shared rowCount.

Another6,656 executed-source cases compare every ordered master callback and
stored deadline, including all slider thresholds, refresh combinations, all
Enterprise phases and signed32-bit timer wraparound. Seven original timer-reset
cases separately qualify reseeding and row-limit draws. These controlled tests
supply original helper contracts and do not turn an all-sprites drawing adapter
into a native dirty-region proof.

`tholianDirectorCreate(now,viewport,slider)` qualifies the original constructor's
shared random ordering: timer/row-limit initialization, second-ship row-fill
coin, Enterprise's two direction draws and viewport-dependent placement draws,
then the second-ship diagonal coin. The first ship's two coins are complementary.
For640×480 this is nine draws. Initial list order is Enterprise, second ship,
first ship (forward), with the protected rectangle at Enterprise's original
position and web caches padded75 pixels on each side.

`tholianDirectorReset(state,now,callbacks)` preserves the source reset order:
both small-size/mode selections; remove both ships and validate; clear and blank;
place/reinsert Enterprise; choose complementary diagonals; position/reinsert both
ships; reset phases; reseed the timer/row-limit state; clear inactive flags.
Its callbacks are operation(offset,index,args),remove(index,flag),validate(),
blank() and add(index,afterIndex,rect). If no operation callback is supplied, the
qualified geometric helpers run directly. The reset retains counters, direction,
row-fill flags, Enterprise direction and shared rowCount. Placement and the
diagonal draw use the existing random stream **before** timers reseed from now.

Sixteen executed-source initialization/reset profiles compare four seeds and
four viewport sizes, including dimensions that suppress the original placement
draws. Every original RNG caller and its input seed is retained. Reset inputs
declare the normal phase3 preconditions (Enterprise already removed, refresh
clear), with deliberately nonzero counters/directions and shared rowCount7.
These are controlled state tests, not a claim that the constructor jumps directly
to the end of its scene. The bounded oracle also checks stack and SI/DI
preservation on every original call.

Literal AD_MOD47 dirty validation is independently qualified in
[star-trek-background-validation.md](star-trek-background-validation.md). The
full timeline's default all-sprites adapter remains a declared research contract;
`--dirty` connects the qualified actual mutation/validation bridge instead.

`--dirty --summary` records a SHA256 over every normalized callback state plus
phase-boundary samples: both ship controllers, both texture cursors, Enterprise
position/direction/phase, row counters, palette phase and the shared module RNG.
`tests/startrek-tholian-scene.mjs` runs the production wrapper without raster and
compares every callback through that digest, along with sampled states and
ordered sound requests. The checked-in500-second fixture covers10,001 callbacks,
all17 ship phases and one warp. It does not reach the subsequent departure and
scene-reset cycle; those boundaries have their separate source fixtures. The
source test regenerates a short prefix; a full
repeat is available with `AD_STAR_TREK_FULL_THOLIAN=1`. Long runs preserve clearly
incomplete summary prefixes if the execution session ends.

The callback interval is caller supplied. Original Win16 MODULE message2 enters
`7:01e4`; its normal path calls module virtual+8 at `7:0253` directly, without
an interval request. No GetInterval export exists in this module or AD_MOD. The
browser's50ms normalization is an explicit modern scheduling policy, while the
original After Dark host cadence remains outside this module-code proof.

```sh
PYTHONPATH=/path/to/unicorn:tools python tools/trace_tholian_controller.py ORIGINAL \
  --mode timeline --dirty --summary --duration-ms 5000 --output /tmp/tholian-scene.json
node tests/startrek-tholian-scene.mjs
```

The production `tholian_web` renderer now uses this controller and dirty-list
bridge, retaining indexed screen/mix/web-cache surfaces and fixed-size saved
sprite backgrounds. Palette updates recolor already woven pixels. Ship body
transparency stays distinct from opaque palette index0. The Enterprise uses the
shared original class33 front painter. The browser reuses its output canvas and
converts the indexed framebuffer only when dirty. Clear Screen First off retains
the existing opt-in desktop background behavior.

The original departure dissolve blocks its caller. The browser processes its
qualified pixel sequence in bounded400-pixel chunks at the declared50ms cadence,
suspending module callbacks until completion. This preserves responsive lock
input and prevents reset from overwriting an unfinished dissolve. Its duration
is a browser policy, not a measured original Windows duration.

[Native fixed-star evidence](star-trek-tholian-native-stars.json) independently
locates all25 fixed stars in the original640×480 guest frame. All325 opaque star
pixels match under the declared finite Cirrus gray-channel realization. Searching
all65,536 constructor clock seeds gives the unique seed38457, and the production
constructor plus star initialization reproduces all25 positions. This checks the
initial9-draw ordering against native output; it does not align subsequent host
callbacks or the full native scene. Regenerate it with:

```sh
python tools/compare_tholian_stars.py /private/original-frame.png \
  --output /tmp/tholian-native-stars.json
node tests/startrek-tholian-raster.mjs
```

Full-resolution color conversion uses a packed32-bit palette and reuses the
existing ImageData buffer. This preserves all logical RGB/alpha bytes, including
transparent desktop pixels, without per-pixel TypedArray.set calls or a second full-frame copy. An unaligned caller retains a byte-wise fallback. The0.4.14 production640×480
Chromium12-second frame is byte-identical before/after this optimization
(PNG SHA256 `d8f0c5607a4b70941784f0d75930f920301ffe4d1ee2a5d8bca80b411e46f785`).
A local warmed Node benchmark reduced1920×1080 conversion from176.12ms to1.37ms,
and2560×1440 from314.07ms to2.40ms. These measure color conversion on this machine,
not overall display FPS or native Windows timing. Reproduce with
`node tools/benchmark_tholian_palette.mjs`; CI asserts pixel/buffer correctness
without a machine-dependent timing threshold.

The [native ship-bank record](star-trek-tholian-ships.json) now separately
qualifies the two small color/mask reductions. Independent coordinate bit-plane
assays show that Windows uses different sampling for8bit color and1bit mask
targets. Reusing one map caused incorrect corners and diagonal details. The
importer uses only these measured sizes; unexpected reductions fail explicitly.
All3,480 RGBA pixels of both complete banks match a native Win16 probe using the
original bitmaps, original45-color palette and actual StretchDIBits. Original
RLE4 and a decoded BI_RGB twin agree. Separate original guest-frame samples
match all2,559 opaque pixels: both833-pixel horizontal views and893 diagonal
pixels at the recovered rectangle34,23..80,69. This replaces the older823-pixel
horizontal subset and its unqualified diagonal reduction. Other full-scene
clipping and native host timing claims remain separate.

`tools/reference_gdi_tholian_banks.c` is the exact probe source; its SHA256 and
input hashes are recorded. Compile it with the local Win16 research toolchain
and run it only in the isolated original guest, with the named read-only BMP/
PAL inputs on driveA. Restore each selected palette before destroying any DC.
The checked comparison reads its original binary output directly (unused mask
row-pad bits are excluded):

```sh
python tools/compare_tholian_native.py --prepare-media /private/original-media \
  --output-dir /tmp/readonly-bank-inputs
python tools/compare_tholian_native.py --bank /private/BANKREP.BIN \
  --captures /private/tholian-original-take
```

The paired-plane proof is not a proof of the complete Windows masked blit.
Original CopyPixelsMask applies SRCAND followed by SRCPAINT. Separate native
sampling can leave nonblack color beneath white mask bits (five pixels in each
small horizontal view and eighteen in the unflipped diagonal bank). Native
frames show those OR contributions, while an alpha PNG currently omits them.
The exported PNG retains the underlying RGB for research; the runtime needs
separate opaque color access and a qualified indexed compositor before claiming
those edge/background interactions. This remaining limit does not change the
measured opaque-body or independent-plane comparisons above.
