Mission and Spock composition recovery
=====================================

`tools/adstartrek_actors.py` reads the original 1992 Windows NE segments and
relocation chains. It does not load or execute the original programs. It rejects
binaries whose SHA-256 differs from the supplied release. Both the full importer
and `adstartrek.py --metadata-only` attach the resulting `actorData` to the two
module manifests. The standalone exporter can reproduce the same data:

```sh
python tools/adstartrek_actors.py /path/to/expanded/original/media
python -m unittest discover -s tests -p test_startrek_actors.py
node tests/startrek-actors.mjs
```

Mission
-------

The previous bridge geometry was proportional to the browser window and enlarged
Kirk by 1.4. The source instead uses original-size components and coordinates
relative to the center of the screen. The recovered tables restore the missing
legs and planet displays as well as the original bridge backdrop.

* `17:0000–06c9` initializes 36 ten-byte polygon records in segment64. Each record
  contains an XRGBColor pointer, vertex count, and point-array pointer. The point
  arrays are segments74–85. `17:090e–0948` selects twelve polygons for depth8,4,
  or1. The browser uses the depth8 RGB words; it does not recolor the artwork to
  match the limited VGA16 palette of the native baseline.
* Original bridge displays3480/3481 use segment63's first two points. The
  Enterprise display uses segment66 positions and segment67's `[1,0]` frame map;
  its default logical frame1 therefore draws bitmap3490 at `(centerX+221,
  centerY-219)`, not at the alternate bitmap3491's position.
* Kirk's torso3430 uses segments86/87; head3450 uses88/89; arm3400 uses60/61;
  legs3560 use71/72. The generic placement code `20:0240–02df` zero-bases the
  image rectangle and offsets its **top-left** by screen center plus the table
  point. At640×480, the torso's first position is `(283,155)` and the legs start
  at `(265,270)`.
* Scotty's Jefferies-tube backdrop is another literal initializer,
  `46:0211–11dc`, writing63 polygon records in segment107 from point arrays
  108–127. `46:1810–18f0` selects21 records: depth4 first, depth8 second, depth1
  third. Torso3330, sleeve3340, arm3350 and head3360 use segments99–106 and are
  separate original-size components, including the head's `[3,4,2,1,0]` frame
  map. The previous enlarged face floating beside a guessed tube is removed.
* Console sound slots come from segment93:0018 through the original sound
  table at DS:0432 (`22:080a–0846`):1107,1108,1105,1106,1104,1102,1103,1110.
  `22:304d–3182` waits on the timer and sound-device busy state, selects a random
  slot, and advances a short burst phase. Initial pause is3–24seconds; phase0
  schedules1.5–12seconds. The renderer uses this structure instead of tying1107
  to every camera cut. Original PRNG values and native audio-device latency are
  not emulated. Unmapped dialogue stays unbound.

Spock
-----

`5:0256–0323/0696–06c4` loads the eight sprite banks in the order exported as
`banks`: head3200, mirrored head3200, body3215, shirts3220, hands3230, arms3245,
legs3270, props3300. Drawing `4:012e` visits part slots in ascending order.

`5:232b–2497` obtains a frame's rectangle, zero-bases it, and subtracts the
integer half-width and half-height from the actor anchor plus table point.
Spock's points are therefore **part centers relative to the head center**,
unlike Mission's component top-left coordinates. This distinction fixes the
previous guessed limb joins and avoids subpixel destinations for odd-width
raster artwork.

`5:24a4` reads slot-major bank, frame and center tables. Bank`-2` hides a part;
`-1` leaves a value unchanged; center`(-100,-100)` leaves the position unchanged.
The renderer resolves preceding columns before drawing an arbitrary frame,
including hidden parts. These are not strips of complete-character bitmaps.

The exported data includes the seven-part standing/scanning pose and nine head
variants (`5:2815`), three bending poses (`5:26ad`), and seven multipart sequence
tables from segments7/8. Lyre, mind-meld, phaser and walking drawing now use those
original component/offset tables. The phaser's four seven-entry aim sequences and the dropped tricorder's
24-entry frame-selection table are also literal. The latter depicts the device
falling to the floor; it must not be used as firing poses. The phaser controller
loads1902 (`8:193d`); the drop controller loads1909 (`7:26e6`) and plays it at
`7:2c6c`. The prior1909-to-flower association was incorrect and has been removed.

