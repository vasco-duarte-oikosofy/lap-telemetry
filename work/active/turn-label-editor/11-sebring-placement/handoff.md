# Handoff — Sebring placement

Commits: lap-telemetry `bf9ef40`; TinyPedal `482ef012`.

## Delivered

- `dev/tools/turn-label-presets.json`: new `sebring-international-raceway` entry
  (0°, all 10 offsets verbatim, 51 added lines, the eight existing presets
  untouched).
- `dev/tools/turn-label-data.js`: rebuilt — 20 tracks, 9 presets.
- Sibling `Sebring International Raceway.turns.json`: `label_offset_m` on all 10
  turns plus `display_orientation: 0`; `s_frac`, names, numbers and anchors
  (499/939/1109/1971/2762/3254/4034/4234/5301/5378 m) unchanged.
- `test_shipped_turn_label_placements.js`: Sebring entry in `SHIPPED`.
- Sibling `tests/test_shipped_placements.py`: Sebring in `TRACKS` and `REVIEWED`
  (10), review image slug `sebring`.

## Verification

- Test-first red: 17 expected failures (preset, rotation, 10 offsets + packaged
  rotation) — `artifacts/test-first-red.txt`.
- Focused wrapper: 248 assertions including the real Qt widget; export wrapper
  23. Exporter `--check` (all 20 tracks), editor generator `--check`, outline
  bake `--check`: clean (`artifacts/freshness.txt`).
- `npm run build`: passes, `dist/compare.html` unchanged.
- Real Qt widget: 10/10 labels placed, 0 dropped, 0 overlaps, all on canvas,
  rotation 0 at both 400 and 600 px (`artifacts/widget/sebring-{400,600}px.png`,
  `artifacts/tinypedal-placements-full.txt`).

## Offset fidelity — three labels fall back (`artifacts/widget-target-boxes.txt`)

Eight of ten labels land exactly at anchor + offset (`stretch 1.00`).

- **400 px — Turn 7 (Gendebien Bend)** target box would end 24 px past the right
  edge, so the planner uses its own placement.
- **600 px — Turn 7 (Gendebien Bend), Turn 8 (Le Mans Curve), Turn 9
  (Sunset Bend, first apex)** target boxes fall 43 px past the right edge,
  7 px past the right edge and 5 px past the left edge respectively.

The offsets are physically larger than the widget's canvas at those sizes: the
driver dragged these three labels out near the edge (the editor's preview does
not refuse an off-canvas placement — slice 08 found the same). Nothing is
dropped or overlapping; only the position differs.

**If those three matter:** ask the driver to re-tune Gendebien Bend, Le Mans
Curve and the first Sunset Bend apex a little further inside in the editor and
re-export — do not edit the preset by hand.

## Activation

`show_turn_name` on, `use_track_orientation: true`, `display_orientation: 0`;
restart TinyPedal or reload the track-map widget. Live confirmation pending.

## Note for the next agent

The Sebring map numbers turns **officially** (1, 3, 5, 7, 10, 13, 15, 16, 17, 17):
both coaching models now declare `number`, so the bake no longer falls back to
positional order. Sunset Bend's two apexes share 17 — the only duplicated number
in the corpus — which the `turns` contract allows for a contiguous run of
sibling ids (`17a`/`17b`). Labels read `T3 Kristensen`, `T7 Hairpin`,
`T10 Cunningham`, `T13 Tower`, `T15 Gendebien`, `T16 Le Mans`, `T17 Sunset` ×2.
