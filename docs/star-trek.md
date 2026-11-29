# Star Trek Edition

Version 0.4 adds all **16 modules** from the user's two 1992 Windows Star Trek
Edition floppies. Search for **Star Trek** in the native panel or tray picker.
They participate in the normal preview, idle, shuffle, lock and privacy controls.
Playback does not load Windows programs. Artwork, bitmap fonts, text, questions,
planet records, palettes and sounds are recovered resources. Version 0.4.7 checks
the staging against [recordings of all sixteen originals](star-trek-references.md)
and recovers additional drawing behavior from the original code. Browser animation
and scene layout remain JavaScript translations.

The development branch now uses an installed original Windows 3.11 reference
guest. [Capture status](reference-vm.md) and the
[Brain Cells comparison](star-trek-windows-comparison.json) distinguish measured
original behavior from the remaining reconstruction. The earlier recordings
show Macintosh After Dark 4.03, a different release from these Windows floppies.

| Module | Recovered material and current behavior |
| --- | --- |
| Brain Cells | Original multipart creatures and resized breathing poses; stationary holds between trips, population and clearing controls. |
| Communications | Original messages and six bitmap fonts; distinct transmission mastheads, footer, Horta/redshirt drawing and beam effects. |
| Final Exam | Original 224 questions and interactive scoring, native Windows console artwork and original FONT105 glyphs. |
| Final Frontier | Original randomized scenes, flyby and discrete CIRC planet projection; red and blue planet projections verified against native Windows pixels. |
| Horta | Original caves, paths, walking and fertility/hatching controllers; original egg, shell and baby artwork, with fertility0–100. |
| Ion Storm | Original signed fixed-point complex-orbit math, scan order, bounded point history and color-speed steps; five generated color styles now use the original word-color and interpolation arithmetic. System Colors remains an adapter-dependent approximation. |
| The Mission | Original camera/voice scheduler, Kirk/Scotty pose controllers, electrical flashes and rare Nomad; all15 source-backed encounters, including the original procedural Enterprise materialization (native RGB128 checker phase remains qualified). |
| Ship Panels | All eight instruments use recovered native hardware, original controllers and native pixel evidence. The original shuffled director, placement and redraw timing share RNG with the instruments. |
| Planetary Atlas | All 73 records, 69 original descriptions, original procedural texture maps and three original photographic maps; alternating title bands and typed text. |
| Scotty's Files | Fourteen source drawing programs,61 original bitmap layers, original fonts/callout lines and actual local phaser art. |
| Sickbay | Original clinical/treatment controller, weighted quotes, six pointer routines and full diagnostic wrapping/character clocks; nine native text masks match exact prefixes. Pulse/AV replay remains partial. |
| Sounder | Original JIM.WAV, the shared Star Trek sound library, or WAV files from a user-selected local folder; order, shuffle, random and delay controls. |
| Space | Original cloud joins, rejection/placement, indexed palettes and star sampler/RNG; cached sky density follows five native guest measurements. All thirteen source-backed ship factories are active with the original chooser weights. Ordinary Borg halo compositing and native CPU cadence remain qualified separately. |
| Spock | Composed head, torso, arms and legs, walking and original props; lyrette, scanning, Horta and phaser encounters. |
| Tholian Web | Original two-ship controller, textured web, cycling palette, moving Enterprise, saved backgrounds and departure dissolve;10,001 original whole-controller callbacks qualified. Both small color/mask planes match native probes; indexed edge compositing and native host cadence remain separate qualifications. |
| Tribbles | [Original actor/Klingon controllers](star-trek-tribbles-controller.md), three recycling adults, two child slots, height-field piles, birth pulses, door reveal and five source-bound cues;56,606 original callbacks qualified. Dynamic native stretch/dirty raster and host cadence remain separate qualifications. |

