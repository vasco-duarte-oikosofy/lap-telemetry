# Merge spike — exact commands and results (throwaway)

All of this ran on 2026-11-29. The worktree was deleted afterwards; the sibling
repo has no merge in progress and no modified files.

## 1. Wire upstream (fetch only)

```bash
cd C:/Users/duart/tinypedal
git remote add upstream https://github.com/TinyPedal/TinyPedal.git
git fetch --tags upstream
git fetch upstream master:refs/remotes/upstream/master
```

Submodule fetches fired automatically (`pyLMUSharedMemory`, `pyRfactor2SharedMemory`).

## 2. Merge base and both sides

```bash
git merge-base master upstream/master            # bfc5f693 (2026-05-09)
git rev-list --count bfc5f693..upstream/master   # 351
git rev-list --count bfc5f693..master            # 33
git diff --shortstat bfc5f693 upstream/master    # 235 files, +21962 -11720
git diff --shortstat bfc5f693 master             # 45 files, +2884 -35
comm -12 <(git diff --name-only bfc5f693 master | sort -u) \
         <(git diff --name-only bfc5f693 upstream/master | sort -u)   # 11 files
```

## 3. Conflicts without a working tree

```bash
git merge-tree --write-tree master upstream/master   # exit 1
# conflicted paths: .gitignore, tinypedal/async_request.py, tinypedal/widget/track_map.py
```

## 4. Trial merge in a throwaway worktree

```bash
git worktree add --detach /tmp/tpmerge master
cd /tmp/tpmerge
git merge --no-commit --no-ff upstream/master
# CONFLICT: async_request.py, track_map.py (5 hunks); .gitignore also conflicted
git checkout --ours .gitignore tinypedal/async_request.py tinypedal/widget/track_map.py
git add -A
for t in tests/test_turn_labels.py tests/test_shipped_placements.py \
         tests/test_track_map_widget_labels.py tests/test_turn_labels_render.py \
         tests/test_lift_and_coast_led.py; do
  QT_QPA_PLATFORM=offscreen C:/Users/duart/tinypedal/.venv/Scripts/python.exe "$t"
done
# 5/5 FAIL: removed modules (tinypedal.const_file / tinypedal.setting) and
# renamed calc helpers (rotate_map, distance) — see artifacts/conflict-report.md
```

Clean-up:

```bash
cd C:/Users/duart/tinypedal && git worktree remove --force /tmp/tpmerge
```

## 5. What the trial merge proved *works*

- `tinypedal/setting/default_widget.py` (upstream's rename of
  `template/setting_widget.py`) kept our widget options after auto-merge:
  `use_track_orientation`, `show_turn_name`, `turn_name_color`,
  `turn_name_outline_color`.
- All 20 packaged `tinypedal/data/turn_labels/*.turns.json` files are untouched
  by upstream; `turn_labels.default_data_path()` still resolves.
- `tinypedal/userfile/track_map.py:load_track_map_file()` keeps its 4-tuple
  return and `extension=FILE.EXT_SVG` default, so the render tests only need the
  import rename.
- The four userfile `csv.Error` fixes auto-merge into upstream's rewritten
  loaders, and upstream **still does not catch `csv.Error`**
  (`delta_best.py` still `except (IndexError, ValueError, TypeError)`), so the
  fix remains genuinely fork-only.
- `lift_and_coast_led.py` merges cleanly (upstream kept `LEDBar.paintEvent`).
- `docs/customization.md` auto-merges; our "Lift and coast LED" section survives
  in the merged file.

## 6. Environment notes

- Tests need the repo's venv: Python 3.10.11 + PySide2 5.15.2.1 at
  `.venv/Scripts/python.exe`, with `QT_QPA_PLATFORM=offscreen`.
- Post-merge the submodules live in `thirdparty/`, so any test or launcher that
  hardcodes `pyLMUSharedMemory/` at the repo root must be updated (sibling
  `CLAUDE.md` / `GETTING_STARTED.md` mention the old path).
- `sys.path` for upstream tests is `"."` plus `"thirdparty"`.

## 7. Verdict of the spike

The merge is not a "resolve 3 files" job, but it is also not a rewrite: one file
of real integration (`track_map.py`), two `calc` renames, two test-import
rewrites and one test bootstrap change. Everything else rides upstream's
renames for free.