The lyre's phrase matrix at DS:071a is **five rows of eight words**, proved by
`7:21bf–21da` multiplying the row by16bytes. It is not four rows of ten. Each row
terminates with`-1`. `7:1bae–1c67` loads slots1506/1507/1508 and records phrase
lengths3010/1580/940milliseconds. `7:21fb–2289` adds100+rand()%150milliseconds,
plays the corresponding slot, and advances its phrase. The renderer now plays
that original phrase order once per visible lyre event. Tests check the first
row, the eight-word stride, pause boundaries, and prevention of replay on
successive render frames. Host audio was muted during visual verification.

The dedicated phase probe runs `7:1f11` in bounded Unicorn memory with a
reconstructed constructor object, original phrase tables and original arithmetic.
Only source segments1/7 may execute; graphics, prop movement, timer and sound
services are trapped. Unknown calls and interrupts fail. It starts after prop
arrival and deliberately does not claim to emulate the whole Windows module:

```sh
python tools/trace_spock_controller.py /path/to/original/media --phrase-row 0 --output /tmp/spock-lyre.json
python -m unittest discover -s tests -p test_spock_controller.py
```

With seed1992 and a10ms injected clock, row0 plays1508/1508/1506/1508/1506 at
1620/2770/3830/6980/8040ms. This is a logic probe, not a guest AV recording.
The175ms timer at `7:2006` advances on180ms ticks in that probe. Before the
phrases, the source visits poses0/5/9/10/11/10/9 followed by two lyre-table
frames; afterward it reverses to9/10/11/10/9/5/0. The browser now follows
this pickup/set-down order at the original target cadence and keeps the longer
phrase rows visible until their set-down finishes. The independent bending
pose columns hide absent legs; they must not inherit the standing-leg slot.
Tests execute all five original phrase rows when the optional Unicorn package
and original media are available.

Remaining fidelity gaps
-----------------------

The native Windows captures are startup samples, not complete behavior proofs.
The renderer still uses reconstructed170/180-second encounter/camera schedules;
it does not execute the original high-level state machine. Spock's transport,
prop trajectories, walking speed, encounter selection and complete Nomad/Horta
reactions remain approximations. Mission's episode selection, actor timing,
blinking and console-light state transitions remain reconstructed. Its main
viewscreen now uses the original polygon geometry and color banks; browser
polygon edge rasterization differs from Windows GDI's bitmap/mask operations. The new source tables establish geometry, component membership
and specified sound bindings; they do not justify claiming complete port fidelity
or an exact audiovisual match. Native HMP audio omits idle periods and must not
be aligned with video by treating its sample offset as wall time.

Next source work
----------------

The Mission main viewscreen frame is now recovered reproducibly by
`tools/admission.py` and included by both import paths as `missionSource`.
`22:32da–3497` paints four polygons from DS:0214/023a/0286/0260. The depth
banks are1/4/8; the eight-bit top and sides are RGB31/31/31 and the bottom is
RGB63/63/63. `22:3193–32a7` preserves and centers the640×480 reference
rectangle; `22:34d8–35eb` transforms points, and the content clip is exactly
`(106,75)–(536,318)`. The old invented brown bevel and blue outline are gone.
The five red/black/gray console shapes come from DS:0166–020c. The source
flips the image and mask horizontally at `22:2639/271f`, then places copies
at the opposite edge in `22:2f03–2fe2`. Browser polygon edges still approximate
the source's GDI raster/mask boundaries; these are not native extracted bitmaps.

Nomad's movement and blinking now follow `28:019e–0585` and `28:058f–0737`.
It enters from either side with the original54×208 bitmap, moves four pixels
only when `now > deadline`, then sets `deadline = now +25ms`. The source does
not integrate a continuous speed or catch up skipped ticks. Its vertical motion
uses the literal16-value DS:02fc wave and an eight-pixel horizontal pitch.
Factory0 passes the full fitted frame (`22:1974`), so Nomad walks across the
foreground bridge, not inside the viewscreen. It keeps its native bitmap size
when the vector frame is fitted to another aspect ratio. The entry predicate
requires the entire rectangle strictly inside that full frame; the exit predicate
excludes boundary contact. Five lamps use original
DS:031c/0330 rectangles and DS:0344 colors on300ms deadlines. This corrects the
old stationary, arbitrarily scaled Nomad cutout. Factory0 randomly inserts the
robot in front of or behind the console assemblies (`22:1923–1974`,
AD_MOD `47:0373` with DList InsertFirst/InsertAfter; drawing traverses GetLast/
GetPrevious at `47:0819–08a1`). The surrounding reconstructed
camera sequence is still a separate limitation.

