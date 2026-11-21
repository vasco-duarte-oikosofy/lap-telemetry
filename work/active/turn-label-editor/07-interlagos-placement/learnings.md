# Learnings — Interlagos placement

- The input's `lap_length_m` (4299.7 m) differs from the outline's authoritative
  axis (4304.6 m, which the packaged payload uses). It is informational only:
  copying it would shift every `s_frac`. Nothing to reconcile.
- The exported payload renders `"display_orientation": 0` followed by a bare
  `,` line (the `render()` join quirk). Barcelona already ships it that way; it
  is valid JSON, so leave the renderer alone rather than churning every payload.
- The widget's planner applies the offset as sim metres with **Y negated**
  (`-dy_m`), because TinyPedal maps are Y-down. A probe that forgets the flip
  reports "labels are perpendicular to the offsets" — a false alarm. Divide
  `label centre - anchor` by the packaged offset to get the true stretch.
- Stretch is the only thing the driver's data cannot predict: at 400 px
  Interlagos `t9` needs one 1.12 step outward. 600 px is exact everywhere. Do
  not "fix" that by editing the preset; re-tune only if the driver finds the
  nudged label misplaced in-sim.
- Playwright scripts must run from the repo root (module resolution), so a
  throwaway preview screenshot script has to live in the repo, not in `/tmp`;
  delete it after use. This is how the editor-preview review images were made.
- `scripts/test-summary.sh` prints only the one-line summary on success, which
  hides the per-track widget detail. Run the sibling
  `.venv/Scripts/python.exe tests/test_shipped_placements.py` directly when you
  need to see the Interlagos section.
- The test file's hard-coded Barcelona block made this shipment either a
  copy-paste or a loop; the loop (one `SHIPPED` entry) is what let the sibling
  review block become `REVIEWED = {track: count}` in a five-line change.
