# Spock greeting, salute and Nomad source qualification

These helpers recover original action0 (`8:0e05`/`0f18`), action1
(`8:12a1`/`13e6`) and action12 (`7:2f44`/`32f5`) from the hash-qualified1992
Windows module. They are separate from the old fixed animation loop and remain
inactive until the complete source director and compositor use them.

`spockGreetingCreate/Step` reproduce the1001 cue, arrival/departure requests,
seven arm positions, 250/500ms pose clocks and the3930ms speech deadline.
`spockSaluteCreate/Step` reproduce the1503 cue, five lift/lower stages, the
random pause and one-in-six departure. The salute changes arm slot3, bank5;
it is not a head animation. The constructors' legacy `scan` request means
original5:2985 mirror/facing change, not starting the scanning encounter.

`spockNomadCreate/Step` reproduce the arrival, nested scanner, entry/exit and
1912 quote gates. The callbacks passed as a fourth argument run nested actor
construction, path initialization, motion, jitter and scanning at their actual
call sites. `spockNomadGraphStep` supplies the qualified scanner, path and
Nomad primitive callbacks in that order with one shared random stream. The
outer constructor's nested actor constructors are still explicit contracts;
the separate constructor qualification is owned by the unified director.

The Nomad helpers preserve two independent sources of randomness:

- `4:3343` chooses two anchor-relative jitter offsets every strict180ms gate.
- `4:344c` chooses five lamp colors on an actual drawing call after the strict
  300ms gate. Each lamp uses a coin and, conditionally, a color draw. Lowcolor
  output consumes a further coin for each lamp. Drawing therefore affects the
  next encounter and must follow the original drawing invocation order.

`spockNomadPathStart` uses the original5-pixel spacing, amplitude75 and one
sine wave; ordinary released props use10-pixel spacing. The path leaves the
current point untouched after completion. `spockFlowerStep` separately ports
`4:1801`: delayed growth, shrink and centered bounds. Its ordinary updates
advance the source frame twice; the initial growth pause advances it once.
The growing-prop constructor and procedural drawing remain separate work.

The Nomad uses full shared bitmap3006,54×208. The original requests quarter
width/height as **insets on both sides of the destination rectangle**, then
DrawImage scales the full source into28×104. It does not crop away the head
and feet or resize to13×52. Lowcolor uses3310. The synthetic native coordinate
assay in `tools/data/spock-nomad-sampling.json` independently recovers color
and mask axes for this direct DrawImage path. It does not qualify the original
master-palette realization or a complete native body composite.

The original arithmetic runs in bounded Unicorn memory with interrupts,
unresolved calls and instruction/ABI overruns rejected. The tools never load
an original executable through the host operating system and do not play audio.
Imported sound-database data has its own explicitly allocated segment, retaining
its additive NE offsets. Graphics, sound lengths and transport requests are
recorded contracts rather than silently simulated Windows behavior.

The committed fixtures cover108 outer constructors and2,699 individual or
trajectory update states;1,583 Nomad/path/drawing/growth states; and3,355
combined callbacks across12 completed Nomad trajectories. The combined run
executes original7 and4, including the actual scanner and integer sine, with
one explicitly requested draw every other50ms callback. This qualifies the
shared RNG and readiness under that supplied call schedule. Windows host
cadence, native dirty-region draw counts, full native pixels and original audio
latency are not established by these fixtures.

Run the ordinary JavaScript regressions:

```sh
node tests/startrek-spock-greeting.mjs
node tests/startrek-spock-nomad.mjs
node tests/startrek-spock-nomad-graph.mjs
node tests/startrek-spock-path.mjs
```

Set `AD_STAR_TREK_SOURCE` to the original expanded media to regenerate the three
optional `test_spock_greeting.py`, `test_spock_nomad.py` and
`test_spock_nomad_graph.py` comparisons. The hash-qualified original source is
required; native media, VM disks and captures are not stored in this repository.

## Growing flower and dropped-tricorder effects

`spockFlowerCreate/Release/Step` reproduce the original3302 flower's baseline,
facing-dependent mirror, three-second growth pause, shrink and completion.
Release resets the frame/direction while retaining the existing timer. The
constructor's visible44×60 bank is centered at `(x+facing*64,y+70)`.

`spockPoofCreate` reproduces the original15-position expanding cloud and three
procedural head symbols from the literal position/size/type tables. Its
constructor calls `5:29d2`, which generates an irregular40×40 cloud from black
horizontal spans on white and consumes80 draws from the Spock random stream.
This helper is also used by the phaser target; treating it as a static bitmap
changes subsequent encounters. `spockCloudMaskCommands` exposes its ordered
pen/fill/line requests for arbitrary supplied bounds and canvas bounds. The
original integer and x87 square-root/conversion instructions execute in the
oracle with control word`0x037f` and tag word`0xffff`.

The Poof constructor initializes the shared40×40,100-pixel-chunk XDissolve and
requests two initial steps. `spockPoofStep` subsequently advances the original
callback counter, white-mask reset, dissolve request and movement. Its return
value establishes readiness; there is no invented effect duration. The shared
XDissolve raster primitive is qualified separately. This oracle records its
calls and does not claim native rendered dissolve pixels.

`4:275f` advances head symbols and moves their80×70 region over Spock;
`4:281f` hides them beyond the viewport. Earlier `poof-hide`/`poof-show` event
names were provisional and are corrected to `poof-next-symbols`/`poof-hide`.
The procedural symbol helper records the original ovals, lines and points.
The cloud composition records the original ordered SRCCOPY /`0x00b8074a`/
SRCCOPY GDI requests, with logical canvases1=target,2=template,3=scratch.
Native ellipse/line endpoints, brush realization and ternary-ROP pixels remain
separate qualification work; these commands are not presented as a native
whole-scene pixel comparison.