The same bounded probe has a `--nomad` mode that executes the actual28:019e
controller plus class24 sound/clip logic. The private object fields come from
original initializers; Sprite adapters reproduce inspected AD_MOD methods
`51:0427/05c1/0665`. With a20ms injected clock, seed1992 enters from the right,
plays1500 at200ms and1304 at2600ms, exits and reports Done at7480ms. Seed42
enters from the left, plays1306 at2520ms, and finishes at6960ms. The checked-in
small geometry fixture records every source update for both cases; browser
movement/clip phases match all724 samples. The probe does not execute rendering,
lamp random consumption or other module actors, and its sound events are not
an audiovisual synchronization claim. Runtime dialogue scheduling remains
pending the complete camera/episode integration. Probe fixtures explicitly record the factory
bounds supplied to each controller; using the inner viewscreen bounds for Nomad
would be incorrect even if its isolated arithmetic were reproduced correctly.

```sh
python tools/trace_mission_closeup.py /path/to/original/media --nomad --seed 1992 --output /tmp/nomad-controller.json
```

The second complete bounded encounter probe is Botany Bay (`--botany`), original
`5:018c–0536`, using factory9's inner bounds `(106,75)–(536,318)`. Although the
code consumes a direction random draw, `5:0269` explicitly clears AX afterward,
so this flight always moves left to right. It uses original194×59 image3007,
a32-value DS:0060 wave, randomized altitude, four-pixel/25ms steps, and a1000ms
voice tail. Seed1992 starts at `(-88,219)`, plays1500 at1680ms and1304 at4080ms,
and reports Done at7240ms with the20ms probe clock. Three seeds exercise the
forced heading. This metadata/controller proof is exported, but the browser's
remaining fixed movie has not been replaced with this episode yet.

The Planet Killer controller is also executable with `--encounter planet-killer`
(`9:01dd–0726`, factory11, bitmap3005). Its initializer chooses an image-relative
effect target inside `(71,26)–(187,26)` with `27:009b`; both random draws matter,
including the zero-height Y draw. With seed1992 the relative target is `(173,26)`.
The20ms probe emits1007/1301/1302/1906/1906/1906/1906/1304/1300/1901 and finishes
at52100ms. Slot4 is expanded by `24:05bf–0678` into four additional slot31 cues
(1906), after which normal timeline spacing applies. During slot16/1901 the
controller requests master-rendered beams via `+014a`; source `22:1757–1784`
dispatches those effects. The probe records an active request at25400ms with
absolute target `(380,248)`, cleared at26840ms. The beam renderer itself is
outside the probe and remains unported. These are controlled source-controller
results, not a claim that the browser already reproduces this encounter.

The shared original flight-path generator `4:0000–05ac` is now transcribed as
pure integer math in `tools/admission.py` and the browser's `firstMissionCurve`.
It builds truncated Q16 Bernstein weights using `11:0000/00fd`, reverses those
rounded tables for the latter half of the cubic, then adds0x8000 before extracting
integer coordinates. Negative source coordinates receive the original one-unit
decrement; replacing this with a floating-point Bézier would alter pixels.
The final endpoint is written by the caller (`40:0320–033c`). Five isolated
original-code curve fixtures cover817 points, positive/negative coordinates,
and power-of-two/non-power-of-two step counts. Python matches all817; the
browser's cached255-step generator matches all768 points in its three256-point
cases. The Romulan caller uses controls `(50,253)/(321,253)/(321,244)/(592,244)`
in one controlled source run. This verified math is available for the remaining
flight controllers; it does not activate another guessed episode movie.

```sh
python tools/trace_mission_closeup.py /path/to/original/media --curve-input /tmp/controls.json --output /tmp/curves.json
```

Curve input is a JSON list of objects with four `controls` points and a `count`
from1 through255. The original generator executes in private memory; scratch
XHandle adapters follow the inspected AD_MOD `20:0a24` virtual-method table.
Instruction/time/memory budgets, unknown-call failures and interrupt rejection
remain enabled. No Windows API or host graphics/audio service executes.

The Romulan (`--encounter romulan`, `40:018b`) and Klingon (`--encounter klingon`,
`23:018b`) flight controllers now execute in the bounded probe as well. They
select two random endpoint heights, construct256 quantized curve points, and
sample them by elapsed time over the voice timeline plus2000ms. Romulan can
reverse horizontally and flips its image/mask; Klingon explicitly assigns the
right endpoint first and the left endpoint last. Both use the original ship
voice pool and optional slots18/19/6. Three regressions cover an ordinary
Romulan flight, a reversed/flipped flight, and the negative-coordinate endpoint
of a Klingon flight. Rendering and the global director remain outside the probe.
These controllers are metadata/oracle support until runtime integration is ready.

