# Learnings — Sebring placement

- **The preset is not what the widget draws.** The offsets reach the widget only
  after `export_turn_labels_for_tinypedal.py --track "<map name>"` rewrites the
  packaged payload *and* `build_turn_label_editor.js` rebuilds the editor data.
  The editor generator inlines the packaged payload, so export first, rebuild
  second; both have a `--check`, and both were `STALE` before this slice ran.
- **"Placed" is not "where the driver put it".** The counts the sibling test
  asserts (10/10 placed, 0 dropped, 0 overlaps, on canvas) all pass while three
  labels are drawn by the planner's own rule instead of the driver's offset.
  Only the stretch report distinguishes them: `(label centre − anchor) /
  packaged_offset` is `1.00` where the placement was honoured. Compute it with
  the widget's *own* `anchor_turns(...)` inputs (`map_orient_deg`, `map_range`,
  `map_scale`, `map_offset`, `units_per_metre = path_length(coords)/lap_length`);
  dividing the pixel delta by offset metres gives the map's px/m scale (~0.27 at
  400 px, ~0.44 at 600 px) and reads as a fake "uniform stretch", not as `1.00`.
- **A larger widget can honour fewer placements.** Label boxes grow with map
  size while the offset scales too, so a label parked near the edge leaves the
  canvas at 600 px even though it fitted at 400 px (T7 fits neither, T8/T9 fit
  400 but not 600). Do not assume 600 px is the safe case.
- **The editor preview does not refuse a placement that lands off the canvas**
  (also seen in slice 08). The driver's export can therefore be unshippable as
  drawn, and the only correct response is to ask for a re-tune, not to clamp or
  retune the data ourselves.
- Sebring's baked turns arrived in the same session as this placement (official
  turn names, commit `dff1170`), so the payload's `s_frac`, names and anchors had
  to stay byte-identical through the placement export — the export script does
  that by construction, and the contract test pins it.

- **One official turn can have two apexes.** Sunset Bend is T17a/T17b and both
  map labels must read `T17`; the `turns` contract now permits a repeated
  number only for a contiguous run of sibling ids sharing a number base, so a
  duplicate can never mean two different corners. Neither renderer keys labels
  by number (they keep a list), so the repeat is safe in the widget and on the
  compare page.
- **Models, not the bake, own the numbers.** `number` is copied from the
  coaching model when present; without it the bake writes positional order. So
  "official numbering" is a per-model data decision (COTA already did it), and
  it only reaches the map through a bake + export + editor rebuild chain.
