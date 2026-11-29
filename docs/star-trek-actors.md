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

Kirk's procedural displays now execute the recovered source17 state machines
and source15 timer ordering, including the rare Tribble background. The original
opaque CopyPixels artwork is exported separately from masked actor sprites so
transparent PNG premultiplication cannot discard its hidden RGB. The source
oracle checks2,484 constructor/update states with full RNG state. A separate
native Cirrus256 recording qualifies all3,741 pixels across three unobscured
console panels after per-asset palette mapping; the Enterprise inset retains
24 reported RGB mapping exceptions. See `star-trek-kirk-background.json` for
hashes, reproduction steps and explicit limits. These conditioned-frame checks
do not establish whole-module clock or seed identity.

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

The Spock renderer still uses a reconstructed170-second encounter schedule.
Its transport, prop trajectories, walking integration, encounter selection and
complete Nomad/Horta reactions remain unfinished. The source-qualified selector
and walking component described below are not yet connected to that scene.
Mission's active source controllers and their separate native raster/clock limits
are described in the following sections. Native HMP audio omits idle periods and
must not be aligned with video by treating sample offsets as wall time.

Mission source controllers
--------------------------

The fixed180-second Mission movie has been removed. The active director now
keeps four persistent original weighted voice pools, selects cameras with the
original weights and previous-camera rejection, and waits on controller Done.
Shared26 runs before the active Kirk/Scotty actor, suspends the camera timer
while waiting for a speaking pose, shifts remaining cue times by the actual
delay, and restores the adjusted duration after the actor returns to idle.
Its420 original-code branch/boundary cases include strict time comparisons and
all request/ready/return modes. No native audio is played by these tests.

All15 original encounter IDs are active:0 Nomad,1 plant,2 red humanoid,3 Romulan,
4 Enterprise,5 energy hand,6 Amoeba,7 Tholian,8 green faces,9 Botany Bay,10 Space
Station,11 Planet Killer,12 Balok,13 Klingon and14 battlecruiser. Fifty-five
controlled source runs compare every one of69,105 browser updates against
original rectangles, phases, completion and audio events. The selector now uses
the original15-entry draw without retrying or substituting entries. Planet Killer's recovered controller and master beam
geometry/impact animation are active; native GDI line tie pixels remain a raster
qualification. The rare embedded Nomad during Kirk's close-up now uses the
source15 arrival/quote guards and the source28 movement controller (see below).
Original GDI raster edges,
the main starfield, procedural background effects and shared random consumption
outside the recovered controllers remain additional limits; whole-module seeded
or audiovisual identity is not claimed.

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
GetPrevious at `47:0819–08a1`). Its camera lifetime now follows the source
controller and sound timeline rather than a fixed12-second display window.

The same bounded probe has a `--nomad` mode that executes the actual28:019e
controller plus class24 sound/clip logic. The private object fields come from
original initializers; Sprite adapters reproduce inspected AD_MOD methods
`51:0427/05c1/0665`. With a20ms injected clock, seed1992 enters from the right,
plays1500 at200ms and1304 at2600ms, exits and reports Done at7480ms. Seed42
enters from the left, plays1306 at2520ms, and finishes at6960ms. The checked-in
small geometry fixture records every source update for both cases; browser
movement/clip phases match all724 samples. The probe does not execute rendering,
lamp random consumption or other module actors, and its sound events are not
an audiovisual synchronization claim. Runtime dialogue scheduling now uses the
same source timeline and controller completion. Probe fixtures explicitly record the factory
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
forced heading. This controller and its voice events are now active in the
browser director.

The Planet Killer controller is also executable with `--encounter planet-killer`
(`9:01dd–0726`, factory11, bitmap3005). Its initializer chooses an image-relative
effect target inside `(71,26)–(187,26)` with `27:009b`; both random draws matter,
including the zero-height Y draw. With seed1992 the relative target is `(173,26)`.
The20ms probe emits1007/1301/1302/1906/1906/1906/1906/1304/1300/1901 and finishes
at52100ms. Slot4 is expanded by `24:05bf–0678` into four additional slot31 cues
(1906), after which normal timeline spacing applies. During slot16/1901 the
controller requests master-rendered beams via `+014a`; source `22:1757–1784`
dispatches those effects. The probe records an active request at25400ms with
absolute target `(380,248)`, cleared at26840ms. This movement/voice/controller
and beam-request behavior is active and matches three full original-code runs.
The separate beam probe executes `31:0798/0967`: four1px RGB bands converge
from bottom origins centerX±trunc(width/8), with the origins offset horizontally
by−2/−1/0/+1. The colors from93:0074 are blue, white, yellow and dark blue.
Only the first beam adds the original22×26 impact sprite, frames4234/4235/4236,
cycling every150ms. Thirty-two source line records and104 original31 timing
updates match the browser's geometry and impact frame selection. The browser
draws integer Bresenham pixels with the final endpoint excluded; Windows GDI's
line tie/clipping pixels still require an independent native raster comparison.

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
of a Klingon flight. The active browser controllers additionally match all
updates from three seeds each, including a fourth reversed Romulan profile.
Klingon expands both Y endpoints outward while Romulan shrinks them inward;
treating their similar controllers as the same endpoint rectangle is incorrect.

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
recorded in the result instead of being mislabeled factory0 bounds.

