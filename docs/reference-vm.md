# Original Windows reference machine

The reference machine runs the user's original Windows software in an isolated
QEMU guest. It supplies a baseline for artwork, composition, controls, timing
and sound; decoding an asset or successfully rendering our port does not verify
those behaviors. [reference-vm-protocol.json](reference-vm-protocol.json) records
the current environment and the capture manifest convention.

## Verified state

On 2026-11-28 the guest reached the Windows for Workgroups 3.11 Program Manager
at **640×480, 16 colors**. The observed framebuffer is the local artifact
`/home/adamsb6/Work/after-dark-reference-vm/captures/windows-desktop.png`.
QEMU is version 11.1.2. This verifies Windows boot and framebuffer capture.
The original After Dark installer accepted the user's registration material and
completed: `captures/install-finish.png` shows **Setup Successful**. The serial
number is not recorded in this repository. The original Brain Cells Demo and
native full-screen Sleep have both been observed, with Ctrl+Shift+S verified
as the configured guest shortcut. `captures/original-brain-controls.png` and
`captures/brain-native-sleep.png` preserve the controls and full-screen evidence.

The working audio path is Creative's **SB20SND.DRV** Sound Blaster 2.0 Wave/MIDI
driver at port `220`, IRQ `5`, DMA `1`, using QEMU's SB16 device. Its setup and
boot calibration passed with `--icount-shift 7` (`align=on,sleep=on`). Media
Player's `DING.WAV` output is qualified by a complete waveform comparison:
correlation **0.9989877** after the expected Sound Blaster sample-clock
correction. Original After Dark preferences select **AD_MME.DRV**. Subsequent
[original module checks](star-trek-audio-qualification.md) identify Final Frontier
1005 and all five Brain Cells cues in captured guest playback. Other modules'
cue selection and audiovisual synchronization remain **pending**.

All sixteen modules now have primary native startup recordings, totaling
2,600 framebuffer images. The [baseline inventory](star-trek-native-baselines.json)
records the valid takes, control profiles, source and artifact hashes, excluded
takes and clean shutdown. These are observation baselines, not a declaration
that every scene or the whole port is equivalent. A stopped, working disk copy
is retained locally as `windows-3.11-reference-ready.raw`.

QEMU presents a **Cirrus** adapter, but the working guest currently uses the
generic **VGA** driver. These are separate settings. The boot configuration is:

```ini
[boot]
display.drv=VGA.DRV
386grabber=VGADIB.3GR

[386Enh]
display=*VDDVGA
```

`VGADIB.3GR` is the working image's retained grabber setting. `VDDVGA` is
embedded in the guest's `WIN386.EXE`. `display=*VDD` did not boot;
the image's original Tseng display configuration was unsuitable for this VM.
Do not describe this initial baseline as a 256-color capture. A separately
qualified Cirrus guest driver can provide that comparison later.

The Cirrus 1.31 installer completed and its utility selected 640×480 at 256
colors, but the restarted guest displayed incomplete text and did not provide
a usable comparison. That disk was retained locally as
`windows-3.11-cirrus-probe.raw`; the working disk was restored to VGA. Do not
use the failed Cirrus framebuffer as an artwork or palette reference.

A later, separate probe provides a working optional Cirrus profile by setting
`[CL_WinAccel] fontcaching=0`. The existing VGA font files were present;
disabling driver font caching restored readable Windows text without changing
`linearaddr=64`. Original Horta then produced 33 simultaneous RGB colors in a
45 second capture, with the retained teal cave palette. A second boot repeated
the readable dialogs. This qualifies an optional configured 640×480, 8-bit
reference path; it does not establish historical CPU performance or complete
renderer equivalence. The stopped, read-only
`windows-3.11-reference-cirrus256-ready.raw` is separate from the unchanged VGA
snapshot and main guest. Configurations, hashes and limits are recorded in
[star-trek-cirrus256-qualification.json](star-trek-cirrus256-qualification.json).
Only Horta playback is qualified on this optional profile. A later Ship Panels
Demo attempt did not initialize; those control-panel frames are not native scene
baselines.

A fresh copy with the additional driver setting `devicebitmap=off` now provides
clean original fullscreen output for all eight Ship Panels instruments and all
three Mission cameras. The recordings include 100 Shuttle frames, 100
Chronometer frames with both lamp states and rolling digits, and 3,600 Mission
frames with Scotty's orange/magenta electrical flash. The stopped, read-only
`windows-3.11-reference-cirrus256-bitmap-ready.raw` preserves this separate
profile. [The bitmap-profile evidence](star-trek-cirrus256-bitmap-qualification.json)
records settings, source/capture hashes and limits. It does not qualify the
earlier failed captures or establish whole-port, audio or historical timing
equivalence.

