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

The committed fixtures cover72 outer constructors and2,694 individual or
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
