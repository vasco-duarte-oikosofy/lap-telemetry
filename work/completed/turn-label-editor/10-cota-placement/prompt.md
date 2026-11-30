# Slice 10 — Circuit of the Americas placement

Status: ✅ Complete — lap-telemetry `989e0fd`, TinyPedal `95e02196`.
Automated QA passed; live-driver confirmation pending.

## Goal

Publish the driver's `turn-labels-circuit-of-the-americas.json` (v3, 0°, 14
labels) as COTA's first placement, following
[`docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md`](../../../docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md).
COTA only got baked turns in slice 58, so this is also its first map payload
with offsets.

Input: `artifacts/driver-placement.json` — ids match the outline exactly,
including `t16-18`.

## Acceptance

- All 14 offsets and orientation 0 survive preset → export → widget.
- Real widget renders COTA at 400 and 600 px: no dropped/overlapping or
  off-canvas labels; review images saved.
- Track-only exporter `--check` and editor generator `--check` clean.
- No other track payload, reference, model, outline or user setting changes.

TinyPedal-only tests:
`bash scripts/test-summary.sh dev/scripts/test_shipped_turn_label_placements.js`
`bash scripts/test-summary.sh dev/scripts/test_tinypedal_turn_label_export.js`
