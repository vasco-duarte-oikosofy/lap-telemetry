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

- `dev/tools/turn-label-data.js` rebuilt (commit `146a628`): the editor now
  lists Circuit of the Americas (20 tracks, was 19) and its TinyPedal preview
  renders the 14 COTA labels on the real `Circuit of the Americas.svg` at 400 and
  600 px, 0 dropped. The editor test's hard-coded option count was replaced by
  the count the static contract computes, so adding a track no longer fails it.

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

## Reference + model refresh (finished)

Gate on the finalised race: FASTER 2:03.733 → **2:02.437** (lap 14). The plain
updater aborted (the esses brake once where the model has two corners), so the
driver chose `--preserve-geometry t4 t6 t9`. Commits: lap-telemetry `7279ee9`,
TinyPedal `3c20d9a1`.

- Reference: `..._time_02.02.437.parquet` added, `..._02.03.733.parquet` removed.
- Model: names/ids/sides preserved (Big Red, Esses ×3, Bobby Pin, Carousel, The
  Andretti, Turn 7/8/9/12/13/15/19); eleven corners refreshed.
- Outline turns re-baked and COTA's TinyPedal payload re-exported, because the
  map anchors follow the apices (`--check` clean for both).
- Zone overlaps left in place by the choice: `t4/t5` 89 m, `t6/t7` 122 m,
  `t8/t9` 49 m. The exit detector is order-driven, but `entry_detection` reads
  `s_start_m` directly, so a preserved corner's neighbour can report an entry
  from the other corner's braking. Trimming the refreshed neighbours'
  `s_start_m` (t5 → 1250, t7 → 1594, t8 → 1957) or splitting the esses events
  properly is a curation decision, not taken here.

## Notes for the next agent

- The map label is `T<number>`. Fuji, Sebring and the other pre-existing
  outlines still use positional numbering; giving them correct prefixes is now a
  data change (add `number` to their models) plus a re-export, not a tool change.
- Never run update_coach against a recording that is still open. Its `.partN`
  shards gave a bogus "2:00.189" fastest lap and no vehicle metadata at all
  (`ERROR: sessions span vehicles ['']`); after the merge the same session
  reported 2:02.437. Wait for `in_progress: false`.
