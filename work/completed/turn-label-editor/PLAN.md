# Mission: Turn Label Editor

**Goal:** Place TinyPedal's corner-name labels by eye, on any track, and choose
the map rotation that fits the LMU screen — instead of guessing numbers in the
label JSON and re-running `export_turn_labels_for_tinypedal.py` to see the
result.

**Why now.** The Paul Ricard ELMS refresh (slice 54) showed the cost of working
blind: a 22 m apex change silently pushed a label into its neighbour and only the
TinyPedal widget test noticed. Placement is a *visual* decision — it needs a
canvas, a drag handle and a rotation slider, not a diff.

**Where it lives:** `dev/tools/turn-label-editor.html` — a standalone dev tool
(generated, single file, opens via `file://` like `dist/compare.html`).

**Feature tests:** `bash scripts/test-summary.sh --feature turn-label-editor`

---

Runbook: [TinyPedal map and turn-label updates](../../../docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md).

## Vertical slices

| Slice | Status | Vertical outcome |
|---|---|---|
| `01-visual-editor` | ✅ `6358258` | `dev/tools/turn-label-editor.html` — single file, opens via `file://`, 19 tracks with baked turns, per-label drag + arrow nudge, `-180…+180°` rotation slider (= TinyPedal `display_orientation`), zoom/font/text mode, localStorage persistence, JSON copy/download. Generated from a template + the outlines (`--check` guards staleness); Playwright test drives the real page |
| `02-drag-fix-and-import` | ✅ `67053fc` | Vertical drag was inverted (labels were drawn Y-mirrored while offsets were stored correctly) — fixed and direction-pinned in the test. Placement files can now be **imported** (button or drag-drop), export format is `version: 2`, and `version: 1` files are repaired with a rotation-aware Y mirror. The driver's Imola placement (‑96°, 11 labels) ships in `dev/tools/turn-label-presets.json` and is what Imola opens with; Reset restores presets. Tool split into app + ui + generated data (the old single file was exactly at the 437-line ceiling), with a real `file://` smoke test |
| `03-tinypedal-preview` | ✅ `6decc35` | **TinyPedal preview tab**: renders the widget's own recorded map SVG, `display_orientation` rotation, `scale_map` fit/margin, `font_size` rule and `plan_turn_labels` placement, with the editor's placement applied on top; widget size 250–800 px. Exposed that the editor's rotation had the opposite sign from TinyPedal's `rotate_coordinate` — the editor now uses the widget's convention and `version < 3` files are migrated by negating the angle (Imola ‑96° → +96°, same picture). Export is `version: 3` |
| `04-ship-placements` | ✅ `f653a8c` | The four driver placements (Imola ‑89°, Paul Ricard ELMS 0°, Silverstone National 35°, Monza Curva Grande 0°) are **packaged into TinyPedal** by the export script as `label_offset_m` + `display_orientation` (schema 2), and the widget draws them: `plan_turn_labels` places offset labels first (falling back to the rule only if one would overlap or leave the widget) and `map_orientation()` adopts the packaged rotation unless the user sets one (`use_track_orientation` to opt out; negative angles no longer clamped to 0). New sibling test `test_shipped_placements.py` (46 assertions) + wrapper here |
| `06-barcelona-placement` | ✅ `6236b3e`; TinyPedal `a5cf854e` | Barcelona driver placement (0°, 14 offsets), targeted export, 400/600 px widget QA, linked update runbook and explicit TinyPedal-only testing rule; live confirmation pending |
| `05-pr-400px-placement` | ✅ `d1a9d3a` | Paul Ricard ELMS re-tuned at the 400 px preview and re-shipped (16/16 labels, 0 dropped, 0 overlaps at 400 and 600 px; placement stretch median 1.00). Fixed why the 400 px check misled: the preview measured with the page font, while the widget uses Consolas Bold + 0.085 em stroke — the preview now mirrors that. The widget now **stretches a colliding placement** along its own direction before falling back to its rule, and the render harness passes `units_per_metre` like the real widget |
| `07-interlagos-placement` | ✅ `525ceb5`; TinyPedal `60d59d70` | Interlagos driver placement (0°, 15 offsets) shipped: preset pinned by the contract test, targeted export of `Autódromo José Carlos Pace.turns.json`, editor data rebuilt, real-widget QA at 400/600 px (15/15 labels, 0 dropped, 0 overlaps, 14 exact offsets + `t9` nudged one 1.12 step at 400 px). Widget test list/review block is now data-driven instead of Barcelona-specific; runbook updated (`SHIPPED` list, `PLACEMENT_ARTIFACTS`, offset-stretch check). Live confirmation pending |
| `08-fuji-placement` | ✅ `806cf09`; TinyPedal `bed2ba3b` | Fuji Speedway driver placement (0°, 11 offsets) shipped: preset keyed by the outline stem `fuji-speedway_outline`, targeted export, editor data rebuilt, 400/600 px widget QA (11/11 placed, 0 overlaps; 9 exact offsets, 13th Corner + Panasonic fall back because their placed labels start 12–47 px outside the widget). Found that the editor preview draws placements without a canvas-bounds check. Live confirmation pending |
| `09-interlagos-retune` | ✅ `3dbce0e`; TinyPedal `6298a24c` | Interlagos re-tune (0°, 7 of 15 offsets changed: t1/t2/t3/t6/t7/t10/t11) shipped over slice 07, targeted export, editor data rebuilt, 400/600 px widget QA (15/15 placed, 0 overlaps; 600 px all exact, 400 px t9+t14 one 1.12 step). Live confirmation pending |
| `10-cota-placement` | ✅ `989e0fd`; TinyPedal `95e02196` | Circuit of the Americas first placement (0°, 14 offsets) shipped on the slice-58 baked turns; targeted export, editor data rebuilt (20 tracks, 8 presets), 400/600 px widget QA (14/14 placed, 0 overlaps; all exact at 600 px, Turn 13 falls back at 400 px because it clips T5 Esses by 8×2 px). Live confirmation pending |
| `11-sebring-placement` | ✅ lap-telemetry `bf9ef40`; TinyPedal `482ef012` | Sebring International Raceway first placement (0°, 10 offsets) shipped on the freshly baked official turn names; targeted export, editor data rebuilt (20 tracks, 9 presets), 400/600 px widget QA (10/10 placed, 0 dropped, 0 overlaps; 7 exact offsets, **Gendebien Bend** falls back at 400 px, and **Gendebien Bend / Le Mans Curve / first Sunset Bend apex** at 600 px because their placed boxes leave the canvas). Re-tune requested; live confirmation pending |
| `12-laguna-seca-placement` | ✅ lap-telemetry `f4853a8`; TinyPedal `9ce045d9` | WeatherTech Raceway Laguna Seca first placement (0°, 12 offsets) shipped on the 12 baked anchors — the last track still label-placed by the widget's fallback rule: targeted export, editor data rebuilt (20 tracks, 10 presets), 400/600 px widget QA (12/12 placed, 0 dropped, 0 overlaps, all inside the widget; every offset exact, rotation 0 adopted and a user rotation still wins). Only Andretti, Corkscrew, 8a and Rainey carry names — the other eight ship as numbers. Live confirmation pending |
