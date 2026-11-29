# Original sprite validation

`tholianBackgroundValidate` translates original `AD_MOD47:0b23` dirty selection
and `47:0701` validation, with the `49` list traversal and `51` sprite bookkeeping.
It accepts the forward sprite list and emits the original ordered virtual calls.
The independent source oracle executes those original instructions, with drawing
recorded rather than rasterized. Its1,517 fixed cases include empty rectangles,
disjoint merge candidates, oversized moves, no-op invalidations, image/mask
changes, optional saved-background restoration and pending/nonpending lists.

Sprites hold committed `rect`, pending `next`, saved `size`, and original flags
`resize/image/move/selected/hidden/restore`. `saved` indicates a saved-background
canvas. The background holds `maximum:[width,height]`, `pending`, `restore` and
`sprites`. Validation mutates the flags and committed rectangles. A dirty union
larger than the cache validates twice: once at the old rectangle, commits the
new position, then validates at the new rectangle. It merges later invalid
sprites only while their bounding box fits the cache; rejected intervening
sprites affect advancement of the outer cursor. Empty rectangles follow the
original union rules.

`tholianBackgroundSprite(background,index,kind,value)` translates MoveSprite,
MoveSpriteTo, SetImage/Mask, SetImageRect/MaskRect and InvalidateSprite dirty
semantics. A zero-distance move still queues a real invalidation. Setting an
image or mask pointer alone marks the sprite invalid but does not mark its
background pending; the rectangle setters do both. A later move is based on an
already pending position, as in the original.

The optional third argument to `tholianBackgroundValidate` directly invokes the
original ValidateRect contract: `{rect,exclude,drawExcluded}`. `exclude` is the
forward list index. This preserves RemoveSprite's synchronous redraw before its
list unlink, including its optional excluded-sprite draw in the first reverse
pass. ReorderSprite calls that removal before reinserting the sprite. These
direct requests leave the background's pending flag unchanged. Another192
executed-source cases cover this excluded-sprite path and its partial/full draws.

Virtual calls are retained as numeric `slot` events to avoid conflating source
semantics with a particular subclass:

| Slot | Original sprite operation |
| --- | --- |
|8|Draw (complete sprite)|
|12|DrawPart (clipped rectangle supplied)|
|16|DrawToBackground, **before AdvanceFrame**|
|24|RestorePart|
|32|SavePart|

Tholian's `5:1fcf` vtable overrides slot16 with `5:0e65`, which stamps the web
and consumes texture RNG. Body drawing at slots8/12 does not stamp the web.
Slot16 occurs before `51:0910` commits pending state; however `GetSpriteRect`
already returns `next` whenever the move flag is set. Every callback receives
live state at that exact point. Sprite painting and commits traverse the list
in reverse; the outer dirty scan and restoration passes traverse it forward.

The oracle executes actual base `51:0a7c` SavePart and `51:0bda` RestorePart
with their CopyPixels calls recorded as raster sinks. SavePart clears the
restore flag only when a saved canvas exists and its supplied clip exactly
equals the complete committed sprite rectangle. A partial save retains that
flag and therefore affects the next IsInvalid query. RestorePart leaves the
flags unchanged. The helper preserves this distinction after slot32 dispatch;
subclasses that replace base SavePart need a separately qualified contract.

The source oracle uses only private bounded memory and hash-pinned, read-only
AD_MOD.DLL. Unknown calls, interrupts, code escapes, instruction/time bounds and
callee-save/stack violations fail. Canvas/region calls have no recorded raster
side effects. It does not qualify Windows pixel output, the module's whole
random stream, or blocking dissolve elapsed time. Full-scene qualification still
requires the wrapper to preserve the actual mutation and validation calls.

```sh
PYTHONPATH=/path/to/unicorn:tools python tools/background_validate_oracle.py \
  ORIGINAL/AD_MOD.DLL --output /tmp/background-source.json
node tests/startrek-background-validate.mjs
```