The rare integration now passes6,276 executed-source cases for the two
independent one-in25 flags, console constructor RNG (including discarded
draws), arrival and quote clocks, image bounds and movement/speech guards.
Nomad starts only on the first eligible15.Time call, after26 initialized its
dialogue plan. It pauses while Kirk's source pose/blink predicate blocks it.
The null sound device passed by15 suppresses Nomad's normal playback while
preserving its general-pool cue plan and random consumption; Kirk separately
plays1912 and updates the original speech window. The null sprite insertion
pointer appends Nomad after Kirk's arm. There is no extra viewscreen clip.
The300×170→300×220 change is an offscreen background scratch-image allocation,
not movement of the consoles or a different stage layout.
`docs/star-trek-kirk-rare.json` records the exact scope: this is source-branch
qualification, not a native capture of the rare scene or whole-module RNG-clock
identity. Procedural background updates remain a separate recovery task.

Balok (`--encounter balok`, `38:01f2`) directly copies bitmap4243 and its mask
to the background once, rather than moving a sprite along a trajectory. The
original177×209 image is horizontally centered and bottom aligned within the
viewscreen. Its independently truncated half heights produce destination
`[233,110,410,319]`, one pixel below the nominal318 bottom. An image taller
than the viewport instead anchors at its top. Three bounded profiles verify
both placement branches, voice events and completion; seed1992 finishes at
47140ms with the injected original PCM lengths and a20ms probe clock. Rendering
still uses trapped canvas operations, so this establishes coordinates and state,
not original Windows raster equivalence. Balok's controller and voice timeline
are active in the browser director.

Several other encounters build scaled image banks with `37:0541`. Its rectangle
interpolation is now independently reproduced and compared against50 original
rectangles across three banks. Each endpoint subtraction wraps to signed16 bits;
interior division truncates toward zero. The endpoints are copied unchanged.
These details matter for negative coordinates and differ from rounding a
floating-point interpolation. `--rect-input` accepts a list of
`{start,end,count}` records; this probes geometry without qualifying the Windows
stretch sampler that eventually creates the image pixels.

Space Station (`--encounter station`, `50:0213/06a2`) now executes the full
original initializer and37 image-bank preparation in the bounded probe. Its
browser controller matches all4,295 updates from three seeds, including the
48 atomic preparation steps and following completion call,12 growth rectangles,
256 path points, audio events and Done. At a20ms probe clock, preparation ends
at980ms; its duration is counted in updates rather than a fixed millisecond wait.
The2-second zoom uses the original29×19 through175×118 image bank, then keeps
the full-size image for the remainder of its flight. Two27:012b Q16 linear
segments construct the path; the caller explicitly copies their junction/end
points and aligns the first12 top-left X coordinates with AND0xfff8. Generic
floating-point tweening would miss this8-pixel stepping.

Both import paths derive eleven smaller PNGs from original3004 and reuse3004
for the final full-size frame. They use the runtime GDI stretch sampler already
qualified by Brain Cells native comparisons, with matching image/mask sampling.
The Space Station banks themselves still need an independent native raster
comparison across these larger reductions; source geometry/controller fidelity
does not establish that broader pixel claim. No canvas resize or newly painted
replacement art is used during playback.

The camera chooser itself is also executable through `--camera-input`, a list of
`{seed,previous,forcedReturn}` records. It runs the original master update in
cleanup state5 with no live encounter, trapping heap/canvas services and omitting
the separately audited ambient update. Thirty regression profiles check all
three previous cameras, five seeds and both forced-return branches, including
the resulting random state. Rejected previous-camera choices consume another
draw; forced return chooses the viewscreen without consuming one. These are
chooser proofs, not whole-module seed or camera-timing equivalence.