These translations are reference-checked, not verified frame-for-frame replicas.
Space has [separate sky evidence](star-trek-space.json): 2,048 original cloud layouts, 48 placement profiles, 260 star updates, one complete native cloud frame and five complete native star fields. Its logical source colors remain distinct from the documented Windows hardware palette edge.
Its [ship-controller evidence](star-trek-space-ships.json) covers original spawns, collision retries, movement, weighted admission, shared Enterprise painting and Nomad lamps/path. Borg’s three-frame jitter and repeated respawns match60,000 original updates. All515 observed native Nomad positions match the original fixed-sine path;4,003,610 opaque body pixels match after the declared guest DAC map. The Chromium painter independently matches7,774 body pixels. [Zoom evidence](star-trek-space-zoom.json) adds60,060 source callbacks,341,414 native bank pixels and a complete18,424-pixel original ship rectangle reproduced by Chromium, including the indexed mask/OR edges that transparency loses. [Warp evidence](star-trek-space-warp.json) adds360,180 original parent/companion states,36,920 native bank pixels and all4,600 pixels of the visible original ship rectangle reproduced by Chromium. [Materialization evidence](star-trek-space-melt.json) adds120,060 lifecycle states,50,700 original gray programs and a10,640-pixel native rectangle. Shared brush data retain the documented RGB128 checker-phase exception. [Rolling evidence](star-trek-space-rolling.json) adds29,208 complete lifecycle callbacks,400 original heading decisions and75 complete native rectangles totaling107,620 pixels reproduced by Chromium. All thirteen original factory weights are active; controller coverage does not imply every indexed compositing edge or CPU-dependent native cadence is exact.

The shared [XEnterprise painter evidence](star-trek-enterprise33.json) covers original front/side animation banks, masks and independent on/offscreen clocks: 1,236 original callbacks and 24 source RGB/mask poses. Chromium matches all 614,400 comparison pixels. Native Windows display-palette and front-mask edge sampling still need independent validation.
Fine composition, physics, camera/gag selection and audio cue timing still contain
reconstructions. All eight Ship Panels instruments have separate native-pixel and source-controller evidence: [Shuttle](star-trek-shuttle-windows.json), [Chronometer](star-trek-clock-windows.json), [Coolant](star-trek-coolant-windows.json), [Intercom](star-trek-intercom-windows.json), [M-5](star-trek-m5-windows.json), [Spock’s Screen](star-trek-panels-spock.json), [Engineering](star-trek-panels-engineering.json) and [Food Dispenser](star-trek-food-windows.json). Their [shared director](star-trek-panels-director.json) is verified against 10,180 original full-frame callbacks. Scotty's Files now uses original constructor/layout/annotation programs; its complete
transition and beep scheduling remain unqualified. The Mission and Spock do not yet reproduce
every original sequence. Atlas uses the original projection tables, with a remaining
source border/last-row ambiguity. See the
[per-module evidence and remaining gaps](star-trek-references.md).

Brain Cells now uses the original command and breathing controller, including
its two moving-cell limit, integer curved paths, population formula and purge
state machine. Six complete poses and a palette-flash pose match native Windows
pixels after the documented VGA display transform; fifteen recorded trajectory
centers match the original integer commands. Some clipped edge fragments still
require qualification. See the [Windows comparison record](star-trek-windows-comparison.json).

Its **Max # Cells** and **Clear Every** controls expose the original continuous
sliders. Old named preferences remain readable and migrate when Apply is clicked.
Clear Every displays the actual source interval: its original default position14
means84seconds, although the old annotation says “1 min.” The exported slider
metadata retains the original labels, annotations and raw defaults.

Final Exam's console is procedural artwork rendered by the original program.
`tools/export_final_console.py` removes the live text from a native reference
frame; the resulting hardware art keeps its original asset copyright. The
production renderer reproduces every hardware pixel at the 640×480 reference
size, while its questions and answers remain live. FONT105 also matches the
native glyph pixels. Native off/on lamp artwork and all seventeen countdown
states are preserved. The quiz now has the original instruction step, typed
questions/answers, answer timer, three-second selection blink, verdict zoom and
result-sound wait. Complete indicator scheduling and intro construction/fade
remain unqualified; see [the comparison record](star-trek-final-exam-reference.json).

Spock now runs the recovered original action director, all11 action controllers,
retained background drawing and exclusive sound cues. Native bank padding and
separate color/mask planes replace the former fixed presentation sequence.
His interactive mode follows the pointer with his gaze. The native cached Nomad
body and original phaser triangles have direct pixel comparisons; full native
scene trajectories and AV synchronization remain separate work. See the
[renderer comparison](star-trek-spock-raster.md).

