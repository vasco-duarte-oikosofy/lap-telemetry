# Conflict report — textual conflicts and measured breakage

## Textual conflicts (3 files, from `git merge-tree --write-tree master upstream/master`)

### 1. `.gitignore` — trivial

Our side adds negation rules so the generated label data and the headless tests
are committed (`!/tinypedal/data/turn_labels/*.json`, `!/tests/test_*.py`);
upstream rewrote the ignore list (`**/__pycache__/`, user-data folders grouped).
Resolution is a merge of both lists — keep upstream's grouping, keep our
negations **after** the `*.json` rule (order matters).

### 2. `tinypedal/async_request.py` — trivial, and our fix is probably obsolete

- ours: `open_connection(host, port, family=AF_INET)` so a slow `::1` refusal
  cannot burn the whole 1 s timeout (`ecb5da48`).
- upstream: rewrote the module and added `resolve_hostname()` /
  `localhost_resolve()` (commit `598ffc65`), which races `{host, localhost,
  127.0.0.1}` and accepts the fastest responder under 1 s, logging the winner.

Upstream's resolver covers the same failure (it will pick `127.0.0.1` when `::1`
is slow) and additionally fixes plain hostname resolution. Decision for the
merge slice: **take upstream's version**, keep `AF_INET` only if a reconnect
after the resolver still shows the old symptom. Our commit then drops out of the
fork (it is 5 lines of docstring + 1 kwarg).

### 3. `tinypedal/widget/track_map.py` — the real work (5 hunks)

Upstream rewrote the map drawing path around sectors and per-map orientation:

| area | ours | upstream |
|---|---|---|
| imports | `from ..validator import vehicle_position_interp`, `from ..module_info import minfo` | `from ..process.vehicle import vehicle_position_interp`, `from ..module_info import VehicleData` |
| update trigger | `data = minfo.mapping.coordinates if data != -1 else None`; loads label data | `modified`; `create_map_path(minfo.mapping.coordinates, minfo.mapping.sectors)` |
| map path | `create_map_path(raw_coords=None)` (1 arg), keeps `self.map_coords` for label anchoring, `calc.distance` / `calc.deg2rad`, packaged orientation only | `create_map_path(raw_coords, raw_sectors)` (2 args) → `(map_sector_paths, map_full_path)`, `calc.dist` / `calc.radians`, angle = `display_orientation + minfo.mapping.orientation`, skips nodes per sector |
| end of paint | `if self.show_turn_name and self.map_scaled: self.draw_turn_names(painter)` then `painter.end()` | draws `self.pixmap_map`, vehicles, safety car, pit-out prediction; no `painter.end()` |
| vehicle draw | `draw_vehicle_on_circle(self, painter, veh_info, veh_draw_order)` | `draw_vehicle_on_circle(self, painter)` |

What survives intact: `self.map_scaled`, `self.map_range`, `self.map_scale`,
`self.map_offset`, `self.map_orient`, `self.area_size`, `self.temp_map_size` are
all still there, so `draw_turn_names()` (our ~120-line function) ports with only
the anchor inputs changing. The plan: keep an `update_map` that stores
`self.map_coords`, fold the packaged orientation into upstream's angle, and call
`draw_turn_names()` from the new `paintEvent` after `drawPixmap`.

### Design collision to settle in the merge slice

Upstream now owns a **per-map orientation** (`Orient (°)` in Track Info Editor →
`minfo.mapping.orientation`). The fork owns a **packaged orientation** inside each
`*.turns.json` (the rotation the driver's placement was drawn for). They are the
same idea from two sources; the merge must define precedence (proposal:
`display_orientation` > packaged label orientation > `minfo.mapping.orientation`,
or make the packaged value write into the Track Info entry) instead of silently
adding two rotations.

## Measured breakage after a naive resolution

Trial merge in a throwaway worktree with the 3 conflicts resolved *ours*, then
all five fork test scripts run headless (`QT_QPA_PLATFORM=offscreen`,
`.venv/Scripts/python.exe`):

| script | result |
|---|---|
| `tests/test_turn_labels.py` | FAIL — `module 'tinypedal.calculation' has no attribute 'rotate_map'` |
| `tests/test_shipped_placements.py` | FAIL — `No module named 'tinypedal.const_file'` (via render support) |
| `tests/test_track_map_widget_labels.py` | FAIL — `No module named 'tinypedal.const_file'` |
| `tests/test_turn_labels_render.py` | FAIL — `No module named 'tinypedal.const_file'` |
| `tests/test_lift_and_coast_led.py` | FAIL — same, via `import test_turn_labels_render as support` |

5/5 fork tests fail before any real work. Each failure has a known one-line
equivalent in upstream:

| ours | upstream |
|---|---|
| `calc.rotate_map((point,), degrees)` | `calc.rotate_coordinate(calc.radians(deg), x, y)` |
| `calc.distance(a, b)` | `calc.dist(a, b)` (`math.dist`, re-exported by `calculation`) |
| `calc.deg2rad(x)` (in `track_map.py`) | `calc.radians(x)` |
| `from tinypedal.const_file import FileExt` | `from tinypedal.constant import FILE` |
| `from tinypedal.setting import cfg` | `from tinypedal.configuration import Configuration` (the global `cfg` is now created inside `_init_globals()`, never at import time) |

The two render/widget test scripts also bootstrap the app config
(`cfg.load_global()`, `cfg.set_next_to_load(...)`, `cfg.load_user()`); the
`Configuration` class kept those methods, so the bootstrap becomes a local
instance instead of the global.

`lift_and_coast_led.py` itself merged **cleanly**: upstream's `b4083a36`
("cleanup duplicated code in LICO LED widget") refactored `__init__` /
`timerEvent` into `set_leds()` + `bars_lico`, but left `LEDBar.paintEvent` — the
single-brush override our centre-LED change replaces — untouched. Upstream's
`show_wheel_lock` / `show_wheel_slip` behaviour is otherwise equivalent.
