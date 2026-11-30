# Slice 09 — Interlagos re-tune

Status: ✅ Complete — lap-telemetry `3dbce0e`, TinyPedal `6298a24c`.
Automated QA passed; live-driver confirmation pending.

## Goal

Publish the driver's re-tuned Interlagos placement
(`turn-labels-autodromo-jose-carlos-pace (1).json`, v3, 0°, 15 labels) over the
slice-07 placement, following
[`docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md`](../../../docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md).

Seven labels moved (t1, t2, t3, t6, t7, t10, t11); eight are unchanged and the
rotation stays 0°, so this supersedes slice 07's offsets rather than adding a
second placement.

## Acceptance

- All 15 offsets and orientation 0 survive preset → export → widget.
- Real widget renders Interlagos at 400 and 600 px: no dropped/overlapping or
  off-canvas labels; review images saved.
- Track-only exporter `--check` and editor generator `--check` clean.
- No other track payload, reference, model, outline or user setting changes.

TinyPedal-only tests:
`bash scripts/test-summary.sh dev/scripts/test_shipped_turn_label_placements.js`
`bash scripts/test-summary.sh dev/scripts/test_tinypedal_turn_label_export.js`