The Mission master update is `22:0ea2`; it polls Caps Lock changes at `22:0f2b`
and switches to reset state5. The initial camera is Kirk (`22:089b–08bd`).
Once the active controller reports Done, the next camera is drawn with weights
main viewscreen5/Kirk3/Scotty2; it rejects the previous camera (`22:137f–13d5`).
Kirk has a one-in-three forced return to the main screen. These camera and
pose/speech scheduling rules are now active; the missing encounter controllers
are listed explicitly above instead of being represented by a fixed movie.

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
verified. `--voice-tick-input` separately executes420 controlled runtime cases
with source readiness modes supplied as inputs. Kirk's own readiness/pose
instructions are qualified by its dedicated actor probe.

The native30-second startup baseline remains on Kirk through its final frame.
The guest ran with an instruction-count clock, so host wall time does not itself
establish the source timer's cutoff. The active browser now follows original
controller transitions instead of a28-second cutoff inferred from that sample.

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

The green-face encounter (`--encounter green-face`, original `10:01db–0550`)
paints accumulating masked copies, rather than animating one floating head.
Each update chooses one of bitmaps4240–4242, a scale from1/4 through8/4,
and a random point within the viewscreen. The destination starts half the
**unscaled** image width/height above and left of that point. Its eight discrete
sizes use the GDI stretch sampler and21 derived banks; the three full-size
banks reuse original art. Four complete original-code traces qualify2,327 update
states and the permanent stamp rectangles, chosen frames, cue events and Done.
The value2000 (`10:01cd`, read by24:0402 and22:1544) is the signed starfield
velocity divisor, **not a2000ms delay between face stamps**. `49:02f4–0348`
divides elapsed time times star velocity by that value; `22:1553–15fd` separately
suppresses stars when its absolute value reaches1000. The port's former
two-second stamp throttle was therefore removed. A dense20ms trace proves2,249
stamps through Done; a persistent canvas appends each stamp once, avoiding
quadratic redraw work as the screen fills. The original
Windows host/device callback cadence and arbitrary scaled bank raster pixels
remain separate native qualifications; these traces execute the encounter at
explicit call times, not the complete original master.

Melt arithmetic is now independently reproducible with
`tools/trace_mission_melt.py`. Its hash-qualified AD_MOD46 code produces620
checked gray values and670 checked paint operations across50 complete masks.
The original effect paints opaque nested rectangles, with random viewport and
brush origins from **AD_MOD's separate LCG**. Rectangle compensation preserves
the device rectangle while changing brush phase. `tools/mission_melt.py`
reproduces these commands, including float32 intermediate stores around the
square-root gray calculation. This does not yet qualify Windows monochrome
brush pixels or activate the Enterprise dissolve; opacity fading is not an
implementation of that original mask.

The shared movement object in Mission segment6 has also been recovered in
`tools/mission_motion.py`, with an independent bounded oracle in
`tools/trace_mission_motion.py`. All7,212 executed-source states and random
states match across normal/fast modes, negative coordinates and repeated target
changes. This is a two-stage, integer-filtered random walk: travel time comes
from Manhattan distance, followed by the original fractional interpolation and
capped follow filter. It now drives the active Amoeba encounter; the remaining
controllers and their rendering are not claimed complete. The
fixture preserves full-state sequence hashes and selected readable states;
optional original-media tests regenerate every state independently.

The Amoeba (`--encounter amoeba`, factory6, original `3:0258–0e66`) now runs
its full preparation, growth, motion, pulse, voice and completion controller.
A constructor draw chooses whether to flip the original image and mask before
stretching. Twelve banks grow from18×15 to112×92, plus a115×94 pulse bank;
the final two alternate every300ms after a1500ms entrance. A ten-step integer
line moves the growing image from the viewscreen center to its initial motion
point. Segment6 supplies the subsequent filtered random motion. Both the rare
normal-follow mode and common fast/raw mode remain distinct; fast mode is
selected on seven of eight draws. Fixed episode cues, including the four-part
1906 expansion, precede/interleave general-pool cues using the original draw
order. Three complete bounded runs qualify all5,000 update rectangles,
phases, cue events, completion and final random state (26.08s,30.26s,43.60s).
Twenty-three derived banks preserve flip-before-stretch order. Native arbitrary
GDI stretch pixels and full Windows callback timing still require independent
qualification; the original arithmetic is no longer a guessed motion loop.

Tholian (`--encounter tholian`, factory7, original `7:0258–0e35`) now follows
its own initializer and controller. It grows through twelve banks from10×9 to
60×54 over1500ms, moves with segment6's normal followed position, then cycles
three original image/mask pairs every100ms while preserving their different
sizes (60×54,50×55,47×54). Five complete source runs qualify7,175 update
rectangles, phases, cue events, Done and final RNG state. Seeds3 and8 additionally
exercise both optional cue branches and the two-general-cue case. The original
conditional preparation branch consumes a random draw and performs two
identical horizontal flips on each of the image and mask; preserving that draw
without a net mirrored bank matches its source commands. Eleven derived banks
reuse the same GDI sampler. The original starfield divisor changes during the
entrance; these fixtures use explicit20ms invocation times. Full Windows/device
callback cadence and arbitrary GDI bank pixels remain native qualifications,
not claims implied by successful controller comparisons. The Enterprise procedure
and its native brush qualification are described below.

