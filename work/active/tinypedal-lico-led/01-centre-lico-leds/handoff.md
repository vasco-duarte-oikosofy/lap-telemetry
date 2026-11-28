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

## Real-input check (run this in the car)

`dev/scripts/probe_lift_and_coast.py` answers the one question the pixmap test
cannot: is the game feeding `mLiftAndCoastProgress` while *you* drive? It reads
LMU shared memory through TinyPedal's own library, loads a real preset, and asks
the widget's own `led_brush_indexes()` / `telltale_brush()` what the bar would
paint — no second copy of the rule lives in the probe.

```bash
# from the lap-telemetry root, with LMU running and the car on track
../tinypedal/.venv/Scripts/python.exe dev/scripts/probe_lift_and_coast.py --seconds 90
# no game needed, checks the report itself:
../tinypedal/.venv/Scripts/python.exe dev/scripts/probe_lift_and_coast.py --simulate
```

Per state change it prints `raw 210/255  lico 0.82  middle !!!  bar ooo!!!oooo`
(`o` off, `*` lift and coast, `!` critical, `#` telltale), and ends with
`RESULT: PASS` (demand reached the widget), `INCONCLUSIVE` (the game never asked —
exit 2) or `FAIL` (demand arrived but the middle LEDs did not follow). It needs a
saving stint to be meaningful: set a fuel/NRG target below what the stint burns at
your normal pace. Verified paths: shared memory read (LMU running, byte 0 →
INCONCLUSIVE, exit 2) and `--simulate` (PASS, exit 0).

## Real-input result — the channel is silent (2026-11-28)

Ran the probe live in two underfueled stints, with the widget confirmed rendering
by eye (telltales work):

| Run | Car | Samples | Demand frames | Highest raw | Telltale samples |
|---|---|---|---|---|---|
| 12.8 min, 5 Hz | Ferrari 296 LMGT3 (GT3) | 3839 | **0** | 0 | 191 |
| 7 min, 5 Hz | Ferrari 499P (Hypercar) | 271 | **0** | 0 | 43 |
| 3 min, 20 Hz | Ferrari 499P (Hypercar) | 259 | **0** | 0 | 93 |

Both stints ended with the car almost dry (0.4 L fuel, 0.5 % VE) and green-flag,
and `mLiftAndCoastProgress` never left 0 — not one frame, at 5 or 20 Hz, so this
is not a short pulse being aliased. The game's own REST API at the same moment
reported an empty pit plan (`pitRecommendations` all 0), which is the only
remaining candidate trigger: LMU may need a deliberate short fuel/VE target in
the pit menu before it computes a saving demand at all.

Conclusion for the widget: the middle LEDs are **correct and undriven**. The slice
fixed what the bar shows; the channel behind it is not populated in this build, so
the widget cannot be a lift-and-coast aid. Do not re-open the layout to chase this.

## Deferred / open

- **Optional last experiment**: set the pit-menu/MFD VE and fuel deliberately short
  (so the game itself computes a saving target) and re-run the probe. If the byte
  is still 0, treat the channel as dead in this build and stop investing in it.
- **Better use of the same question**: a saving indicator that works in every class
  has to come from our own fuel/VE-per-lap data, not from this byte.
- **Lift and coast now has 3 steps, not 10.** That is the point of the slice, but
  if it turns out too coarse in the car, the fix is a separate widget instance or
  a configurable reserved count — a new slice, not a hotfix. TinyPedal widgets are
  one-instance-per-name, so "two widgets" is not free.
- **Outer LEDs still light as one solid block** in the telltale colour. If a
  finer telltale reading is wanted (e.g. lock strength as a fill), that is new
  behaviour, not this slice.
- The old `lico_scaled`-based whole-bar fill is gone; anyone who had tuned colours
  around "the whole bar turns purple" should re-read the widget docs.
