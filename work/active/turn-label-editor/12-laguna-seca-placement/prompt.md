# Slice 12 — Laguna Seca placement

**Input:** `artifacts/driver-placement.json` (`turn-labels-weathertech-raceway-laguna-seca.json`,
`version: 3`, rotation `0°`, 12 labels) — the driver's own placement from
`dev/tools/turn-label-editor.html`.

**Outcome:** Laguna Seca's rotation and label offsets ship into TinyPedal as
`display_orientation` + `label_offset_m` on every turn, pinned by the preset and
the placement contract test, with the editor data rebuilt.

**Why it matters now:** `weathertech-raceway-laguna-seca` was the only track with
a packaged anchor set and **no** driver placement, so the widget fell back to its
own placement rule — the one circuit where the driver had no control over where
the names land.

Runbook: [TinyPedal map and turn-label updates](../../../../docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md).