## Local inputs

Research files live outside the repository in
`/home/adamsb6/Work/after-dark-reference-vm/`. Do not commit Windows images,
After Dark installation media, installed guest disks, raw reference
framebuffers or original sound recordings. Deliberately extracted module artwork
is separate: Final Exam's console has its live text removed, an extraction tool,
source hashes and the original asset notice. It is not a redistributed guest
desktop or reference recording.

| Path under the research directory | Purpose |
| --- | --- |
| `media/archive-metadata.json` | Windows source URL and archive checksums |
| `media/Windows for Workgroups 3.11 VMDK.zip` | Downloaded source archive |
| `media/windows-3.11-original.raw` | Preserved converted source disk |
| `windows-3.11-after-dark.raw` | Writable research guest disk |
| `original-guest-config/` | Original guest configuration before adaptation |
| `driver-media/SOURCES.json` | Driver archive URLs and archive/file SHA-256 hashes |
| `driver-media/sb16-win31-1993/` | Creative OEM driver package with `OEMSETUP.INF` |
| `driver-media/sb15-win31-creative1992/SB31/` | Active SB20 driver OEM package |
| `driver-media/sb16-win31-1996/` | Update package requiring an existing driver |
| `driver-media/cirrus-gd5446-win31-v131/` | Optional guest display-driver installer |
| `runtime/` | Local QMP socket and runtime logs |
| `captures/` | Original guest screenshots, recordings and capture manifests |