The red humanoid (`--encounter red-humanoid`, factory2, original
`2:02dc–12f6`) now executes its separate source controller. It prepares12
image-bank sizes, waits until4000ms from initialization, grows the red4231
image over1200ms along the original line, then replaces it with the separate
73×109 bitmap4230 while preserving its center. The optional horizontal flip
affects only the red image and mask; the normal image stays unflipped. Its
voice plan is built before motion initialization, uses the general weighted
pool plus optional slots17/15/6, and preserves the10000ms minimum duration
and2000ms tail. Four full original-code runs compare5,203 updates through
Done, including rectangles, phase transitions, cue identities/times, original
15–100 starfield divisors and final random state. These are comparisons at
supplied20ms and100ms callbacks, not proof of the complete Windows master callback
cadence or native preflipped GDI raster pixels. The Enterprise procedure is described below.

The energy hand (`--encounter energy-hand`, factory5, original
`13:0300–1161`) now follows its own initializer, images and voice plan. Ten
banks stretch the69×81 energy bitmap4238 from32×33 to128×132. During the
1500ms entrance the source divides time into eleven stages: stage10 replaces
the energy with the distinct128×132 hand4239, before the entrance finishes.
The start point and core6 motion use bounds inset by half the smallest bank;
the factory separately subtracts50 pixels from the viewscreen bottom. The
entrance follows the original Q16 point interpolation, then switches to either
fast/raw or normal/followed motion. Optional slots19/15/6, general-pool cues,
their draw order and the random duration extension below45000ms are preserved.
Five full source runs qualify8,708 updates through Done, including both motion
modes, both optional clip choices, rectangles, image-stage selection, cues and
final random state. The original leaves the hand until camera removal. Native
GDI stretch raster and the complete master callback cadence remain separate
qualifications; these traces supply20ms calls explicitly. Its field100 is the
starfield divisor, not a100ms delay between hand updates.

The battlecruiser (`--encounter battlecruiser`, factory14, original
`14:038b–128e`) now preserves its voice-directed repeated entrance passes.
Fourteen prepares eight image sizes from50×26 to202×106, with separate
original and mirrored banks. Each1300ms entrance follows the original
integer line toward the upper left or upper right. Its fixed script can
contain slots18/19,6/4/1/16, followed by one or two general-pool cues;
slot4 expands into the four original1906 clips. The controller preserves
unsigned missing-index comparisons, the5000ms cue spacing,3500ms tail,
and the rule that completion waits for both projectile slots to empty.

Original52 supplies the two32×34 projectile sprites (both frames reference
bitmap4244), filtered core6 motion and local1911 sound. Their top-left
anchoring and viewport-center start are preserved, including the source's
shared audio timestamp across both objects. The master phaser request pulses
once during slot16 and clears only after elapsed time exceeds100ms. Its
target remains offset101,53 from the hull's top-left while the hull grows;
centering it on each smaller bank would change the source geometry.
Four complete original-code runs compare all5,241 updates, hull bank/orientation,
projectile rectangles/phases/frame selectors, cue events, beam requests, Done
and final RNG state. Fifteen derived bank images preserve flip-before-stretch.
These are arithmetic/controller proofs at supplied20ms calls. Native arbitrary
GDI stretch/line raster and full Windows callback/AV timing remain separate
qualifications. The Enterprise procedure is described below.

The plant (`--encounter plant`, factory1, original `12:00dc–0aa8`) now uses
the full fitted frame and the same original foreground/behind-console choice
as Nomad. Its96×131 body rises from below the frame toward a random point.
A right-side body mirrors the flower and spore origins and the velocity's
X limits, then reinitializes all125 particles in the original random order.
The voice plan optionally inserts slots28/29 (1909/1006); slot28 activates
a2000ms burst followed by3000ms particle-count decay. The source's strict
10ms update gate is preserved; it advances one particle step per eligible
callback instead of simulating extra updates to catch up.

