# Handoff — Interlagos placement

Implementation commits: lap-telemetry main `525ceb5` (data + contract test),
the docs commit that adds this slice folder; TinyPedal master `60d59d70`.

## Delivered

- Archived the driver's v3 input verbatim:
  `artifacts/driver-placement.json` — `track: autodromo-jose-carlos-pace`,
  `display_orientation: 0`, 15 labels `t1`–`t15` (matches the outline 1:1, no
  unknown or missing IDs).
- `dev/tools/turn-label-presets.json`: new `autodromo-jose-carlos-pace` entry,
  every offset copied unchanged, appended last (no reformat of the five existing
  presets — diff is 70 added lines only).
- `dev/tools/turn-label-data.js`: rebuilt; the editor now opens Interlagos with
  the placement (Reset restores it).
- Sibling `tinypedal/data/turn_labels/Autódromo José Carlos Pace.turns.json`:
  schema 2, `display_orientation: 0`, `label_offset_m` on all 15 turns. Only
  this packaged payload changed in TinyPedal.
- `dev/scripts/test_shipped_turn_label_placements.js` is now data-driven: one
  `SHIPPED` list entry per placement slice pins the archived input, the preset
  and the packaged payload. Adding a track is one line.
- Sibling `tests/test_shipped_placements.py`: Interlagos added to `TRACKS`;
  the per-turn review block is keyed by `REVIEWED = {track: turn_count}`; the
  review-image env var is now `PLACEMENT_ARTIFACTS` (was
  `BARCELONA_PLACEMENT_ARTIFACTS`).
- `docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md` updated for the `SHIPPED` list,
  `REVIEWED`/`PLACEMENT_ARTIFACTS`, archiving review images, and the
  offset-stretch check below.

## Verification

- Test-first red: 18 expected failures (`artifacts/test-first-red.txt`), then
  green after the preset and the targeted export.
- Focused placement wrapper: **131 assertions pass** (92 before this slice);
  135 when `PLACEMENT_ARTIFACTS` is set, which adds the review-image saves.
- Focused export wrapper (`test_tinypedal_turn_label_export.js`): passes.
- Targeted exporter `--check` and editor generator `--check`: clean.
- `npm run build`: passes, `product/dist/compare.html` unchanged.
- Real Qt widget, Interlagos, packaged orientation:
  - 400 px: 15/15 labels placed, 0 dropped, 0 overlaps, all on canvas, ink.
  - 600 px: same.
  - Every label centre equals `anchor + packaged offset` at 600 px (stretch
    1.000, lateral error 0.00 px). At 400 px `t9` (Pinheirinho) slides one
    planner step outward (stretch 1.12) because it would overlap at that size;
    the other 14 are exact. That is the documented stretch-before-fallback rule.
  - Review images: `artifacts/widget/interlagos-{400,600}px.png` and
    `artifacts/editor-preview/interlagos-{400,600}px.png`.
- TinyPedal-only test rule honoured: no lap-telemetry feature/full suite, no
  Playwright suites, no unrelated guards.

## Activation

No runtime code or user settings changed. Requirements are unchanged from
Barcelona: `show_turn_name` enabled, `use_track_orientation: true` and
`display_orientation: 0` to adopt the packaged rotation; a nonzero user
orientation overrides it. Restart TinyPedal (or reload the track-map widget) to
drop cached labels.

Live-driver confirmation is pending; automated QA is complete. No reference lap,
coaching model, outline, SVG, tracker setting or other track was touched.
