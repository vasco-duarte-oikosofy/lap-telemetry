# Mission: merge upstream TinyPedal into our fork

**Goal:** bring the sibling TinyPedal checkout (`C:\Users\duart\tinypedal`) back in
line with upstream (TinyPedal/TinyPedal) without losing the three things this
project keeps there — turn-name labels on the track map, the lift-and-coast
centre LEDs, and two data-loader fixes — and decide, with evidence, whether that
merge is worth doing at all.

**Why now.** The fork's `master` left upstream on 2026-05-09 (`bfc5f693`). Since
then upstream shipped 351 commits, including a full package restructure
(`template/` → `setting/`, `setting.py` → `configuration.py`, `const_*.py` →
`constant.py`, submodules → `thirdparty/`, `api_connector.py` and `loader.py`
gone) and a rewritten track-map drawing path. Every month of drift makes the
re-integration of our label code more expensive.

**Spec / references:**
- upstream `docs/changelog.txt` (v2.47.0 … v2.53.0 + WIP)
- this mission's `01-assess-merge-v2.53/artifacts/` — measured delta, conflicts,
  spike results, proposal
- fork-only work: `work/completed`/`active/tinypedal-lico-led`, and the turn-label
  feature described in sibling `CLAUDE.md` + lap-telemetry
  [`docs/specs/MAP_TURN_NAMES.md`](../../../docs/specs/MAP_TURN_NAMES.md)

**Where it lives:** the sibling TinyPedal checkout. This folder only holds the
planning artifacts.

**Tests:** TinyPedal-only work, per `AGENTS.md` — the sibling headless scripts in
`tinypedal/tests/` (`test_turn_labels*.py`, `test_shipped_placements.py`,
`test_track_map_widget_labels.py`, `test_lift_and_coast_led.py`, plus upstream's
`test_async_request.py` / `test_*_connector.py`). Do **not** run the
lap-telemetry feature or full suites for this mission.

---

## Vertical slices

| Slice | Status | Vertical outcome |
|---|---|---|
| [`01-assess-merge-v2.53`](01-assess-merge-v2.53/prompt.md) | ✅ Done — assessment only, no merge (`e7a49a6`) | Measured the upstream delta (351 commits, 235 files, +21,962/−11,720), the fork delta (33 commits, 45 files), ran a throwaway `git merge-tree` + trial merge, and recorded exactly what breaks: 3 textual conflicts and 5/5 turn-label test scripts failing on removed modules. Proposal: **merge is worth it, as one dedicated slice, before the next upstream restructure** |
| [`02-merge-v2.53`](02-merge-v2.53/prompt.md) | ✅ Done — sibling TinyPedal `87ac70c9` (merge) + `6b98f3d0` (tests) | Upstream `v2.53.0` merged, label feature re-integrated onto the sector-aware map path, fork docs updated. Test-first: 10/10 scripts green before the merge, 11/11 after; all 20 shipped placements render pixel-identically; 73/73 widgets construct from the driver's real preset |

**Mission status:** ✅ Complete — moved to `work/completed/tinypedal-upstream-merge/`.
Both slices are done and the driver confirmed the merged overlay in a live stint
(the only layer the headless suite cannot cover: module threads, API polling,
in-race behaviour). The fork now tracks upstream `v2.53.0` with the turn-label,
Lift-and-Coast LED and data-loader work re-integrated on top.

---

## References

- `work/completed/tinypedal-lico-led/` — previous TinyPedal mission; same layout
  (planning here, code in the sibling repo)
- Sibling `CLAUDE.md` — how the fork is set up and which tests exist
- `docs/TESTING_LESSONS.md` — before touching any test script
