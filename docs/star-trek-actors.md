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
reactions remain approximations. Mission's main viewscreen framing, episode
selection, actor timing, blinking and console-light state transitions remain
reconstructed. The new source tables establish geometry, component membership
and specified sound bindings; they do not justify claiming complete port fidelity
or an exact audiovisual match. Native HMP audio omits idle periods and must not
be aligned with video by treating its sample offset as wall time.

Next source work
----------------

The Mission main viewscreen's remaining guessed frame has a concrete source:
`22:1f3e` builds the original polygon/color records from DS:0166–029a.
`22:34d8` maps reference coordinates through the source/destination rectangles;
`22:380a` computes the polygon bounds. The reference rectangle is640×480, with
an outer frame approximately `(72,45)–(572,351)` and inner opening
`(106,75)–(536,318)`. These coordinates are source data, but the full drawing
order/color selection still needs tracing before replacing the runtime frame.
The bottom console pieces include polygon points around y393–429.

The Mission master update is `22:0ea2`; it polls Caps Lock changes at `22:0f2b`
and switches to its reset state5. Episode construction is `22:1860`: it chooses
one of15 entries with a computed `floor(random*15)` and a jump table at
`22:1b25`, then constructs the appropriate class. Consequently, a fixed180-second
camera movie cannot reproduce the original episode scheduler. The native30-second
startup baseline remains on Kirk through its final frame; it does not validate
our reconstructed first cut at28seconds. The next correction should trace the
actual episode commands and completion conditions rather than tune that cutoff
from a short recording.

Spock's selector `5:1202` chooses among11 candidate actions, uses a20-entry recent
action history at data13:00c4, and applies action-specific rejection windows and
presence/direction constraints. The currently displayed170-second encounter
presentation remains reconstructed (with extra time for long lyre phrases).
The phase probe establishes one controller's internal order, not the complete
selector. Extending the same isolated probing technique to the other controllers
and selector is the direct next route to replacing the remaining fixed movie.
