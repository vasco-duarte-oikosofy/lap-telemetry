# Handoff — slice 01, centre LEDs for lift and coast

## What is on disk now

**Sibling TinyPedal checkout** (`../tinypedal`, commits `e82adfa0` + `a8741031`):

- `tinypedal/widget/lift_and_coast_led.py` (356 lines) — new module-level brush
  constants (`BRUSH_OFF … BRUSH_TC`), `LICO_LED_COUNT = 3`, `lico_led_span()`,
  `led_brush_indexes()`, and `LEDBar.telltale_brush()`. `paintEvent` no longer has
  the `full_light` path: it asks `led_brush_indexes()` for one brush index per LED
  and paints them in order.
- `tests/test_lift_and_coast_led.py` — 26 assertions. Builds the real `LEDBar`,
  `grab()`s it and samples the centre pixel of every LED. Saves review images when
  `LICO_ARTIFACTS=<folder>` is set.
- `docs/customization.md` — "Lift and coast LED" section now documents the split
  bar (reserved span, `n = 10 → 4th/5th/6th`, odd/even rule, 3-LED bar has no
  telltales, more LEDs only refine the telltales).
- `docs/changelog.txt` — one `WIP` bullet.
- `.gitignore` — `!/tests/test_lift_and_coast_led.py` (the repo ignores `test*.py`).

**This repo** (`ce80abc`): mission folder, slice prompt,
`dev/scripts/test_lico_led_layout.js` wrapper, `testFeatures.tinypedal-lico-led`
(infrastructure guards + the wrapper), and the review images in
`01-centre-lico-leds/artifacts/widget/` (one PNG per case: `lico-half`,
`lico---wheel-lock`, `all-telltales`, `vertical`, …).

## Contract, as shipped

```
first, count = (led_count - min(3, led_count)) // 2, min(3, led_count)
reserved LEDs = first … first + count - 1     # lift and coast only
outer LEDs    = everything else               # telltales only
lico fill     = ceil(lico * count) reserved LEDs, low colour,
                critical colour when lico > lift_and_coast_multiplier_critical
telltale      = wheel_lock > abs > wheel_slip > tc
```

`led_count = 10` (default) reserves LEDs 3, 4, 5 and leaves 3 + 4 outer LEDs.
`led_count = 9` is perfectly centred. A leftover odd outer LED always goes on the
right.

**No new settings, no new flags.** Nothing in the adapter, the module threads, the
update interval or the double-sided bar changed; the second bar gets the same
behaviour because it is the same class.

## Verified

```bash
cd ../tinypedal && ./.venv/Scripts/python.exe tests/test_lift_and_coast_led.py   # RESULT: PASS
cd ../tinypedal && ./.venv/Scripts/python.exe tests/test_shipped_placements.py    # RESULT: PASS
bash scripts/test-summary.sh --feature tinypedal-lico-led                          # ALL PASS, 151 assertions
npm run build                                                                     # product/dist/compare.html unchanged (no web/ change)
```

Not run, per `AGENTS.md` TinyPedal-only rule: lap-telemetry feature suites, the
full `--pw` suite, and the unrelated Playwright checks.

## Deferred / open

- **Live confirmation is the user's**: eyeball the widget in LMU during a stint
  that actually asks for saving (a fuel/NRG target below natural consumption).
  Until then the behaviour is proven only against a grabbed pixmap.
- **Lift and coast now has 3 steps, not 10.** That is the point of the slice, but
  if it turns out too coarse in the car, the fix is a separate widget instance or
  a configurable reserved count — a new slice, not a hotfix. TinyPedal widgets are
  one-instance-per-name, so "two widgets" is not free.
- **Outer LEDs still light as one solid block** in the telltale colour. If a
  finer telltale reading is wanted (e.g. lock strength as a fill), that is new
  behaviour, not this slice.
- The old `lico_scaled`-based whole-bar fill is gone; anyone who had tuned colours
  around "the whole bar turns purple" should re-read the widget docs.
