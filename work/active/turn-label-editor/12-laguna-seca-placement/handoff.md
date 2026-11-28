# Handoff — slice 12 (Laguna Seca placement)

## What is on disk now (lap-telemetry)

- `dev/tools/turn-label-presets.json` → new key `weathertech-raceway-laguna-seca`:
  `version: 3`, `display_orientation: 0`, `label_text: "number-name"`,
  `font_px: 13`, `zoom: 100`, all **12** driver offsets, `source: "driver placement:
  turn-labels-weathertech-raceway-laguna-seca.json"`. Other 9 presets untouched
  (diff is insertions only).
- `dev/tools/turn-label-data.js` — rebuilt: 20 tracks, **10** presets (was 9).
- `dev/scripts/test_shipped_turn_label_placements.js` — `SHIPPED` gains the
  12-turn Laguna entry (slice folder, slug, map name, turn count), which pins the
  archived driver input, the preset and the packaged payload together.
- `work/active/turn-label-editor/12-laguna-seca-placement/` — `prompt.md`,
  `artifacts/driver-placement.json`, `artifacts/widget/laguna-seca-{400,600}px.png`.

## What is on disk now (sibling TinyPedal checkout)

- `tinypedal/data/turn_labels/WeatherTech Raceway Laguna Seca.turns.json` —
  regenerated: `display_orientation: 0` and `label_offset_m` on all 12 turns
  (schema 2). Every other packaged payload untouched.
- `tests/test_shipped_placements.py` — "WeatherTech Raceway Laguna Seca" added to
  `TRACKS` and `REVIEWED` (12), plus its review-image slug mapping
  (`laguna-seca`; without it the images would have been named `barcelona`).

## Verification

- `node dev/scripts/test_shipped_turn_label_placements.js` → **286 assertions
  PASS**, real widget: 12/12 placed, 0 dropped, 0 overlaps, all inside the widget,
  ink painted, packaged `display_orientation: 0` adopted, user override still wins.
- `dev/scripts/test_tinypedal_turn_label_export.js` → 23 PASS.
- `dev/scripts/test_turn_label_editor.js` → 53 PASS (editor boots with the new
  preset; every layout still opens ≥60 % clear).
- `export_turn_labels_for_tinypedal.py --track "…" --check` and
  `build_turn_label_editor.js --check` → both "up to date".
- `npm run build` → no change to `dist/compare.html`.

## Deferred / known

- **Only four of the twelve turns carry a name** — Andretti Hairpin, Corkscrew
  (Turn 8), Corkscrew 8a, Rainey Curve (Turn 9). The rest (`t1`, `t3`…`t7`, `t10`,
  `t11`) are `name: null` in the outline because the baker treats `Turn N` as a
  placeholder, so the widget shows the number alone. Naming them is a map-wide
  decision (and their anchors are numbered 1…12, so `9` is 8A, `10` is Rainey,
  `12` is Turn 11) — deliberately not touched here.
- Live widget confirmation by the driver is still pending, as with every
  placement slice.