## Interaction and audio

The global **Interactive key** defaults to Caps Lock and can be recorded as F10 or
another single key, including on machines that remap Caps Lock to Control. In
unlocked fullscreen playback, press it to enter or leave interactive mode; Esc
always exits. Final Exam translates it to the original Num Lock behavior, with
1–4 for answers. Planetary Atlas advances a planet and Ion Storm changes colors.
Activity on any output still dismisses the whole session when interaction is off.
Locked playback stays in review mode and activity reveals Omarchy authentication.

**72 unique clips** are available: 71 WAV resources from ST_SND.DLL and JIM.WAV.
The development branch assigns original code-referenced sounds to fifteen
modules; Ion Storm remains silent. Shared resource numbers are mapped by each
module's actual loader calls, rather than guessed hundred-sized ranges. This
fixes Final Frontier receiving a Brain Cells sound. See the
[audio audit](star-trek-audio-references.json) for ownership and qualification
limits. This does not assert that every original sound event has been reproduced. Audio obeys
the normal mute, volume, per-module sound and single-output ownership settings.
The thumbnail preview is silent. Sounder waits for a clip to finish before its
configured delay, and accepts WAV files in an explicitly selected folder only.
Unreadable, unsupported or empty folders produce a visible message.

Desktop effects use a real capture only with the existing privacy toggle enabled;
otherwise they use the demonstration desktop. The original assets retain their
Paramount/Berkeley Systems notices separately from the code license; see NOTICE.

## Reproduce the import

Extraction needs Python/Pillow, bsdtar, ffmpeg and libmspack development files.
Original Atlas texture recovery additionally needs Unicorn 2.1.4 at import time.
MIDI conversion additionally uses TiMidity++ and FluidR3 GM. These are development
dependencies; the installed screensaver needs none of them.

```sh
cc tools/kwaj-expand.c -lmspack -o /tmp/kwaj-expand
python tools/admedia.py /path/to/disk1.img /path/to/disk2.img \
  --kwaj /tmp/kwaj-expand -o /tmp/star-trek-expanded
python tools/adstartrek.py /tmp/star-trek-expanded
python tools/adstartrek_texture.py /tmp/star-trek-expanded
python tools/admedia.py --twisted /path/to/TTW320CD.ISO -o /tmp/twisted-expanded
python tools/adadditionalaudio.py --startrek /tmp/star-trek-expanded \
  --twisted /tmp/twisted-expanded --soundfont /path/to/FluidR3_GM.sf2
node desktop/catalog.mjs
```

The floppy reader handles FAT12, SZDD and KWAJ/LZH. The Twisted reader obtains the
archive key from the bundled installer's data without running the installer,
selects the General MIDI arrangement, and refuses unsafe paths/conflicts.
Original images/installers are read-only and are not committed. Resource hashes,
descriptions and extracted controls are recorded in star-trek-inventory.json;
additional-audio-inventory.json records the Twisted/Star Trek audio sources.

`adstartrek_texture.py` hash-checks the supplied 1992 binaries before running the
original spectrum, integer FFT, normalization, perturbation and final color-map
combination routines in private 16-bit emulated memory. It also recovers the original
integer sine table, PRNG and globe projection tables.
Unresolved calls and interrupts fail, and every stage has instruction/time limits.
No Windows API or host function is exposed. The generated JSON maps are packaged;
the installed application requires neither Unicorn nor the original binaries.
The font exporter removes the two registration rows beneath the original glyphs,
retaining their exact offsets and ascent/descent metrics.

Checks include all 16 render paths through two-minute cycles, PNG dimensions,
original control defaults, animation math, valid requested audio cue IDs, all 224
quiz records, timed review/reveal, planet records, font bounds, Sounder sequencing,
local audio containment and real Qt WebEngine audio
decoding. The GUI test drives the production player with a remapped key, answers
a Final Exam question and verifies the original answer cue decodes at zero volume.

Scotty geometry/font evidence and the corrected phaser asset lookup are in
[the original schematic record](star-trek-scotty-source.json). Horta and Sickbay
source/native comparisons are recorded separately in
[Horta](star-trek-horta-source.json) and
[Sickbay](star-trek-sickbay-windows.json).
