# Test strategy — what we care about, and how it is guarded

The fork has four things worth protecting and two failure modes that only show
up at runtime. The suite is organised so that a release merge breaks a **test**,
not a stint.

## What we care about

| # | Behaviour | Why it matters | Guarded by |
|---|---|---|---|
| 1 | Turn labels are drawn on the track map, legible, non-overlapping, honouring the driver's placement and the packaged rotation | the whole reason the fork exists | `test_turn_labels.py` (rule), `test_turn_labels_render.py` (all tracks, real widget), `test_shipped_placements.py` (placements), `test_track_map_widget_labels.py` (widget pixels), `test_turn_label_data.py` (data contract), per-track review scripts |
| 2 | Lift and coast owns the three centre LEDs; TC/ABS/wheel-lock/wheel-slip only paint the outer LEDs, priority unchanged | otherwise the LICO signal disappears exactly when it is needed | `test_lift_and_coast_led.py` (pixel-sampled, 26 assertions) |
| 3 | A corrupt user file (NUL-truncated CSV) is missing data, not a dead module thread | three dead threads blank fuel + lap history for the session | `test_userfile_robustness.py` (new) |
| 4 | The Rest API client reaches the game on loopback inside the request timeout, and a stall answers empty instead of raising | a slow `::1` refusal blanked fuel/energy and lap history | `test_localhost_connect.py` (new) |
| 5 | Every widget still imports and constructs from the driver's real preset; the fork's options still exist | a rename/removal upstream turns into a KeyError in game | `test_widget_contract.py` (new) |

## Levels

1. **Pure logic (no Qt)** — the label rule, the packaged-data contract, the
   userfile loaders. Fast (<1 s), no platform, no fonts.
2. **Render (Qt, real fonts)** — the widget is painted into a `QPixmap` and the
   pixels are sampled: glyph interior opacity, halo outside the letter, every
   planned label changes pixels, LEDs light in the expected colour.
3. **Integration (real preset)** — a real preset is loaded the way the app loads
   it, then all 73 widget classes are constructed from it.
4. **Socket** — a local HTTP server stands in for the game's Rest API.

## Merge-proofing

Upstream renames modules every release, so the suite has exactly one place that
knows about versions: `tests/_tiny_support.py`.

- `EXT_JSON/EXT_CSV/EXT_SECTOR/EXT_CONSUMPTION` (`FileExt.X` → `FILE.EXT_X`)
- `Config` (`Setting` → `Configuration`, and whether the global exists yet)
- `WIDGET_DEFAULT` (`template/setting_widget` → `setting/default_widget`)
- `resolve_host()` — the fork enforces IPv4 inside `http_get`, upstream resolves
  the hostname once; the test asks for "the host to connect to" and stays the
  same across both.
- `prepare_widget_env()` — the fork has the config as a module singleton,
  upstream creates it in the app init and parents widgets to a container.

Everything else in the suite uses public behaviour only. The plan is that a
merge touches `_tiny_support.py` and the three production call sites that
upstream renamed (`calc.rotate_map`, `calc.distance`, `calc.deg2rad`) — no test
script needs a version-dependent change.

## Protocol

Every script is a plain Python file (no pytest), prints one line per assertion
(`[PASS]`/`[FAIL] with reason`), and ends with a `RESULT:` line where it has one.
`tests/run_all.py` runs each script in its own process and fails on either a
non-zero exit code, a `[FAIL]` line, or `RESULT: FAIL`. Two scripts are skipped
with a reason: `test_about.py` opens a GUI dialog, and three per-track review
scripts need an `--outline` file that is not in this repo (they are run by hand
with `--save`/`--outline` when a placement changes).

## Platform notes

- **Windows:** leave `QT_QPA_PLATFORM` unset. The default `windows` platform
  provides the 242 system font families the label tests measure; forcing
  `offscreen` reports **0 families** and every glyph renders as tofu. The render
  tests refuse to run rather than produce meaningless images.
- **Headless Linux:** set `QT_QPA_PLATFORM=offscreen` and install a font set.
- Run from the repository root; the scripts append `.` to `sys.path`.

## Known limits

- No simulation API and no game: timers, module threads and the sim data feed
  are not exercised. The widget contract test constructs widgets but never
  starts them.
- Placement aesthetics are not asserted (a label can be legal and ugly); the
  render test only proves geometry, ink and legibility.
- `test_turn_label_data.py` deliberately does not assert turn *order*: labels
  anchor from their own `s_frac`, so an out-of-order pair only flips which side
  of the ribbon it lands on. (Road Atlanta's T3 sits 20 m before T2 — a real data
  quirk, recorded in `learnings.md`, not a merge blocker.)
