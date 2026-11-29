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
must not be called an exact native whole-scene random-stream proof. The next
qualification is literal AD_MOD47 dirty validation and master callback timing.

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
