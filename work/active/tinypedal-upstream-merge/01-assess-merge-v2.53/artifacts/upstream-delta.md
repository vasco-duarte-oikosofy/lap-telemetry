# Upstream delta — what changed and why

Measured in `C:\Users\duart\tinypedal` on 2026-11-29.

| | value |
|---|---|
| merge base | `bfc5f693` (2026-05-09, "Added new contributor RenBidge") |
| fork head | `9ce045d9` (2026-11-28) — `v2.46.0` + 33 commits |
| upstream head | `d72dad5b` (2026-11-29) |
| latest upstream release | `v2.53.0` = `a12ae3fe` (2026-11-06) |
| upstream-only commits | **351** (309 up to `v2.53.0`, 42 after it) |
| upstream diff | **235 files, +21,962 / −11,720** |
| fork-only commits | **33** |
| fork diff | 45 files, +2,884 / −35 |

The 33 fork commits are: 26 turn-label commits (widget hook + `turn_labels.py` +
20 packaged `*.turns.json`), 3 lift-and-coast LED commits, 1 corrupt-CSV loader
fix, 1 RestAPI IPv4 fix, 2 launcher/docs commits.

## Why the differences exist

Upstream is a single highly active maintainer (Xiang) doing large, deliberate
restructures and feature waves; the fork only adds what the lap-telemetry driver
needs on top of a released version. So the delta is not "a few features", it is
six months of upstream architecture plus a small, stable fork surface.

### Structural restructure (the part that makes merging expensive)

- `tinypedal/setting.py` → `tinypedal/configuration.py`
- `tinypedal/template/setting_*.py` → `tinypedal/setting/default_*.py`
- `tinypedal/const_common.py` / `const_api.py` / `const_app.py` / `const_file.py`
  → `tinypedal/constant.py` (`FILE`, `CONFIG`, `DATA` …)
- `tinypedal/api_connector.py`, `tinypedal/loader.py`, `tinypedal/main.py` gone
- `tinypedal/adapter/restapi_connector.py` → `adapter/_restapi.py`;
  `module/module_relative.py` gone (relative timing moved into Vehicles Module)
- `tinypedal/widget/steering.py` → `widget/steering_meter.py`
- submodules moved: `pyRfactor2SharedMemory/`, `pyLMUSharedMemory/` →
  `thirdparty/…`; **new submodule** `thirdparty/pyACCSharedMemory`
- custom parsers replace stdlib: custom CLI argument parser, custom SVG parser
  (`xml` dependency dropped), data classes get auto-generated `__slots__`
- upstream's own tests moved to `tests/` (`test_async_request.py`,
  `test_*_connector.py`, `test_about.py`)

### Features upstream shipped in the window (LMU-relevant)

- **Track map**: multi-colour sectors, per-map **`Orient (°)`** column in Track
  Info Editor (`minfo.mapping.orientation`), Track Map Viewer click-and-drag.
- **New widgets**: Slip angle, Steering angle, Wheel dimension, Wind direction,
  Class fields, Acceleration.
- **Fuel calculator**: stint laps, final stint laps, brake-wear tab, pad F/R.
- **Relative/Rivals/Standings**: LMU penalty types (drive-through / stop-go /
  DQ) in pit status, energy usage, captions, text alignment.
- **Lap time history**: stint laps, highest wear, stint average.
- **Flag**: pit-lane speeding warning, incoming traffic off-track.
- **Overlay**: combined mode (one maximised window, aimed at VR/OpenKneeboard),
  auto-hide hotkey, preset keybindings.
- **Damage/tyres**: puncture detection, flat spot, brake failure detection.
- Performance/memory work throughout (custom parsers, slots, faster vehicle
  processing).

### Features upstream shipped that this project does not use

- **Assetto Corsa Competizione support** (new submodule + 4 adapter modules +
  config UI). Worthless for an LMU driver, but it is the reason the API layer
  was restructured.
- Linux/PySide6 build work (`build_win.py`, `freeze_pyside6.py`), RF2 alternative
  shared-memory plugin prefixes, spectate/playback options.

## Overlapping files (fork ∩ upstream)

```
.gitignore
docs/changelog.txt
docs/customization.md
tinypedal/async_request.py
tinypedal/setting/default_widget.py      (was template/setting_widget.py)
tinypedal/userfile/consumption_history.py
tinypedal/userfile/delta_best.py
tinypedal/userfile/fuel_delta.py
tinypedal/userfile/sector_best.py
tinypedal/widget/lift_and_coast_led.py
tinypedal/widget/track_map.py
```

Only the last three of those are real work (`track_map.py`, `async_request.py`,
`.gitignore`); the rest auto-merge.
