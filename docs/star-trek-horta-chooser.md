# Horta tunnel selection

The production Horta actors now use the original nested tunnel chooser. The
previous code tried thirty slots in a fixed direction and left the previous
slot unchanged after an occupied-path rejection. The original has separate
loops: the outer loop chooses direction, and the inner loop chooses a slot.
Rejected occupied paths change the previous slot too. It also discards its
thirtieth outer attempt even when that attempt otherwise found a valid path.
These details change subsequent paths and random draws.

`firstHortaChoose` preserves those rules, the original 75–149 ms interval and
source redshirt-clearance predicates. The clearance helper inspects up to ten
active redshirt records on the same path, taking their direction into account.
The original excludes a 65-pixel neighborhood and prevents entering an
unvisited opening from offscreen while it contains redshirts. The existing
simplified redshirt animation is still being replaced; qualification of this
helper does not establish that encounter integration.

The independent oracle executes hash-pinned original `HORTA3:03ff`,
`HORTA7:19ba` and `HORTA6:155a/164b` instructions in bounded private memory.
Its 726 cases cover three viewport widths, single and multiple slots,
unavailable and occupied slots, prior selection, both directions, completed
visits, desktop clearing and clearance boundaries. Application results match
all returned fields and final PRNG state. The fixture contains numeric test
inputs and results, without original executable code or artwork.

The image-bounds service supplies the original frame-zero 30×30 dimensions;
the clock service returns a declared value. Native drawing, the full redshirt
controller and whole-module callback timing remain separate qualifications.

```sh
PYTHONPATH=tools python3 tools/generate_horta_chooser_fixtures.py ORIGINAL_DIRECTORY --output /tmp/horta-chooser.json
node tests/startrek-horta-chooser.mjs
AD_STAR_TREK_SOURCE=ORIGINAL_DIRECTORY python3 -m unittest discover -s tests -p test_horta_caves.py
```

Original-code regeneration additionally needs the optional Unicorn research
dependency. The installed application only runs the JavaScript translation.
