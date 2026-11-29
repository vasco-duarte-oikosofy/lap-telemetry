# Learnings — slice 02 (merge v2.53.0)

- **The label hook belongs in `draw_map_image()`, not `paintEvent`.**
  Pre-merge the labels were painted into the cached map pixmap; I put the hook
  in `paintEvent` first, and the widget test caught it immediately: "the widget
  plans a label for every corner — 0/10" plus an empty pixel sample. The pixmap
  is what the tests inspect, and caching labels with the map also stops them
  being re-rendered every frame.

- **20/20 rendered tracks came out pixel-identical across a 351-commit merge.**
  0.0 % differing pixels on a 2 px sample, all 20 files, same 400 px frame. That
  is the strongest evidence this slice produced: upstream's sector-aware path
  builder draws the same ribbon, and our re-anchored labels land on the same
  pixels.

- **Stale submodule directories shadow the new ones.** The merge deleted the
  root gitlinks but left `pyLMUSharedMemory/` and `pyRfactor2SharedMemory/` on
  disk, so `import pyLMUSharedMemory` resolved to the old copy and failed with
  `LMUConstants.INVALID_CAR_INDEX`. Removing the directories fixed it. Watch for
  this on every submodule move.

- **`sys.path` needs `thirdparty/`.** `run.py` adds it at startup; a bare test
  does not, and the API chain (`api_control` → adapters → `pyLMUSharedMemory`)
  fails without it. Now one line in `tests/_tiny_support.py`.

- **Import order matters in the test bootstrap.** Upstream's `api_control` does
  `from .. import cfg` at module import and `APIControl()` reads the config, so
  `tinypedal.cfg` must exist *before* the API control is created. Signals
  (`realtime_state`, `overlay_signal`, `app_signal`) and `container` are created
  in the app's own init function and must be created by the test too.

- **Two upstream renames the shim had to absorb beyond the plan:**
  `ConsumptionDataSet` → `tinypedal.module_info.ConsumptionData`, and
  `create_map_path(coords)` → `create_map_path(coords, sectors)` returning
  `(sector_paths, full_path)`. The shim's `draw_map` helper keeps the tests free
  of both.

- **Upstream's `test_*_connector.py` are manual tools, not headless tests.**
  They attach to a running game's shared memory and fail on an idle machine;
  they are skipped by the runner with a reason.

- **`git add -A` on this repo picks up `.venv/` (3,512 files, 586 k lines)** if
  it is not ignored. It happened once; the commit was reset before pushing and
  `/.venv/`, `/var/`, `/config.lock` are now ignored.

- **Orientation duplication is real, and silent.** Upstream's new
  `minfo.mapping.orientation` and our packaged `display_orientation` are the same
  idea. Adding them rotates twice; `map_orientation()` now gives user settings
  precedence and never sums the two.

- **The fork's own `csv.Error` fix is still fork-only after the merge.**
  Upstream's rewritten loaders still catch only `(IndexError, ValueError,
  TypeError)`; the new test proves both that our fix works and that the bug is
  still upstream's.
