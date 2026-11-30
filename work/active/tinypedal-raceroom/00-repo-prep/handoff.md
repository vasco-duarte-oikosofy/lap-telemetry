# Slice 00 — handoff

## State on disk

**Sibling repo `C:\Users\duart\tinypedal`, branch `master`:**

| Commit | What |
|---|---|
| `22794bb0` | fork rails: `docs/FORK.md`, `docs/fork-baseline.txt` (`v2.53.0`), `docs/fork-touchpoints.txt` (10 paths), `tests/test_fork_manifest.py` |
| `af60fe5d` | manifest diffs the **working tree** instead of `HEAD` |
| `bc213ff4` | remote topology documented in `docs/FORK.md` |
| `0865043c` | Spa-Francorchamps turn-label placement committed |

Remotes (all three, deliberately):

```
upstream  TinyPedal/TinyPedal.git                        fetch tags only, never push
private   vasco-duarte-oikosofy/tinypedal-private.git    every fork commit; master tracks private/master
origin    vasco-duarte-oikosofy/tinypedal.git            PUBLIC publication copy, lags
```

`master` == `private/master` == `bc213ff4` at slice close (Spa commit is `0865043c`,
which came before it). Working tree clean.

**Gate commands** (run in the sibling repo):

```bash
.venv/Scripts/python.exe tests/run_all.py            # 13/13 — the floor
.venv/Scripts/python.exe tests/test_fork_manifest.py # delta declared + enforced
```

## What is ready for slices 01–03

- **`$R3E` open-only is proven**, not assumed: `OpenFileMappingW` returns NULL +
  `ERROR_FILE_NOT_FOUND` for an absent mapping, opens an existing one, and an
  opener can close without disturbing the owner. See `learnings.md` for the
  spike output. This is what makes both the design and the synthetic-mapping
  tests sound.
- **Struct source corrected**: `allDriversOffset` (not `allCarsOffset`),
  flat `versionMajor`/`versionMinor`, `numCars` + `driverData[128]` at the tail.
  The spec and slice 01 prompt now match `rehud/Models/R3E.cs`.
- **`active()` is a field mapping**, not a heuristic: `gameInMenus`,
  `gameInReplay` → inactive; `gamePaused` → paused; otherwise active. Slice 03's
  prompt and the spec both updated.
- **Footprint pre-registered**: 5 upstream files / 6 edits. `overlay_control.py`
  is forbidden — if it ever needs an edit, R3E `active()` is wrong.
- **Environment**: RaceRoom installed (`…\Game\RRRE.exe`, `RRRE64.exe`;
  a `backup_RRRE_jan14.exe` sits beside them, so do not match loosely),
  `psutil` 6.1.1, Python 3.10.11 in `.venv`.

## First actions for slice 01

1. Write the failing test first: create a named mapping in the test process,
   point the reader at it, assert version/track/speed round-trip; assert an
   absent mapping reports not-running.
2. Build the `ctypes` structs from `rehud/Models/R3E.cs` with an explicit
   `_fields_` list, and pin the golden `(field, offset, size)` table. Copy mode
   by default (access mode 0), like `lmu_sharedmemory`.
3. One live run with RaceRoom in the pits to confirm the real `versionMinor`
   (spec says 3.4 — unverified against the installed build) and a handful of
   values.

## Deferred / open

- **`Radillon` is misspelled** (should be *Raidillon*) in
  `product/data/track-outlines/spa-francorchamps.json`, the lap-telemetry preset
  and the shipped `tinypedal/data/turn_labels/Circuit de Spa-Francorchamps.turns.json`.
  Three-file fix, not done — out of this mission's scope.
- **No PLAN row** in `work/active/track-outline/PLAN.md` covers the Spa turn-name
  bake committed as `21a8186`. The plan's Spa rows (`01-spa`, `02-spa-endurance`)
  cover the older TUMFTM outline only.
- **`origin` (public) is 277+ commits behind** `private`. The documented rule is
  push to `private` routinely, `origin` only when the work is meant to be public.
- The version gate is written as "3.4 or nothing". If the installed game reports
  something else, that is a spec decision, not something to paper over in code.