The user selected the [Windows for Workgroups 3.11 VMDK](https://archive.org/details/windows-for-workgroups-3.11-vmdk).
The downloaded ZIP has SHA-256
`07fa4a507c231f30b34edae4f33a198267852c34e968b7e2ad526951e67bed51`.
The source metadata also records SHA-1
`ae7327ff1e9e6505703dc298c37bd2e0f39d137b` and 12,035,054 bytes.
Keep this source archive unchanged. Take stopped-guest disk copies for distinct
installation/display configurations; the helper does not create disk snapshots
or enforce read-only access to the primary guest disk.

The Creative and Cirrus packages were extracted as archives without executing
their installers on the host. Use the Creative `OEMSETUP.INF` through Windows
Control Panel → Drivers → Add → Unlisted or Updated Driver. The Cirrus package
instead uses its own `INSTALL.EXE` **inside the guest**, starting from generic
VGA. Preserve a working VGA disk copy before changing display drivers.

The first PCM qualification with the **1993 SB16 driver failed**: Media Player could not open the
Windows-supplied `DING.WAV` through MCI. This is a driver compatibility issue,
not evidence of a silent original module. Creative's 1993 shared Wave/MIDI
driver requires an MPU-401 handshake, which QEMU's SB16 does not implement;
its startup MIDI-port warning disables Wave as well. Driver code at segment
2:06f1–075d performs that handshake, and its enable path rejects the resulting
error. Changing the port to zero is not a supported workaround: the getter
normalizes values other than `300`/`330` to its default. That driver was replaced
by the original **1992 SB20** package, whose Wave path has no MPU-401 handshake.
The unused FM driver is not active. Creative software codecs retained from the
earlier installation are not required for these Star Trek PCM resources.

The first SB20 setup attempt under unlimited TCG hit its original unguarded
timing-calibration division. Instruction-counted operation fixed that observed
failure without modifying the driver. See the local
`driver-media/PCM-COMPATIBILITY.md` for code offsets and
`driver-media/SOURCES.json` for package/file hashes. This is an **8-bit PCM**
driver path; it is not a qualified 16-bit SB16 driver configuration.

Both supplied Star Trek floppy root directories were inspected read-only:
disk 1 contains 38 files and disk 2 contains 24, with no subdirectories or
separate registration-card scan, serial-number document or README. Their
installer manifests enumerate executable/support data and the online help;
they do not supply a personalized registration record. The user subsequently
provided the required registration material, and the unmodified installer
accepted it. Do not commit the number or personalized installed executable.

The source floppy SHA-256 values are:

| Source filename in `~/Downloads` | SHA-256 |
| --- | --- |
| `afterdark-20b_startrek_disk1.img` | `07b4a7cf5864893191499303b7281b9f2f37a17b52798f3e91a4053844cec0c1` |
| `afterdark-20b_startrek_disk2.img` | `480846e0a3d6a9cfcc7a95c7fa4b19aa10c38d17b1a32bcbd06d1c4f5ef832e2` |

## Starting and controlling the guest

[tools/reference_vm.py](../tools/reference_vm.py) is the executable source of
the launch configuration. Its current settings are: TCG, Pentium, 32 MiB RAM,
one CPU, IDE raw disk, a virtual RTC starting at `1993-11-08T12:00:00`, Cirrus VGA,
and a Sound Blaster 16 at port `0x220`, IRQ `5`, DMA `1`, high DMA `5`. The
machine speaker and SB16 share the `refaudio` WAV backend. No host speakers are
used. Networking, serial, parallel and the graphical host display are disabled;
there are no configured host shares. QEMU's sandbox is enabled.
The qualified SB20 configuration also passes `--icount-shift 7`, which adds
`-icount shift=7,align=on,sleep=on`. This controls virtual instruction time; it
does not provide cycle-accurate emulation of a physical Pentium.

From the repository, start a prepared **writable research copy** in one terminal:

```sh
python tools/reference_vm.py \
  --socket /home/adamsb6/Work/after-dark-reference-vm/runtime/reference.qmp \
  start \
  --icount-shift 7 \
  --disk /home/adamsb6/Work/after-dark-reference-vm/windows-3.11-after-dark.raw \
  --audio /home/adamsb6/Work/after-dark-reference-vm/captures/session-001.wav
```

The foreground process runs until the guest is stopped. Use a new WAV filename
for every launch; the helper refuses an existing audio output. `--floppy PATH`
adds a read-only raw floppy image. Change media through QMP/HMP only with an
explicit read-only drive option; do not write back to original floppy images.

For a probe that must outlive its launching terminal or tool session, add
`--daemonize --pidfile /tmp/reference-session-001.pid` to `start`. Use a unique
PID filename; its sibling `reference-session-001.log` receives QEMU output.
The helper waits for a working QMP connection before reporting the detached
PID. Stop this guest explicitly with the `stop` command below. Detaching starts
a separate process session before QEMU enables its sandbox; the sandbox flags,
including `spawn=deny`, remain enabled. QEMU's own `-daemonize` forks after its
sandbox setup and fails with that restriction. Foreground research processes
can also be terminated by a tool-session time limit, so their disappearance
alone is not evidence that a guest program hung.

In a second terminal, query or capture the guest:

```sh
python tools/reference_vm.py --socket /home/adamsb6/Work/after-dark-reference-vm/runtime/reference.qmp status
python tools/reference_vm.py --socket /home/adamsb6/Work/after-dark-reference-vm/runtime/reference.qmp screenshot /tmp/guest-frame.png
python tools/reference_vm.py --socket /home/adamsb6/Work/after-dark-reference-vm/runtime/reference.qmp capture /tmp/guest-sequence --seconds 30 --fps 10
python tools/reference_vm.py --socket /home/adamsb6/Work/after-dark-reference-vm/runtime/reference.qmp stop
```

The helper uses [QMP](https://www.qemu.org/docs/master/interop/qemu-qmp-ref.html)
`screendump` for guest framebuffer PNGs and `send-key` for guest input. These
captures do not read the host desktop. It also provides `keys`, `type`, `pause`,
`resume` and `hmp` commands. WAV output uses QEMU's documented
[`-audiodev wav` backend](https://www.qemu.org/docs/master/system/invocation.html).
Stop QEMU before inspecting a final recording or copying its writable disk.

Only one QMP client can own this monitor at a time. A running frame capture
holds that connection; wait for it to finish before issuing another helper
command. Use a new take directory: the capture helper refuses to overwrite an
existing nonempty take. Frame logs include relative monotonic times and a wall
clock timestamp, but these do not align HMP audio automatically. HMP WAV files
omit inactive voice gaps; see the audio qualification's timing limitations.

To enter the guest's configured native full-screen Sleep, send the **verified
Ctrl+Shift+S** shortcut. Main-panel Alt+S opens Setup; within Setup, Alt+H opens
Hot Key and Alt+S opens Sound. The Hot Key selector supports F1–F10 and letters
A–Z with Ctrl/Shift options. `Hotkey=1` in the original preferences is only an
enable flag, not an encoding of the selected combination.

Original engine code also recognizes exact command arguments `CONFIG`, `SLEEP`
and `WAKE`, for example `C:\AFTERDRK\AD.EXE SLEEP`. Segment 9:0cf3–0dac compares
the command argument and dispatches the native requests. These command paths
are **code-proven but not yet guest-verified**; use the observed Ctrl+Shift+S
path for captures until their behavior is separately checked.

## Qualifying sound and original playback

First verify an ordinary PCM WAV in the guest's Media Player. Then verify an
original Star Trek cue, followed by the original Sounder module.
Record the guest driver names, mixer state, sound setting and resulting WAV
format and duration. A nonempty capture containing silence is not a successful
sound check.

All **71** RIFF/WAVE resources in the original `ST_SND.DLL` have format tag 1:
**uncompressed, unsigned 8-bit, mono PCM at 11,025 Hz**. This was checked against
every original `fmt ` chunk. A compressed-codec qualification is not applicable
to this shared library; its earlier description as compressed was incorrect.

The completed ordinary-WAV check is recorded locally in
`captures/sb20-ding-clock-qualification.json`. Source `DING.WAV` is unsigned
8-bit mono at 22,050 Hz; QEMU's output is 44,100 Hz stereo signed 16-bit with
identical channels. Whole-waveform correlation is 0.3745 without clock
correction and 0.9989877 with it. The fitted playback rate is 1.0078507 times
the nominal source rate, close to the SB time-constant prediction of
22,222.22 Hz rather than 22,050 Hz (45 microseconds/sample). The resulting
duration ratio is 0.9922105, versus the predicted 0.99225. Fitted gain is
0.98264 and residual SNR is 26.93 dB. Record this ordinary-WAV qualification
separately from original-module audio and audiovisual alignment.

For the earlier **1993 SB16 package**, OEM installation order is functional:
`SB16SND.DRV` imports `CSPMAN.DLL`,
whose initialization reads `[sndblst.drv] port` from `SYSTEM.INI` and returns
failure unless it is a three-character value such as `220`. Installing Aux
first supplies that setting. Also ensure `CSPMAN.DLL` was copied to the Windows
`SYSTEM` directory; leaving it only in the driver source directory does not
make it available to the normal DLL loader. The original Creative README and
the driver's NE import/initialization code establish these requirements.

For the installed 1992 Star Trek edition, the original installer source identifies
`AD_MME.DRV` as the Windows multimedia sound path. Its preferences use
`[Sound] Mute=NO` and `SoundDriver=AD_MME.DRV` in `AD_PREFS.INI`; the installed
preferences have been checked to select that multimedia driver. The shipped
`AD_MPT.DRV` path uses the PC speaker; capture and label it separately if tested.
QEMU's PC-speaker emulation must not be assumed to reproduce the original
driver's digital speech faithfully. `AD_SB.DRV` is the older direct Sound Blaster
path for Windows 3.0, not the first choice for this Windows 3.11 baseline.

Install the 1992 edition from the user's two original floppies, swapping
read-only images when prompted. Preserve the original images and identify every
installed module/shared-resource file by SHA-256 in the session manifest. The
installer may personalize the installed `AD.EXE`, so its checksum can legitimately
differ from the source. This guest targets the Win16 edition; it is not an
After Dark 4 Windows 95/98 baseline.

## Capture protocol

Use one directory per original module, guest display mode, control profile and
repeat: `captures/star-trek-1992/<module>/<mode>/<profile>/take-001/`. Keep the
original framebuffer dimensions and preserve PNG frames plus lossless WAV
before making viewing copies. Do not resize the original frames to the port's
stage or infer a palette match from a compressed online video.

For each take, save `manifest.json` using the fields in the protocol JSON,
`controls.png` showing the actual original control panel, and `guest-config/`
containing the relevant INI/config files. Record the visible control choices and
raw stored values. Distinguish an untouched original default from an explicit
test override. Record the exact QEMU version and resolved machine type: the
helper currently uses the `pc` alias, whose meaning can change across versions.

Capture initial setup and at least two five-minute runs per module, including
transitions, repeat cycles and supported interactions. Extend to ten minutes
when a gag or clearing sequence has not appeared. A finite recording cannot
prove that every random behavior has been seen. Repeat from a saved, stopped
disk state or a separately documented RAM snapshot where available.

The fixed RTC is an environment control, **not a verified random seed**.
Original module RNG initialization and deterministic guest replay have not been
established. Keep `original_random_seed` null unless recovered and demonstrated;
record the port's seed separately. Do not claim that matching elapsed times
necessarily select the same random scene in both implementations.

`capture` writes `frames.jsonl` with frame index, filename and monotonic request
and completion times, relative to that capture command. It schedules captures
at the requested rate without guaranteeing it. WAV recording starts at VM
launch, so it does **not** share that time origin. Record an independently
measured audio/frame alignment event and offset before comparing cue timing;
do not simply attach the session WAV at frame zero. Validate elapsed time and
actual sample duration before making audiovisual fidelity claims. Avoid guest
input during a take except for a recorded interaction, since input can wake the
screensaver. The original port-watching idle options also need to be recorded
if a future serial/parallel automation channel is introduced.

Keep installation, module-rendering, sound-decoding and audiovisual-sync
qualification as separate results. Update the status manifest only when the
corresponding original guest output has been observed.
