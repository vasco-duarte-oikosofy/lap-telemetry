# Slice 07 — Interlagos placement (Autódromo José Carlos Pace)

Status: ✅ Complete — lap-telemetry `525ceb5`, TinyPedal `60d59d70`.
Automated QA passed; live-driver confirmation pending.

## Goal

Publish the driver's `turn-labels-autodromo-jose-carlos-pace.json` version 3
placement: Autódromo José Carlos Pace (Interlagos), 0° orientation, all 15 label
offsets — through the runbook in
[`docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md`](../../../docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md).

Input: `artifacts/driver-placement.json` (driver export, v3, 15 labels, 0°).

## Execution

1. Archive the supplied JSON in `artifacts/`; verify the turn IDs against the
   outline (`t1`–`t15`) and leave unrelated dirty files alone.
2. Test first: pin every supplied offset and orientation through the preset and
   the packaged payload; extend the real-widget track list in the sibling
   `tests/test_shipped_placements.py`.
3. Add only the `autodromo-jose-carlos-pace` preset, export only the matching
   TinyPedal map, regenerate the editor data.
4. Review the placement in the editor's TinyPedal preview at 400 and 600 px and
   in the real Qt widget (zero overlaps, on canvas, painted ink).
5. Run ONLY focused TinyPedal tests, `npm run build`, freshness checks; audit
   scope in both repos.
6. Commit on main (sibling on master), record hashes, write handoff/learnings.

## Acceptance

- All 15 exact offsets and orientation 0 survive preset → export → widget.
- Real widget renders Interlagos at 400 and 600 px, no dropped/overlapping or
  off-canvas labels; review images saved.
- Track-only exporter `--check` and editor generator `--check` clean.
- No other track payload, reference, model, outline or user setting changes.

TinyPedal-only tests:
`bash scripts/test-summary.sh dev/scripts/test_shipped_turn_label_placements.js`
`bash scripts/test-summary.sh dev/scripts/test_tinypedal_turn_label_export.js`