The64×64 spore mask is a persistent raster. Original35 draws49's mask
before36 advances particle motion; each particle erases its previous pixel
before writing its current one, so overlap and traversal order matter.
The original `35:053e–0756` composition uses SRCAND, mask inversion and
SRCPAINT, producing white single-pixel spores. Four complete original-code
runs compare3,068 controller updates,383,500 complete particle-state snapshots,
every64×64 mask hash, both mirrored layouts, spore-sprite placement, cues,
completion and per-callback RNG state. The fixtures include20ms/100ms callback
intervals and the branch without a burst. Pixel adapters write the original
black/white values directly; this proves original point geometry and raster
order, while native whole-module compositing, main starfield and Windows
callback/device timing remain separate qualifications.
An isolated640×480 Chromium composite at26.2s matches the original bitmap
and65 source-generated spore pixels with zero differing RGBA pixels; its
scope, source command and hashes are recorded in `star-trek-plant-source.json`.


The Enterprise (`--encounter enterprise`, factory4, original `39:02dc–13ca`)
now follows its actual preparation, materialization and flight controller.
It independently chooses growth from162×43 to324×86 or shrinkage to20×5,
prepares18 image/mask banks in72 steps, and waits at least4000ms before
constructing its voice plan. Its optional18/19 slots, fixed6 slot and general
voice-pool draws preserve the original order. Materialization lasts three quarters
of the voice duration, capped at5000ms. The original256-point integer path,
18-bank selector, signed starfield-divisor changes and extra Done callback are
preserved. Four source runs compare2,640 complete callbacks, both directions,
20/100ms timing and a16ms case that skips unchanged Melt levels.

Materialization uses the original `AD_MOD46` nested gray rectangles, float32
shades and a separate library random generator. It draws opaque black/white
procedural pixels; no alpha fade replaces this effect. The lookup comes from
16,384 genuine Win3.11 monochrome GDI brush realizations captured by a compiled
Win16 probe on the isolated Cirrus256 bitmap-off reference guest. The probe,
strict importer and generated data are in `tools/reference_gdi_brushes.c`,
`tools/mission_gdi.py` and `tools/data/mission-gdi-brushes.json`. The original
MeltChange implementation is executed in the controller oracle; rendering requests
use its strict256-level threshold and original reset behavior.

Native whole-mask comparisons cover2,560,000 pixels:43 of50 masks are identical.
The remaining10,206 pixels are a one-pixel phase difference in the exactRGB128
checker, affected by native brush history. This narrow driver-phase qualification
remains explicit; the lookup is not a claim of universal Windows-driver identity.
Library random state begins at the original literal seed1 and persists between
Enterprise encounters; exact whole-module consumption before its first use is
not yet qualified. Whole-module Windows callback and AV timing remain separate
from the source-controlled fixtures.

Spock encounter selector recovery
--------------------------------

`spockDirectorChoose` is a separately qualified helper for the normal automatic
selection path of `SPOCK5:1203`. It is not yet wired into the production Spock
scene; the existing170-second presentation remains until individual actor
controllers, arrival/departure, dirty drawing and sound lifetimes can supply the
remaining contracts. The helper must not be mistaken for a completed director.

The source draws eleven choices, maps them to eleven action IDs and rejects them
using different lengths of a persistent20-action history. Choices also depend
on whether Spock is on screen, facing, the flower controller's readiness and an
additional coin flip. A first random draw can scan before selection when absent.
The original `previous` comparison for actions6/7 is overwritten before use;
there is no invented previous-action rejection. The500ms selection deadline and
unsigned32-bit comparison are preserved. The source's blocked-object guard runs
before either random draw or cleanup. The bounded browser helper also prevents
an invalid external history from monopolizing the lock's event loop.

The329 executed-source cases cover nine full RNG seeds, both presence flags,
both physical directions plus neutral0, both flower-query results, three history
profiles, blocked/deadline cases
and32-bit clock boundaries. Original constructors are recorded as exact
segment/entry requests; their drawing/random effects are separate contracts.
The two original segment2 input helpers are forced false for this automatic
branch: the first reads Caps Lock (`GetKeyState(20)&1`), while the other checks
usable viewport dimensions. Mouse-following mode is not claimed by this helper.
Catch/setjmp retains its Pascal four-byte cleanup and every source call checks
stack/SI/DI preservation. The source oracle never calls a Windows or host API.

```sh
PYTHONPATH=tools:/path/to/unicorn python tools/spock_director_oracle.py ORIGINAL \
  --output /tmp/spock-director.json
node tests/startrek-spock-director.mjs
```

Spock walking component
-----------------------

`spockWalkStep` translates automatic action6's original `8:0643` walking
controller. Four original20-word introduction programs are exported from
`15:0dd2` through the hash-qualified actor importer. The five controller phases
retain original120/500ms introductory holds,100ms walking calls, exact pose
columns, sixteen/forty-four/forty-two/twenty-eight pixel direction-dependent
anchor steps, signed16-bit coordinate arithmetic and unsigned clock boundaries.
The intermediate phase1→2 transition returns0 with a zero deadline before the
next draw, as in the original; it is not a generic walking speed approximation.