`spockDropGraphStep` now calls the actual scanner, growing flower and Poof
helpers inline. Its source oracle executes4,7 and the shared random arithmetic;
4,358 callbacks across six completed trajectories agree, including readiness,
reply hold, pickup and direct bank/image write order. It starts from explicit
post-constructor actors/RNG; constructed cloud geometry is cached and native
dirty-region drawing is excluded. Separately,366 constructor/control/graphics
request states and48 cloud profiles reproduce the original arithmetic. The
helpers remain inactive until the unified compositor consumes their requests.

Additional regressions:

```sh
node tests/startrek-spock-cloud.mjs
node tests/startrek-spock-effects.mjs
node tests/startrek-spock-drop-graph.mjs
```

## Phaser placement and carrying the phaser

The director's former `flowerReady` contract is the phaser placement test at
`8:1640`. `spockPhaserPositionReady` returns true while Spock is absent. When
present, it rejects the exact previous phaser-construction point and requires
150 pixels of space on the facing side. The phaser constructor saves that
point at `8:19eb–1a02`; its original data14 starts at `(0,0)`. The modern director
accepts `phaserPositionReady`, retaining `flowerReady` only as a compatibility
alias.936 executed-source predicates cover equality, signed boundaries and
both viewport origins;329 director cases verify alias compatibility.

Action11 uses the original walking controller plus a carried phaser, rather
than being identical to ordinary action6 walking. Its extra branch sets arm
slot5/frame2 and attaches the pre-mirrored head-bank frame8 phaser to slot9.
Arm and phaser rectangles depend on the **already updated** head and arm
rectangles. The branch adds50ms to each eligible callback and acknowledges its
one-time quote when Spock crosses the original facing-dependent screen-third
gate. The source also blocks walking while drawing is blocked.

`spockWalkPhaserGraphStep` executes the qualified pose/table helpers before
those direct image, bank and rectangle changes. Its oracle executes the actual
8 controller and1/4/5 figure functions with original bitmap frame dimensions.
1,924 callback/figure states, including six completed trajectories, agree for
all ten part banks/images/rectangles, the union bounds, shared random state and
request order. Transport and audio remain explicit contracts; this is a source
composition proof, not a native GDI or whole-module transport-RNG comparison.
The existing664 ordinary walking cases retain their results.

```sh
node tests/startrek-spock-phaser-ready.mjs
node tests/startrek-spock-walk-phaser.mjs
```


## Walk construction and constructor callbacks

`spockWalkCreate` executes the recovered6/11 factory behavior: original
walking/intro tables, pattern choice, placement, ordinary round selection,
edge-spawned500-round action11 and quote1004/1200. The master deadline is
retained. The remaining target field preserves the original doubled-current-X
arithmetic, and the action11 discarded coin/right-minus-right branch is
preserved rather than simplified into a different random sequence. The
boundary margin is39, derived from the original3276 bitmap width59.
330 original constructors match all fields and the copied-table hash, including
sound-load failure, synchronous playback, viewport offsets and nonzero caller
stack patterns. Original allocation zeroes heap objects; caller stacks are
not assumed to contain zeroes.

Greeting and salute constructors accept optional `mirror`, `place` and
`loadSound` callbacks so the unified caller can apply actual shared-state
changes at their original call sites. `spockGreetingStep` likewise accepts the
placement callback before its first pose. The Nomad constructor accepts those
placement/sound services in addition to its nested actor services. The advanced
constructor fixtures execute original5 mirror/placement arithmetic and failed
sound loads; the older explicit-service mode remains available for independent
controller tests. A null/failed sound load stays silent.

```sh
node tests/startrek-spock-walk-ctor.mjs
```

## Flying lyre

`spockLyrePropCreate/Start/Step/Hide` recover `4:0d49/10c2/11c0/13af`.
The26×55 bank7/frame1 lyre follows the original10-pixel path spacing,
75-pixel amplitude, random one/two-wave path,45ms gate and pass counter.
Intermediate passes are linear; the final approach eases. After a completed
intermediate path the source skips point0 of the replacement path. Hiding
preserves the timer, pass and path state. No replacement fixed-duration flight
is used.

The original `4:1100` compares two stack locals **before initializing them**.
The portable implementation requires an explicit direction for the primitive.
The graph's default `toward-target` policy chooses the sign of destinationX−
sourceX. This is a compatibility choice, supported by one observed native
right-to-left constructor, not an original-defined endpoint rule. The native
case compared heap/stack selector values and chose−1; the private arithmetic
emulator's different selectors would have chosen+1. Fixtures therefore test
both explicit signs as inputs and never infer native direction from emulator
addresses. See `star-trek-lyre-native.json` for the observation and its limits.

`spockLyreGraphCreate/Step` call the actual prop initialization/update at the
original outer actor call sites. Prop initialization consumes its random draws
**before** the phrase-row/head-turn choices. The shared-stream constructor
fixtures cover216 cases; the graph covers13,446 callbacks over18 completed
trajectories, alongside5,436 primitive states and18 completed primitive paths.
The original constructor placement/mirroring, phase/readiness, request order,
phrase timers and direct figure writes are tested. Native dirty-region counts,
bitmap composition and exact host callback cadence remain outside these proofs.

```sh
node tests/startrek-spock-lyre-prop.mjs
node tests/startrek-spock-lyre-ctor.mjs
node tests/startrek-spock-lyre-graph.mjs
```

The corresponding optional Python tests regenerate the comparisons from the
hash-qualified original media. The graph fixture is compressed JSON; raw guest
memory, images, executables and disk clones stay outside the repository.
