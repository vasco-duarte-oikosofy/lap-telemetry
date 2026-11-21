# Handoff — COTA placement

Commits: lap-telemetry `989e0fd`; TinyPedal `95e02196`; docs commit that adds
this folder.

## Delivered

- `dev/tools/turn-label-presets.json`: new `circuit-of-the-americas` entry
  (0°, all 14 offsets verbatim, 66 added lines, the seven existing presets
  untouched).
- `dev/tools/turn-label-data.js`: rebuilt — 20 tracks, 8 presets; the editor
  opens COTA with the placement.
- Sibling `Circuit of the Americas.turns.json`: `label_offset_m` on all 14 turns
  plus `display_orientation: 0`; `s_frac`, names, numbers and anchors unchanged.
- `test_shipped_turn_label_placements.js`: COTA entry in `SHIPPED`.
- Sibling `tests/test_shipped_placements.py`: COTA in `TRACKS` and `REVIEWED`
  (14), review image slug `cota`.

## Verification

- Test-first red: 17 expected failures (preset, rotation, 14 offsets + packaged
  rotation) — `artifacts/test-first-red.txt`.
- Focused placement wrapper: 204 assertions (with review images); export wrapper
  23. Exporter and generator `--check`: clean.
- `npm run build`: passes, `dist/compare.html` unchanged.
- Real Qt widget: 14/14 labels, 0 dropped, 0 overlaps, all on canvas, rotation 0
  (`artifacts/widget/cota-{400,600}px.png`).
- Offset fidelity: 600 px — every label centre is exactly anchor + offset.
  400 px — **Turn 13** is replaced by the planner's own placement because its
  ideal box clips the **Turn 5 Esses** label by 8 × 2 px, and the stretch steps
  along its chosen direction are too small to clear it. The other 13 are exact.

## If Turn 13 matters at 400 px

Ask the driver to nudge Turn 13 a little further right/up (its offset is
93.2 / −3.2 m; T5's label box reaches into it). Do not edit the preset to
"fix" it — a re-export from the editor is the supported path.

## Activation

`show_turn_name` on, `use_track_orientation: true`, `display_orientation: 0`;
restart TinyPedal or reload the track-map widget. Live confirmation pending.
