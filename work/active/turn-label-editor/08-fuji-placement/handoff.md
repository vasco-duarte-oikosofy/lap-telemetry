# Handoff — Fuji Speedway placement

Implementation commits: lap-telemetry main `806cf09` (+ the docs commit that adds
this folder); TinyPedal master `bed2ba3b`.

## Delivered

- Archived the driver's v3 input verbatim (`artifacts/driver-placement.json`):
  `track: fuji-speedway_outline`, 0°, 11 offsets, ids identical to the outline.
- `dev/tools/turn-label-presets.json`: new `fuji-speedway_outline` entry (54
  added lines only; the six existing presets untouched).
- `dev/tools/turn-label-data.js`: rebuilt (7 presets).
- Sibling `Fuji Speedway.turns.json`: schema 2, `display_orientation: 0`,
  `label_offset_m` on all 11 turns; `s_frac`, names and anchors unchanged.
- `test_shipped_turn_label_placements.js`: slice 08 entry in `SHIPPED`.
- Sibling `tests/test_shipped_placements.py`: `Fuji Speedway` in `TRACKS` and in
  `REVIEWED` (11), review image slug `fuji`.

## Verification

- Test-first red: 14 expected failures (`artifacts/test-first-red.txt`).
- Focused placement wrapper: 166 assertions pass (172 with
  `PLACEMENT_ARTIFACTS`); export wrapper: 23 pass.
- Exporter `--check` + generator `--check`: clean. `npm run build`: passes,
  `dist/compare.html` unchanged.
- Real Qt widget: 11/11 labels, 0 dropped, 0 overlaps, all on canvas, rotation
  0; review images in `artifacts/widget/fuji-{400,600}px.png`.

## Open finding (needs the driver, not a code change)

`13th Corner` (offset −173.7, +18.3 m) and `Panasonic` (−99.3, +169.7 m) are
placed so far left that the label would start outside the widget: −12 px and
−27 px at 400 px, −22 px and −47 px at 600 px. The planner therefore falls back
to its own rule for exactly those two — which is why they look different from
the editor preview, where placements are drawn without a canvas-bounds check.
9 of 11 land exactly on the driver's offsets.

Do not "fix" this by editing the preset. Either the driver re-tunes those two
inside the widget square, or we decide the fallback is fine. A real fix would
be preview-side (draw the widget bounds / clamp placements in the preview),
which is a separate slice.

## Activation

`show_turn_name` on, `use_track_orientation: true`, `display_orientation: 0`;
restart TinyPedal or reload the track-map widget. Live confirmation pending.
