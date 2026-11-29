The Borg cube now preserves the original color and mask as independent device-index planes. Original masked drawing is two operations, `SRCAND` then `SRCPAINT`; converting the white mask to alpha discarded598,298 and276 nonblack color pixels in the three frames. Those1,172 pixels now participate in the original operations.

The qualification uses the original installed1992 `SPACE.AD` and its live three-frame cache in Windows for Workgroups3.11,640×480,256-color Cirrus with device bitmaps disabled. The original controls were Redraw10minutes, Ships3 and Nebulae3. Normal SB20 audio services were installed, and QEMU used `icount shift7,align=on,sleep=on`. The native probe reads cached DDBs and writes its own output files and offscreen test surfaces. It does not patch original code, pixels or controller state. It checks the source RNG and system palette before and after capture.

All19,560 color/mask cache pixels agree between raw `GetBitmapBits` and independent `GetPixel` reads. The complete three masks match the original `ST_MASKS` resources. Each of the16 original source colors maps consistently to one measured device index. Nine actual native GDI composites cover every frame over device background indices0,37 and255:25,584 pixels. Both raw output and pixel reads agree with `(background & mask) | color`. Production Chromium reproduces all25,584 resulting RGB pixels exactly. This includes color beneath white masks rather than only the opaque body.

A second fresh clone, unclocked with the Wave driver disabled solely to bypass old SB20 CPU calibration, produced identical palette, cache pixels and all nine composite results. This repeat supports the static bank/compositing result; it establishes no historical timing or audio behavior. Both guests exited Windows to DOS and stopped cleanly.

The actual native palette has86 unique RGB values among256 device indices. Black repeats at0 and79–245; red, green and blue also have duplicate indices. Cached source indices remain intact. The current Canvas compatibility adapter reconstructs the target using the first matching RGB index, or nearest RGB when outside the palette. The measured backgrounds are canonical matches. Arbitrary retained device-index aliases, cumulative layered ship operations, a whole-module native framebuffer, inherited target-DC color state and original host cadence are **not qualified** by this assay. A retained indexed Space scene and matching native Zoom/Warp cache profiles remain separate work. The older generic Zoom/Warp probe palette differs inside its first79 entries, so those banks cannot simply be relabeled with this profile.

The native test destination DC explicitly uses black text and white background for monochrome expansion. No RGB bitwise OR is used. SystemIQ was left at its original setting. Native fullscreen Sleep stayed at “Watch this space” while the polling probe was active; the successful bank captures use the original Demo path, and the cause of that fullscreen behavior is not asserted.

The small public profile [space-borg-native.json](../tools/data/space-borg-native.json) contains device palette,16-color mapping, hashes and provenance; it contains no bitmap planes. The importer regenerates separate planes from the user's original resources and rejects source/hash mismatches. Private native dumps and guest disks remain outside the repository.

Reproduce the native side with OpenWatcom16 and a read-only probe floppy:

```sh
wcl -bt=windows -ml -l=windows -fe=borgbnk3.exe tools/reference_space_borg.c
```

Run the probe alongside the original Space module, then open its native Demo. Copy `C:\BORG3.BIN` and `C:\BORGRO3.BIN` only after the probe has completed/closed its files. Validate them against the original media:

```sh
python3 tools/qualify_space_borg.py ORIGINAL_DIRECTORY PRIVATE_BORG3.BIN PRIVATE_BORGRO3.BIN --output /tmp/borg-qualified.json
python3 -m unittest discover -s tests -p test_space_borg_native.py
node tests/startrek-space-borg-native.mjs
python3 tools/compare_space_borg_native.py --image /tmp/borg-production.png
```

The existing30 source-controller profiles and60,000 updates still cover initialization, phase retention, movement, admission and respawns independently of the new raster qualification.
