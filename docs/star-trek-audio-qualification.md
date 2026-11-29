# Original Windows audio checks

Original Windows 1992 module playback independently confirms that Final
Frontier uses resource **1005**, and Brain Cells uses **1800–1803 and 1902**.
The former importer incorrectly assigned resource 1800 to Final Frontier by
assuming that successive modules owned successive hundred-sized ranges.

These checks used the original modules installed in Windows for Workgroups 3.11,
After Dark's AD_MME.DRV, Creative's SB20SND.DRV and an emulated QEMU SB16.
Playback went to local WAV files without host speaker output. Source and capture
hashes, fit windows, parameters, and complete numerical results are recorded in
[star-trek-audio-references.json](star-trek-audio-references.json), under
`originalGuestPlayback`. The private original audio files are not committed.

| Original module | Resource | Full-source correlation | Residual SNR |
| --- | ---: | ---: | ---: |
| Final Frontier | 1005 | 0.99809 | 24.17 dB |
| Brain Cells | 1800 | 0.99645 | 21.46 dB |
| Brain Cells | 1801 | 0.99286 | 18.40 dB |
| Brain Cells | 1802 | 0.99109 | 17.43 dB |
| Brain Cells | 1803 | 0.95239 | 9.89 dB |
| Brain Cells | 1902 | 0.98548 | 15.27 dB |
| Frontier capture vs Brain Cells negative control | 1800 | 0.06827 | −23.30 dB |

Each comparison uses the entire known source sample, allowing capture padding
and a bounded constant sample-clock adjustment. It does not select a favorable
short fragment. The Frontier fit independently searches within ±2%; it measures
a duration ratio of 0.99225781, onset near 0.000091 seconds and 26.304 ms trailing
padding. Its captured duration of 14.3771 seconds therefore need not equal the
14.4627 second source duration.

The measured ratio is consistent with a 22050 Hz output stream played using the
Sound Blaster's integer 45 µs period (22222.222 Hz, predicted ratio 0.99225).
The original cue WAVs are 11025 Hz, but predicting the hardware clock directly
from that source rate gives the wrong result: the playback path can resample
before sending samples to the device. This is why the comparator reports the
measured ratio separately from its conditional source-rate prediction.

Ordinary Windows DING.WAV provides a separate output check: after clock
correction its correlation is 0.998988 and residual SNR 26.93 dB. The uncorrected
correlation of 0.375 reflects accumulated phase drift rather than different
sample content.

**Audio-stream offsets are not wall or video-frame timestamps.** QEMU's HMP
`wavcapture` omits periods when no voice is active: a roughly 4 second wall-time
DING test produced only 0.553 seconds of WAV. Accordingly, these measurements
qualify cue identity. They do not qualify audiovisual alignment, renderer cue
timing, scene sequencing, or other modules' playback. Final Frontier's visual
sequence remains a separate investigation.

Reproduce a full-cue comparison with the research NumPy/SciPy environment:

```sh
python tools/qualify_pcm.py source-1005.wav frontier-original.wav \
  --rate 22050 --max-clock-ppm 20000 --output frontier-check.json
```

For a cue inside the longer Brain Cells capture, use `--capture-start` and
`--capture-seconds` with the
window recorded in the JSON. These are WAV-stream positions only. The
comparator never plays audio or contacts the VM.

The supplied Windows MME sound path also uses one replacing playback channel.
`AD_MOD` forwards to `AD_SND`, whose MME driver calls Windows `sndPlaySound`;
the supplied Windows 3.11 memory-sound path resets unfinished playback before
loading the next sound. Star Trek now opts into an exclusive browser channel,
including cancellation of older pending decode requests. The original file
hashes and call sites are in [the channel audit](star-trek-audio-channel.json),
with deterministic coverage in `tests/audio-exclusive.mjs`. This establishes
replacement semantics; module event order and audiovisual timing still need
their own checks.

Brain Cells' ambient/arrival order now has its own
[original whole-frame audit](star-trek-brain-audio-order.json): ambient plays
before cell updates, so an arrival in the same frame replaces ambient. The
renderer also preserves the original random draw order and shared deadline.
These controlled source traces establish event ordering, without inferring
native video or audio clock alignment.

Scotty's Files now imports all eleven reachable computer cues and follows the
[original sound/director state machine](star-trek-scotty-audio.json), including
non-repeating annotation choices, strict clip deadlines, trailing text line
requests and the original stage order. The bounded probe executes76 original
sound cases and101 director decisions. Widget completion/line-change inputs
are explicit contracts; production text and bitmap animation still use the
previously documented display-speed normalization. This is source-backed
selection/order coverage, without a claim of native Scotty AV timing or
waveform qualification.
