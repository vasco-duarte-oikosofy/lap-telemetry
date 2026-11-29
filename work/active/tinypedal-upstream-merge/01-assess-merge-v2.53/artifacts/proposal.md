# Proposal — is the upstream merge worth it?

**Short answer: yes, merge — as one dedicated slice, soon, and keep the fork
surface small afterwards.**

## Why the answer is yes

1. **The value is real even for an LMU-only driver.** The window we skipped
   contains multi-colour track-map sectors, a per-map `Orient (°)` control, a
   draggable Track Map Viewer, six new widgets (slip angle, steering angle, wheel
   dimension, wind direction, class fields, acceleration), a reworked fuel
   calculator (stint laps, brake wear), LMU penalty types in Relative/Rivals/
   Standings, a pit-speeding warning, stint averages in lap-time history, and
   upstream's own memory/CPU optimisation pass. None of that exists in our
   `v2.46.0` base.
2. **The divergence is accelerating, not linear.** Upstream restructured the
   whole package (`setting/`, `configuration.py`, `constant.py`, `thirdparty/`
   submodules, custom parsers) inside these 351 commits. Waiting another six
   months means merging the *next* restructure on top of this one. The measured
   conflict surface today is small (3 files, one of them trivial); that will not
   stay true.
3. **Our fork surface is small and mostly data.** 26 of our 33 commits are turn
   labels (20 JSON files + a 435-line `turn_labels.py` + a 148-line hook in
   `track_map.py`); the rest is 3 LED commits, a 4-line loader fix and one
   RestAPI kwarg. The merge is therefore dominated by *one* file of real
   integration, not by our own code.
4. **The merge is bounded.** The spike already proved which APIs survive
   (`map_scaled`, `map_range`, `map_scale`, `map_offset`, `map_orient`,
   `area_size`, `temp_map_size`, `load_track_map_file` 4-tuple) and which do not
   (`const_file`, `setting.cfg`, `calc.rotate_map`, `calc.distance`,
   `calc.deg2rad`, the 1-arg `create_map_path`).

## Why it is not free

- `track_map.py` needs the label feature re-anchored onto upstream's new
  sector-aware path builder (5 conflict hunks, ~1-2 h of careful work). The
  labels themselves (`draw_turn_names`) port almost unchanged.
- **Two orientation sources now exist**: upstream's `minfo.mapping.orientation`
  (Track Info Editor) and our packaged `display_orientation` per label file. The
  merge slice must pick a precedence, not add them. This is the one genuine
  design decision in the slice.
- 5/5 fork test scripts fail out of the box (removed modules, renamed `calc`
  helpers, and the global `cfg` no longer existing at import time). All five
  have a one-line equivalent in upstream, but the two render/widget tests need a
  new local-config bootstrap.
- Behavioural removals to check against the driver's habits before merging:
  upstream dropped *"Import from LMU Rest API"* setup import (`c45eede0`),
  `show_oil_temperature` / `show_water_temperature` from the Engine widget, and
  replaced `inner_gap` with `horizontal_gap` / `vertical_gap` in the Brake
  temperature widget. Upstream auto-migrates known preset keys and adds preset
  backups, but a custom preset with unknown keys may lose values — back up
  `settings/` first.
- Submodules move to `thirdparty/` and a **new** `pyACCSharedMemory` submodule
  appears (dead weight for LMU, but it must be initialised for the package to
  import cleanly).

## Effort

One slice (call it a working day), touching ~8-10 files in the sibling repo:

| work | estimate |
|---|---|
| merge + resolve `.gitignore` / `async_request.py` | 30 min |
| adopt upstream's `resolve_hostname`, drop our `AF_INET` kwarg (keep as fallback only if the symptom returns) | 15 min |
| `turn_labels.py`: `rotate_map` → `rotate_coordinate`, `distance` → `dist` | 15 min |
| re-integrate labels into `track_map.py` (map_coords, orientation precedence, paint hook) | 2-4 h |
| test bootstrap: `FILE`, local `Configuration`, `test_turn_labels*.py` imports | 1 h |
| run all `tinypedal/tests/` scripts (ours + upstream's 4 new ones) | 30 min |
| re-render and eyeball the 20 shipped placements (test montage + a few tracks) | 1 h |
| update fork docs (`CLAUDE.md`, `GETTING_STARTED.md`, `start.*`) for `thirdparty/` and the test layout | 30 min |

## Recommended sequencing

1. **Now:** merge upstream `v2.53.0` (or `upstream/master` — 42 small commits
   since the tag, no restructure) into the fork, in a dedicated `02-merge-v2.53`
   slice, with the acceptance the slice 01 prompt lists.
2. **After the merge:** cut our fork-only patches down to what upstream would not
   take:
   - open a small PR upstream for the four-line `csv.Error` fix — it is a real
     crash (module threads die on a NUL-truncated CSV) and upstream still lacks
     it; if accepted, the fix leaves the fork;
   - keep the lift-and-coast centre LEDs and the turn labels as fork features.
3. **Then, per upstream release:** merge quarterly instead of yearly. With the
   fork reduced to two features, a release merge should be minutes, not a day.

## Alternatives considered

- **Do not merge, stay on `v2.46.0`.** Cheapest today, most expensive later:
  no fixes/perf, and the next merge inherits this one plus whatever upstream
  restructures next. Only defensible if the overlay is considered frozen.
- **Merge by cherry-picking upstream features.** Not viable: the features we
  want (track-map sectors, orient, viewer drag) sit on top of the same package
  restructure the merge brings. Cherry-picking would cost more than merging and
  leave the fork in an unreconcilable state.
- **Abandon the fork, upstream our features.** The turn-label feature is a
  435-line module plus 20 generated data files and a new widget option — a hard
  sale as an upstream PR, and the data is generated by lap-telemetry tooling.
  Keep the fork; upstream only the two small bug fixes.

## Decision needed from the driver

- Accept the merge? Then slice `02-merge-v2.53` starts.
- Anything in the removed options list above you actually use (`Import from LMU
  Rest API`, engine oil/water temperature, brake-temperature `inner_gap`)?
