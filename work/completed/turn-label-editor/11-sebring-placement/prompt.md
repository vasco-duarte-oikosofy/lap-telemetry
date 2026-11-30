# Slice 11 — Sebring International Raceway placement

Status: ✅ Complete — lap-telemetry `bf9ef40`, TinyPedal `482ef012`.
Automated QA passed; live-driver confirmation pending.

## Goal

Publish the driver's `turn-labels-sebring-international-raceway.json` (v3, 0°,
10 labels) as Sebring's placement, following
[`docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md`](../../../docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md).

Sebring only got baked turns just now (official turn names: Kristensen Corner,
Hairpin, Cunningham Corner, Tower Turn, Gendebien Bend, Le Mans Curve, Sunset
Bend), so this is its first map payload with offsets.

Input: `artifacts/driver-placement.json` — the 10 ids match the outline exactly
(`1, 3, 5, 7, 10, 13, 15, 16, 17a, 17b`), layout `default`, orientation 0.

## Acceptance

- All 10 offsets and orientation 0 survive preset → export → widget.
- Real widget renders Sebring at 400 and 600 px: no dropped/overlapping or
  off-canvas labels; review images saved.
- Track-only exporter `--check` and editor generator `--check` clean.
- No other track payload, reference, model, outline or user setting changes.

TinyPedal-only tests:
`bash scripts/test-summary.sh dev/scripts/test_shipped_turn_label_placements.js`
`bash scripts/test-summary.sh dev/scripts/test_tinypedal_turn_label_export.js`
