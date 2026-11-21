# Slice 08 — Fuji Speedway placement

Status: ✅ Complete — lap-telemetry `806cf09`, TinyPedal `bed2ba3b`.
Automated QA passed with two documented fallbacks; live-driver confirmation pending.

## Goal

Publish the driver's `turn-labels-fuji-speedway_outline.json` version 3
placement: Fuji Speedway, 0° orientation, all 11 label offsets, following
[`docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md`](../../../docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md).

Input: `artifacts/driver-placement.json` (v3, 0°, 11 labels, ids match the
outline's `fuji-speedway_outline.json` turn ids exactly).

## Acceptance

- All 11 offsets and orientation 0 survive preset → export → widget.
- Real widget renders Fuji at 400 and 600 px: no dropped/overlapping or
  off-canvas labels; review images saved.
- Track-only exporter `--check` and editor generator `--check` clean.
- No other track payload, reference, model, outline or user setting changes.

TinyPedal-only tests:
`bash scripts/test-summary.sh dev/scripts/test_shipped_turn_label_placements.js`
`bash scripts/test-summary.sh dev/scripts/test_tinypedal_turn_label_export.js`
