# Handoff — slice 01 (assessment)

## State on disk

**Sibling repo `C:\Users\duart\tinypedal`** — unchanged code, no commits, no merge
in progress, clean working tree (only untracked `.venv/` and `var/`).

The only change is git configuration, and it is intentional:

```bash
git remote -v
# origin   https://github.com/vasco-duarte-oikosofy/tinypedal.git
# upstream https://github.com/TinyPedal/TinyPedal.git      <- added this slice
git rev-parse upstream/master   # d72dad5b (2026-11-29)
git rev-parse v2.53.0           # a12ae3fe (2026-11-06)
```

Upstream tags and `upstream/master` are fetched; submodule refs were refreshed
by the same fetch. **Never push to `upstream`.**

**This mission folder** — plan + slice prompt + four artifacts:
`upstream-delta.md`, `conflict-report.md`, `merge-spike.md`, `proposal.md`.
The trial worktree `/tmp/tpmerge` was deleted (`git worktree list` shows only the
main checkout).

## What is decided, what is not

- Decided (measured): the merge is technically bounded — 3 textual conflicts,
  one file of real integration, and a known list of renames. See
  `01-assess-merge-v2.53/artifacts/proposal.md`.
- **Not decided:** whether to merge. Slice `02-merge-v2.53` is 📋 Planned and
  must not start until the driver accepts the proposal.

## If slice 02 is approved, start here

1. `cd C:/Users/duart/tinypedal && git worktree add --detach /tmp/tpmerge2 master`
   (do the merge in a worktree first; upstream's submodule move needs a re-init
   before any test can run: `git submodule update --init --recursive`).
2. Merge target: `v2.53.0` unless the driver wants the 42 post-tag commits on
   `upstream/master` (they are polish; no restructure).
3. Conflict order that worked in the spike: `.gitignore` (merge both lists, keep
   the four `!` negations after `*.json`) → `async_request.py` (take upstream,
   drop `AF_INET` unless the reconnect symptom returns) → `track_map.py` (take
   upstream wholesale, then re-add `self.map_coords` in `update_map` and the
   `draw_turn_names` call in the new `paintEvent`).
4. Settle the orientation precedence before touching code (packaged
   `display_orientation` vs upstream `minfo.mapping.orientation`).
5. Then the five test scripts, in this order:
   `test_turn_labels.py` → `test_turn_labels_render.py` (fix `FILE` +
   `Configuration` bootstrap) → `test_shipped_placements.py` →
   `test_track_map_widget_labels.py` → `test_lift_and_coast_led.py`.
   Run headless with `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe <script>`.
6. Re-run the sibling's own new tests (`test_async_request.py`,
   `test_lmu_connector.py`, `test_rf2_connector.py`, `test_acc_connector.py`) —
   they need `sys.path` with `.` and `thirdparty`.

## Deferred / open TODOs

- Open an upstream PR for the `csv.Error` loader fix (`558bec7b`); upstream still
  does not catch it. Not part of the merge slice.
- Fork docs still describe the old submodule paths (`pyLMUSharedMemory/` at repo
  root) and the old test list — must be updated in slice 02.
- `tinypedal/turn_labels.py` is 435 lines against this project's 437-line hard
  ceiling: any addition during the merge must be offset, not appended.
- Driver to confirm none of the removed options are in use (LMU RestAPI setup
  import, engine oil/water temperature, brake-temperature `inner_gap`).