Mission's range helper is also unusual: `27:0014` computes `(rand() <<16) % bound`,
whereas scaled choices use `floor(rand()*count/32768)`. Nonpositive range inputs
return0 without advancing the generator. Treating these as interchangeable
changes timer offsets and subsequent choices. Pure Python/browser helpers match
27 original-code cases, including the always-zero result for bounds32768/65536.
The original LCG is `seed = seed*0x15a4e35+1` modulo2^32, with output
`(seed >>16)&32767` from `1:041d`.

```sh
python tools/trace_mission_closeup.py /path/to/original/media --encounter romulan --seed 0 --output /tmp/romulan.json
python tools/trace_mission_closeup.py /path/to/original/media --range-input /tmp/ranges.json --output /tmp/ranges-result.json
```

Kirk has a separate one-in25 Nomad-presence flag at `15:0490–04b8`; it must not
be confused with the master's one-in-three forced return/1307 flag. The embedded
Nomad initializer at `15:060a–0669` receives the monitor rectangle with110
subtracted from its bottom, `(0,0)–(640,370)` for the native640×480 monitor.
Probe it with `--nomad --bounds 0 0 640 370`; explicit caller rectangles are
recorded in the result instead of being mislabeled factory0 bounds. Kirk's
completion and pose-readiness integration are being traced separately.

The Mission master update is `22:0ea2`; it polls Caps Lock changes at `22:0f2b`
and switches to reset state5. The initial camera is Kirk (`22:089b–08bd`).
Once the active controller reports Done, the next camera is drawn with weights
main viewscreen5/Kirk3/Scotty2; it rejects the previous camera (`22:137f–13d5`).
Kirk has a one-in-three forced return to the main screen. The source scheduling
records are exported but are not yet activated in the browser: the complete
pose/speech waits and fifteen episode controllers must be respected together.

Episode construction is `22:1860`: it chooses one of15 entries with computed
`floor(random*15)` and the jump table at `22:1b25`. The first two table entries
share a branch target but construct different classes:28 and12. The remaining
constructors are2/40/39/13/3/7/10/5/50/9/38/23/14. Main-screen encounters derive
from class24, whose `24:055b` loads a sound timeline rather than a general
animation opcode stream. Interpreting its cue slots as animation commands would
produce another inaccurate port.

Close-ups use a different shared scheduler, `26:081b–0c1d`. Kirk's shuffled
pool contains1303/1304/1305/1306, Scotty's1400/1401/1402/1403/1404. It selects
one or two cues, random initial offsets below15000ms, enforces at least the
previous cue's duration plus750ms, and adds a1000–5999ms tail with a5000ms
minimum. A forced Kirk return appends1307. Pose/speech waits can extend these
timers; treating their initially computed duration as an unconditional camera
cut is incorrect. With no sound device, the source instead picks5000 plus a
random value below10000ms. A private bounded probe executes the original
arithmetic and scheduler with trapped audio services and original PCM durations;
it does not play user audio or emulate Windows. Reproduce it with:

```sh
python tools/trace_mission_closeup.py /path/to/original/media --camera kirk --seed 1992 --output /tmp/mission-voice.json
python -m unittest discover -s tests -p test_mission_closeup.py
```

The probe executes Mission's own `1:041d` random generator after initializing its
actual DS:0798/079a state; it does not reuse the differently located Spock random
routine. Its regression cases cover both cameras, three seeds, forced1307 return,
and the no-sound-device branch. Initial cue identity/order and timer values are
verified; pose readiness remains outside this probe's scope.

The native30-second startup baseline remains on Kirk through its final frame.
The guest ran with an instruction-count clock, so host wall time does not itself
establish the source timer's cutoff. The next correction follows original
controller transitions instead of tuning the old28-second cut from that sample.

Spock's selector `5:1202` chooses among11 candidate actions, uses a20-entry recent
action history at data13:00c4, and applies action-specific rejection windows and
presence/direction constraints. The currently displayed170-second encounter
presentation remains reconstructed (with extra time for long lyre phrases).
The phase probe establishes one controller's internal order, not the complete
selector. Extending the same isolated probing technique to the other controllers
and selector is the direct next route to replacing the remaining fixed movie.

Brain Cells runtime edge poses also preserve the original GDI stretch sampler,
which differs from the loader’s body-bank reductions. Six native edge poses
match all 6,764 visible pixels; four direct Chromium renders additionally
match the full nonblack pixel union with no extra or missing pixels. The
source call path, formulas, frame hashes and reproduction commands are in
`star-trek-windows-comparison.json`. These comparisons qualify those poses;
the recording’s later persistent bottom fragments remain unresolved.
