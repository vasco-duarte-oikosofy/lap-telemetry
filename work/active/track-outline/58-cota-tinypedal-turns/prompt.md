# Slice 58 — COTA turn names and TinyPedal map

Status: ✅ Complete — lap-telemetry `fb0f6e6` (bake) + `8f6537b` (data); TinyPedal `ac98256e`.
Trigger: *"P3/COTA also the turn names and map update for Tinypedal"*.

## Goal

Give Circuit of the Americas real corner names in its coaching model and its
first baked `turns` block, so the TinyPedal map stops drawing an unlabelled
circuit. Reference/model refresh for P3/COTA was requested in the same message
and is **blocked** (see handoff).

## Execution

1. Gate on the COTA/P3 recordings: `FASTER` (2:03.733 → 2:03.492 from the
   2026-06-07 race, the newest COTA recording). The guarded updater aborted:
   `turn 4` and `turn 9` do not reproduce on that lap. No writes.
2. Curated the existing model instead: official names from the circuit
   operator's turn guide, apex sides cross-checked against the lap's steering
   sign, two wrong ids fixed, official turn numbers added.
3. Taught the bake to honour a curated `number` (new map prefix rule + guard),
   baked COTA (14 turns, 7 named), exported its TinyPedal payload.

## Acceptance

- COTA model has no placeholder names, correct apex sides, correct turn numbers.
- Outline `turns` block bakes and `--check` is clean; no other outline re-baked.
- TinyPedal payload packages all 14 corners; the real widget labels every one at
  400 and 600 px with no overlaps.
- No reference, other track, or unrelated data touched.
