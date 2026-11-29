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
The original After Dark installer also launched successfully and reached its
personalization dialog. Installation is **blocked at the required serial-number
prompt**; a blank serial was rejected. Local evidence includes
`captures/after-dark-install-start.png`, `captures/after-dark-personalize.png`
and `captures/after-dark-personalize-result.png`. No original module playback
has been verified.

The Creative OEM drivers were installed through the guest Drivers applet from
`C:\SB16DRV`, in the required **Aux → FM → Wave** order. FM/MPU warnings were
observed because those emulated interfaces are unavailable in the current
configuration. PCM playback, original compressed-cue playback and audiovisual
timing qualification remain **pending**; driver installation is a separate
result from successful sound output.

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

## Local inputs

Research files live outside the repository in
`/home/adamsb6/Work/after-dark-reference-vm/`. Do not commit Windows images,
After Dark installation media, installed guest disks, captured original
framebuffers or original sound recordings.

| Path under the research directory | Purpose |
| --- | --- |
| `media/archive-metadata.json` | Windows source URL and archive checksums |
| `media/Windows for Workgroups 3.11 VMDK.zip` | Downloaded source archive |
| `media/windows-3.11-original.raw` | Preserved converted source disk |
| `windows-3.11-after-dark.raw` | Writable research guest disk |
| `original-guest-config/` | Original guest configuration before adaptation |
| `driver-media/SOURCES.json` | Driver archive URLs and archive/file SHA-256 hashes |
| `driver-media/sb16-win31-1993/` | Creative OEM driver package with `OEMSETUP.INF` |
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

The working VGA disk also contains the Creative software codecs in
`C:\\SB16\\ACV`, as its README requires. The unused FM driver was removed from
the active `[drivers]` section after the missing-FM warning; Wave and Auxiliary
remain installed. PCM playback still requires the qualification below.

The first PCM qualification **failed**: Media Player could not open the
Windows-supplied `DING.WAV` through MCI. This is a driver compatibility issue,
not evidence of a silent original module. Creative's 1993 shared Wave/MIDI
driver requires an MPU-401 handshake, which QEMU's SB16 does not implement;
its startup MIDI-port warning disables Wave as well. Driver code at segment
2:06f1–075d performs that handshake, and its enable path rejects the resulting
error. Changing the port to zero is not a supported workaround: the getter
normalizes values other than `300`/`330` to its default. A compatible PCM driver
or more complete sound-card emulator is required before recording originals.

Both supplied Star Trek floppy root directories were inspected read-only:
disk 1 contains 38 files and disk 2 contains 24, with no subdirectories or
separate registration-card scan, serial-number document or README. Their
installer manifests enumerate executable/support data and the online help;
they do not supply a personalized registration record. The required number
must come from the user's original registration material. Do not invent a
number or modify the installer to get past the prompt.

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

From the repository, start a prepared **writable research copy** in one terminal:

```sh
python tools/reference_vm.py \
  --socket /home/adamsb6/Work/after-dark-reference-vm/runtime/reference.qmp \
  start \
  --disk /home/adamsb6/Work/after-dark-reference-vm/windows-3.11-after-dark.raw \
  --audio /home/adamsb6/Work/after-dark-reference-vm/captures/session-001.wav
```

The foreground process runs until the guest is stopped. Use a new WAV filename
for every launch; the helper refuses an existing audio output. `--floppy PATH`
adds a read-only raw floppy image. Change media through QMP/HMP only with an
explicit read-only drive option; do not write back to original floppy images.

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

## Qualifying sound and original playback

First verify an ordinary PCM WAV in the guest's Media Player. Then verify a
compressed original Star Trek cue, followed by the original Sounder module.
Record the guest driver names, mixer state, sound setting and resulting WAV
format and duration. A nonempty capture containing silence is not a successful
sound check.

The OEM installation order is functional: `SB16SND.DRV` imports `CSPMAN.DLL`,
whose initialization reads `[sndblst.drv] port` from `SYSTEM.INI` and returns
failure unless it is a three-character value such as `220`. Installing Aux
first supplies that setting. Also ensure `CSPMAN.DLL` was copied to the Windows
`SYSTEM` directory; leaving it only in the driver source directory does not
make it available to the normal DLL loader. The original Creative README and
the driver's NE import/initialization code establish these requirements.

For the 1992 Star Trek installation, the original installer source identifies
`AD_MME.DRV` as the Windows multimedia sound path. Its preferences use
`[Sound] Mute=NO` and `SoundDriver=AD_MME.DRV` in `AD_PREFS.INI`. The shipped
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