The664 original-code cases cover phase boundaries, three remaining-cycle
counts, two directions, five seeds, due/blocked calls, viewport exits and sound
request guards. The flag comes from original5:0a82 XSoundDevice.AsynchCapable,
not a user repeat preference. Sound duration is an injected1500ms contract; drawing emits all
eight original part-table requests in order. Transport callbacks declare their
presence flag changes while leaving native raster and blocking duration outside
this proof. Constructor resource selection, masked walking caches and action11's
phaser effect still need their separate contracts. This helper is deliberately
not wired to the production presentation until those dependencies are recovered.

```sh
PYTHONPATH=tools:/path/to/unicorn python tools/spock_walk_oracle.py ORIGINAL \
  --output /tmp/spock-walk.json
node tests/startrek-spock-walk.mjs
```

Spock prop paths
----------------

`spockPathCreate` / `spockPathPoint` recover `SPOCK4:29d9/2ac2` with the
original `AD_MOD43:00a6` integer sine and its129-word half table. The1,872
executed-source points cover six endpoint profiles, all three easing modes,
one/two waves, a vertical path and signed32-bit multiplication overflow.
Coordinates wrap as signed16-bit words. A completed path preserves its output
point instead of writing an extrapolated coordinate. The importer verifies both
original binary hashes before reading the shared sine table.

These helpers supply path arithmetic only. The original prop constructor reads
a direction local before populating it; release endpoints therefore need the
real caller's stack contract, rather than a fabricated zero-stack assumption.
Prop ownership,45ms scheduling, dirty composition and whole-scene timing remain
separate qualifications. This component is not yet connected to the production
Spock presentation.

```sh
PYTHONPATH=tools:/path/to/unicorn python tools/spock_path_oracle.py ORIGINAL \
  --output /tmp/spock-path.json
node tests/startrek-spock-path.mjs
```

Spock scanning component
------------------------

`spockScanStep` translates original `7:0454` under explicit post-constructor
inputs. Its1,590 original-code callbacks include452 boundary states and ten
complete controlled action trajectories at50ms caller intervals. The four
phases retain seven-part table requests,200ms pickup/setdown,100ms transition,
600–1199ms scanning waits and the original three-pose pulse. The separate scan
tone uses a strict deadline and540ms repeat, preceding the main pose deadline.
Prop activity likewise precedes that deadline and resets the remaining scan
count; its step/release callbacks and3000–5999ms release wait retain RNG order.

Async sound availability changes quote timing. Original phase3 consumes its
random draw and marks action13 before the transport-out section, so this helper
does not invent an end-of-scan disappearance. Initial transport occurs only at
the source drawing boundary; the phase0→1 transition returns before it. Sound
length, independent prop completion and transport presence are supplied helper
contracts. Constructor resources, native masked composition and full director
integration remain pending; the production presentation is still unchanged.

```sh
PYTHONPATH=tools:/path/to/unicorn python tools/spock_scan_oracle.py ORIGINAL \
  --output /tmp/spock-scan.json
node tests/startrek-spock-scan.mjs
```

Spock communicator component
----------------------------

`spockCommunicatorStep` translates original `7:0d3d`. Its348 source callbacks
cover all three phases, sound availability, presence, both async flags,
blocked/deadline boundaries and two complete controlled trajectories. The
200ms pickup/setdown and940ms quote hold are literal source values. A chirp
occurs at pickup frame3 only when async audio is available; the quote itself
plays on either audio path. Quote-only and final departure callbacks return0
even after changing state, as the original does. This does not imply that a
modern host should skip the resulting dirty draw. Raster, transport and
constructor ownership remain explicit integration contracts.

Spock Horta and mind-meld components
-----------------------------------

`spockHortaStep` translates original `4:0a8b` with2,505 source callbacks across
all five movement modes and five complete10-second controlled traces. Horta
moves nine pixels per200ms tick in walking mode, freezes in mode2, animates
at25ms in mode3, and alternates movement/rest using its original two random
wait ranges in mode4. The three original50/46/48×24 images pass through constructor
`4:038b` and `3:0372`: negative insets `[-25,-12]` expand their drawing banks
to100/96/98×48. The controller oracle now uses those expanded frame bounds;
the raw resource dimensions remain separately recorded. Rectangles, signed
coordinates, strict motion deadlines and frame order are preserved under this
constructed-bank contract. Native sampling/compositing is a separate proof.

