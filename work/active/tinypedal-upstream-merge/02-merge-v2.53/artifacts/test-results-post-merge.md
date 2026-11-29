# Results — pre-merge baseline and post-merge end-to-end

Environment: Windows, Python 3.10.11 + PySide2 5.15.2.1 (`.venv`), `QT_QPA_PLATFORM`
unset (the `windows` platform provides 241-242 font families; `offscreen` has 0).

## Phase A — baseline on the unmerged fork (commit `6b98f3d0`)

`tests/run_all.py` → **10/10 scripts, ~10 s**:

```
test_lift_and_coast_led, test_localhost_connect, test_long_beach_turn_labels,
test_shipped_placements, test_track_map_widget_labels, test_turn_label_data,
test_turn_labels, test_turn_labels_render, test_userfile_robustness,
test_widget_contract
```

Guard proved to bite: `test_userfile_robustness.py` run against `558bec7b^`
(the commit before the `csv.Error` fix) → `RESULT: FAIL (1)`.

## Phase B — merge `v2.53.0` (`87ac70c9`)

- 3 conflicts: `.gitignore`, `tinypedal/async_request.py`, `tinypedal/widget/track_map.py`.
- Production changes needed beyond the merge itself: `track_map.py` (labels
  re-integrated, orientation precedence, `draw_map_image` hook) and
  `turn_labels.py` (`calc.distance` → `calc.dist`). `lift_and_coast_led.py`,
  the four userfile loaders and `setting/default_widget.py` merged untouched.
- `tests/_tiny_support.py` absorbed every version-dependent import, exactly as
  planned, plus three small test-side adaptations that were not predicted:
  the map-draw helper (`create_map_path` gained the sector argument and returns
  two paths), the LICO test's early import of the widget chain, and skipping
  upstream's three connector scripts (they attach to a running game).

## Phase C — post-merge end-to-end

| Check | Result |
|---|---|
| `tests/run_all.py` | **11/11** scripts, ~13 s (upstream's `test_async_request.py` added, 3 connector scripts skipped by design) |
| Rendered turn labels, all 20 shipped files | **20/20 pixel-identical** to the pre-merge images (`var/review-pre` vs `var/review-post`, 400 px, sampled 2 px grid → 0.0 % differing pixels on every track) |
| Shipped driver placements | `test_shipped_placements` green: every placement honoured, no overlaps, every label changes painted pixels |
| LICO centre LEDs | `test_lift_and_coast_led` green (pixel-sampled, 26 assertions) on upstream's refactored `set_leds()` |
| Widget layer | 73/73 widgets import, have defaults and construct from the real preset |
| Driver's own preset sweep | `default`, `vasco`, `empty` all load; `track_map` keeps `show_turn_name=True`, `use_track_orientation=True`, `turn_name_color=#FFFFFF`; LICO keeps 10 LEDs with lock+slip on |
| CLI health | `run.py --help` prints the new upstream usage and exits 0 |
| Submodules | `thirdparty/pyLMUSharedMemory`, `pyRfactor2SharedMemory`, `pyACCSharedMemory` checked out; old root copies removed |
| Rendered map change | none: upstream's sector-aware path builder draws the same ribbon for these maps, so the pixel identity is real, not a skipped render |

## Honest limits

- No game, no telemetry: module threads, API polling and the actual in-race
  behaviour are not exercised. The widget contract test constructs widgets but
  never starts them.
- `test_async_request.py` (upstream's) exercises the HTTP parser, not the game.
- Removed upstream options (`Import from LMU Rest API`, engine oil/water
  temperature, brake-temperature `inner_gap`) still need a human check against
  the driver's presets; the preset sweep only proves the preset *loads*.
