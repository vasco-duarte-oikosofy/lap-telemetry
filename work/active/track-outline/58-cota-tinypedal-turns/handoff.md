# Handoff — COTA turn names and TinyPedal map

Commits: lap-telemetry `fb0f6e6` (bake + guard), `8f6537b` (model + outline),
docs commit that adds this folder; TinyPedal `ac98256e`.

## Delivered

- `product/data/track-coaching/circuit-of-the-americas_dkr-engineering-4-elms25.json`:
  real names (Turn 1 — Big Red, Turns 4/5/6 — Esses, Turn 11 — Bobby Pin,
  Turn 16-18 — Carousel, Turn 20 — The Andretti), spoken aliases for those,
  `Turn N` for the officially-numbered rest, correct `apex_side` (+manual
  source) on all 14, two ids fixed (t16 → t15, t17 → t16-18), and an explicit
  `number` per corner.
- `dev/scripts/bake_outline_turns.py`: uses a corner's curated `number` for the
  map label, falling back to its position. Models without the field bake
  byte-identically to before.
- `dev/scripts/test_outline_turns.js`: outline numbers must be positive, unique
  and increasing along the lap, not exactly 1..n.
- `product/data/track-outlines/circuit-of-the-americas.json`: first `turns`
  block (14 corners), anchors/outward/tangent baked from the 2:03.733 reference.
- Sibling `tinypedal/data/turn_labels/Circuit of the Americas.turns.json`: new
  packaged payload, `number` = official turn number.

## Verification

- `bake_outline_turns.py circuit-of-the-americas --check`: clean.
  `--all --check` still reports 16 stale outlines (pre-existing: their models
  were renamed after the last bake) — untouched.
- `export_turn_labels_for_tinypedal.py --track "Circuit of the Americas" --check`:
  clean.
- `test_outline_turns.js` 46 assertions, `test_tinypedal_turn_label_export.js` 23,
  `test_shipped_turn_label_placements.js` 166, `test_curated_utf8_names.js` 4.
- Sibling `tests/test_turn_labels_render.py`: 245/245 corners labelled at 600 px,
  241/245 at 400 px, all tracks inked, no overlaps.
- `npm run build`: passes, `dist/compare.html` unchanged.

## Blocked: the P3/COTA reference + model refresh

Gate says FASTER (2:03.733 → 2:03.492, 2026-06-07 race lap 6), but the guarded
updater aborts:

```
ABORTED - curated corners not reproduced on this lap: turn 4, turn 9
Corner check: model has 14, lap yields 12 (12 matched, 0 geometry preserved)
```

On that lap the esses give **one** light braking event (apex 1365 m, 1118–1374)
instead of two, so `t5` claims it (74 m) and `t4` (1209 m, 156 m away) has
nothing within the 150 m match window. Same story for `t8`/`t9`: a single event
at 1881 m is claimed by `t8` (26 m) and `t9` (1968 m, 87 m) is left over.

Options, none taken yet: leave it as is (current reference stays 2:03.733);
`--preserve-geometry t4 t9` (refreshes the other 12 and the reference, but `t5`
and `t8` zones would then overlap the preserved `t4`/`t9`); or
`--allow-unmatched` with explicit approval. If the model is refreshed later, the
COTA turns must be re-baked (`bake_outline_turns.py circuit-of-the-americas`)
and its TinyPedal payload re-exported, because anchors follow the apices.

## Notes for the next agent

- The map label is `T<number>`. Fuji, Sebring and the other pre-existing
  outlines still use positional numbering; giving them correct prefixes is now a
  data change (add `number` to their models) plus a re-export, not a tool change.