`spockMeldStep` translates `7:1336` while its oracle also executes the original
Horta and nested scan controllers. The1,497 callbacks include all five phases,
both approach directions, viewport exits, blocked/clock cases and two complete
controlled encounters. Horta advances independently of the175ms figure timer;
the scan retains a separate saved deadline while sharing the module RNG. The
50/120/190-pixel departure thresholds, nested scan reset, mode changes, pause
ranges,1590ms response hold and seven-part pose requests follow the source.

One original early return reads an uninitialized stack word when the scan is
inactive and the figure deadline has not elapsed. The oracle marks that return
value `null` rather than claiming its cleared private stack reproduces a real
caller's value; the browser helper returns0 on that path. Other state/events
remain checked. Original constructors, native masked rendering, actual sound
blocking and module-wide integration are still separate contracts. These
components remain inactive in the production presentation pending integration.

Spock lyre component
--------------------

`spockLyreStep` translates original `7:1f11`, checked against3,295 executed-source
callbacks. Coverage includes six phases, all five phrase rows, every pickup and
setdown position, three directions, silent slots, pending prop boundaries,
blocked/clock cases and five complete controlled musical trajectories. The
source175ms pose cadence, phrase-specific sound durations,100–249ms random
pause and shared RNG order are preserved. Arm movement and next head-turn coin
occur before phrase lookup, including the terminating sentinel. Direct head and
held-instrument edits, six-part table requests and9th-slot prop centers remain
separate recorded operations. Departure target coordinates and their RNG draws
come from the source rather than a generic offscreen flight.

Look-at requests, prop completion/flight, transport and raster services remain
explicit contracts. In particular, this oracle records `5:2ba9` target points;
it does not claim to execute that helper's floating-point head selection. It
starts from supplied constructor state and original table copies; constructor
allocation/resource behavior and whole-scene integration remain pending.

Spock dropped-tricorder component
--------------------------------

`spockDropStep` translates original `7:2a11` and its nested scanning controller,
checked against2,506 original-code callbacks including five complete controlled
encounters. Its seven phases retain the scan's independently saved deadline,
Flower update before the main deadline, random3–5-call wait, scan-pose7 trigger,
155ms Poof advance and6260ms response hold. The24-word drop sequence repeats
pose6 until the response deadline, then uses30ms calls for poses7/8/9. The
seven setdown poses come directly from `15:0a02`; held-prop bank/frame and
slot9's `[4,108]` center are literal source edits. Sound stop/play order and
the final transport coin consume the original shared RNG in order.

Flower/Poof completion and hide/show operations are declared helper contracts;
the independent prop's native raster and its constructor lifetime are not
claimed here. Nested scanning executes the original `7:0454` in the oracle.
Original module-wide scheduling, constructor setup and full sprite composition
still need integration before replacing the current presentation.

Spock constructor integration
-----------------------------

`spockScanCreate`, `spockLyreCreate`, `spockMeldCreate`, `spockHortaCreate` and
`spockPlace` translate original `7:0000`, `7:19a5`, `7:0f56`, `4:038b` and
`5:2286`. The244 executed constructor cases cover absent
and present figures, both sound-loading outcomes, direction changes, four
calling actions, multiple seed/bounds combinations and nonzero viewport origins.
Actual source table copies and random placement run in the bounded oracle.
The torso bank's83×103 maximum bounds acquire source padding5/20, producing
placement margins88/123 and a ten-pixel top margin. Scan cue1907 and random
quote1500/1501, the Nomad caller's quote exclusion, lyre cues1506/1507/1508,
phrase selection and initial head/arm coins retain their source ordering.

Imported `theirSoundDatabase` is an explicit private data cell, retaining its
far pointer's offset/selector words0/2; it does not alias a code trap. Catch
services preserve the source Pascal cleanup and every call checks SP/SI/DI.
The input object storage is cleared in accordance with the original allocator
wrapper: nine bounded calls to `AD_MOD37:007b` establish `GlobalAlloc` flags
`0x42` (moveable, zero initialized), followed by `GlobalLock`. These Windows
services are modeled successful API contracts, not native API executions. This
heap contract does not initialize stack locals. In particular, lyre prop setup
still needs its real caller stack context. Subordinate Flower/prop constructors,
bitmap mirroring and sound loading remain declared services. Their own random
and raster effects must be integrated before a complete actor is claimed.

Spock figure composition
-------------------------

`spockSpritePose`, `spockSpriteTable`, `spockSpriteCenter`, `spockSpriteLook` and the clear/union
helpers translate original `5:267d/24a4/232b` and `4:0000/0021`. Their 5,133
executed-source operations cover all pose selectors, all seven actor tables,
ten persistent slots, both sentinel-resolution modes, mirrored head order,
429 look-at targets,
signed coordinate wrapping and bounds after clearing. Bitmap-bank queries
supply the original color resource dimensions read independently from
`SPOCK.AD`; this is a geometry proof, not a native bitmap-bank raster proof.

