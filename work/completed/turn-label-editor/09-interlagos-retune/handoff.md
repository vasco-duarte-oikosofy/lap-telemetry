# Handoff — Interlagos re-tune

Implementation commits: lap-telemetry main `3dbce0e` (+ the docs commit that adds
this folder); TinyPedal master `6298a24c`.

## Delivered

- Archived the re-tune verbatim (`artifacts/driver-placement.json`): v3, 0°, 15
  offsets, ids identical to the outline.
- `dev/tools/turn-label-presets.json`: the `autodromo-jose-carlos-pace` entry's
  `labels` replaced (7 changed: t1, t2, t3, t6, t7, t10, t11), `source` updated.
  The other six presets are untouched.
- `dev/scripts/test_shipped_turn_label_placements.js`: the Interlagos `SHIPPED`
  entry now pins slice 09's artifact (the contract tracks the current placement,
  not the superseded one).
- `dev/tools/turn-label-data.js`: rebuilt.
- Sibling `Autódromo José Carlos Pace.turns.json`: 7 `label_offset_m` values
  changed; `display_orientation`, `s_frac`, names and anchors unchanged.

## Verification

- Test-first red: 8 expected failures — the preset assertion plus exactly the 7
  retuned labels (`artifacts/test-first-red.txt`).
- Focused placement wrapper: 166 assertions (172 with `PLACEMENT_ARTIFACTS`);
  export wrapper: 23. Exporter and generator `--check`: clean.
- `npm run build`: passes, `dist/compare.html` unchanged.
- Real Qt widget: 15/15 labels, 0 dropped, 0 overlaps, all on canvas, rotation 0
  (`artifacts/widget/interlagos-{400,600}px.png`).
- Offset fidelity: every label centre equals anchor + packaged offset at 600 px;
  at 400 px `t9` and `t14` slide one 1.12 planner step outward to avoid a
  collision (same class as slice 07 — planner behaviour, not data).

## Activation

`show_turn_name` on, `use_track_orientation: true`, `display_orientation: 0`;
restart TinyPedal or reload the track-map widget. Live confirmation pending.