Clearing hides banks while preserving previous image/rectangle fields. With
resolution enabled, groups, images and centers scan backward independently;
a hidden bank returns before image/center changes. Centers containing either
`-100` coordinate do not update a rectangle. Absolute rectangles use integer
half-width/height and reverse the horizontal center offset when facing1.
The controller table events now identify their source sequence explicitly, so
nested scanning cannot be mistaken for a mind-meld or dropped-tricorder table.
These helpers are building blocks for the source director; the old presentation
remains active until its remaining actor/transport contracts are connected.

`spockCloudMaskCommands` executes the source geometry of `5:29d2`: original
integer/sqrt conversion, two RNG draws per row, drifting edges and corrective
canvas-margin steps. Forty-eight original-code profiles cover multiple sizes,
seeds, nonzero origins and degenerate rectangles. The oracle initializes x87
control/tag words explicitly. GDI line endpoints, clipping and final pixels
remain a separate native qualification.


Spock transport and master scheduling
------------------------------------

`spockTransport` translates original `5:18bd/1c69/1d79/1eac`. Its304
executed-source states preserve the scratch capture, original figure drawing,
saved-background snapshot/restore, draw suppression and XDissolve requests.
Arrival gates cue1002 on sound availability and async playback. Departure
sets the figure absent, waits500ms, then starts a50-pixel-chunk dissolve from
the saved background. The subsequent1000ms hold and300ms completion deadline
are distinct source clocks. A wrapped unsigned deadline can skip the busy wait;
the port retains this behavior while scheduling waits without blocking the UI.

The source oracle executes those four routines and the original bank clear.
Canvas methods, figure bounds/drawing and XDissolve Cue are named contracts;
no native backing-store pixels or original host-speed cadence is claimed.
The explicit timer service advances to the wait target on the second loop
read, leaving the first comparison and unsigned-wrap exit intact.

`spockMasterTick` translates original `5:0ec3`. Its1,572 source callbacks cover
all14 action slots plus an invalid slot, simultaneous transport guards,
strict unsigned clock boundaries, return-code variants, empty figure bounds
and constructor callbacks that begin transport. Arrival completion precedes
actor dispatch; departure plays its cue only once and also runs before actor
updates. Both transport clocks advance by30ms only when strictly due. The
master requests a figure move and background validation only after the actor
returns and both transport guards are clear. Actor updates/selection and
XDissolve Time return declared callback results in this wrapper proof. These
components remain inactive until the complete actor/graphics binder is ready.


Spock phaser controller and figure event binding
-----------------------------------------------

`spockPhaserCreate`, `spockPhaserFire` and `spockPhaserStep` translate original
`8:16cd/1a13/2146/2311`. The128 constructors and3,188 updates cover32 complete
trajectories, both directions, absent/present figures, sound-load failure,
async playback,1/3/4/8-bit branches and offset viewports. They retain the
original aiming rows, initial pose,200/100ms clocks, priming callback,
2–3-burst counter,880ms burst hold, seven color bands, repeated-shot count and
final departure coin. The absent-figure placement also retains the original
right-minus-right comparison quirk and its otherwise discarded random draw.

The source's130×130 burn/cloud mask consumes260 shared random draws at each
initialization. Polygon points and line endpoints come directly from source
constants, with original signed-word arithmetic and facing. Each callback
records every pen/mode/origin change, capture, polygon/line request, masked
copy and original8:0000 ternary-composition request in order. Low-color mode
uses a separate1-bit gray canvas and an additional brightness draw; it does
not reuse the high-color branch. Old pen color/mode are restored.

Successful canvas allocation, supplied figure-bottom/pose services, min/max
polygon bounds and supplied canonical
palette-roundtrip colors are explicit oracle services. Windows GDI endpoints,
clipping, brush realization and8:0000's ternary-ROP pixels are not qualified by
this controller proof. In particular, its supplied `quantizedColor` is not a
claim that native palette matching has been recovered. Whole-scene transport,
shared scheduling and backing-store pixels remain integration work; these
new helpers are inactive.

`spockSpriteApply` consumes actor edits immediately, preserving dependencies
between table requests, direct bank/image writes and later rectangle centers.
The5,133 original sprite operations and1,924 phaser-walk graph callbacks now
exercise that shared consumer. Flying-lyre arm offsets affect source slot4;
phaser carrying modifies slots5 and9. The complete binder will use the same
ordered consumer rather than reassembling independent posed pictures.
