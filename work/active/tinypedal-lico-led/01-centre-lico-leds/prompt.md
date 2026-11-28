# Slice 01 — central LEDs for lift and coast, outer LEDs for the telltales

## Mission

TinyPedal's Lift and coast LED widget paints one bar that means five different
things, with a hard priority:

```python
# tinypedal/widget/lift_and_coast_led.py, LEDBar.paintEvent
wheel_lock -> ABS -> wheel_slip -> TC -> lift and coast
```

Whichever flag is active repaints **every** LED in its own colour. Wheel lock and
wheel slip fire on the brakes and on the power, so the lift-and-coast progress —
the single value the game itself computes (`mLiftAndCoastProgress`, LMU only) —
is hidden for most of a lap. The widget is therefore unusable for its stated
purpose: telling the driver how much to lift to hit a fuel/VE saving target.

## Contract for this slice

Reserve the **three central LEDs** for lift and coast and give the **outer LEDs**
to the telltales. Both signals stay visible at the same time.

1. **R1 — reserved span.** With `led_count = n`, the reserved lift-and-coast span
   is `count = min(3, n)` LEDs starting at `first = (n - count) // 2`. For the
   defaults (`n = 10`) that is indices `3, 4, 5`; for `n = 9` it is `3, 4, 5`
   (perfectly centred). When the leftover is odd the extra outer LED sits on the
   right. `n = 3` reserves the whole bar, so no telltale can be drawn.
2. **R2 — lift and coast fills only the reserved span.** `lico > 0` lights
   `ceil(lico * count)` of the reserved LEDs, in index order, in
   `lift_and_coast_color_low`, or in `lift_and_coast_color_critical` when
   `lico > lift_and_coast_multiplier_critical` (unchanged semantics). `lico <= 0`
   (including the `-1` sentinel used when `show_lift_and_coast` is off) leaves the
   span dark.
3. **R3 — telltales fill only the outer LEDs.** The existing mutual priority is
   unchanged (`wheel_lock > abs > wheel_slip > tc`), but the winning telltale
   paints only the LEDs *outside* the reserved span. It must never paint a
   reserved LED.
4. **R4 — no whole-bar override left.** The old `full_light` path disappears;
   every LED is decided per index, so `lico` and a telltale can show at once.
5. **R5 — one source of truth.** The per-LED decision lives in a module-level pure
   function (`led_brush_indexes(...)`, returning one brush index per LED) that
   `paintEvent` consumes. It must not import Qt so it can be reasoned about and
   tested directly; the existing brush tuple order stays as is
   (`off, low, critical, lock, abs, slip, tc`).
6. **R6 — no new settings.** `number_of_led`, the four colours, the two
   thresholds and `enable_double_side_led` keep their meaning. The double-sided
   bar gets the same behaviour for free (it is the same class).

## Non-goals

- No change to `mLiftAndCoastProgress` reading, the LMU/rF2 adapter pair, or the
  update loop.
- No new widget, no second instance, no per-telltale LED placement settings.
- No change to the `slipRatio` / lock / slip computation in
  `tinypedal/module/module_wheels.py`.
- Do not touch the turn-label / track-map widget or its data.

## Test first

Add `../tinypedal/tests/test_lift_and_coast_led.py` (plain script, `check()` +
`RESULT: PASS|FAIL`, `sys.exit`, like `tests/test_shipped_placements.py`), run it
with the sibling Qt venv, and watch it fail before the widget changes:

```bash
cd ../tinypedal && ./.venv/Scripts/python.exe tests/test_lift_and_coast_led.py
```

Cover, at two levels:

- **Pure function:** reserved span for `n = 3, 4, 9, 10, 12`; progressive fill at
  `lico = 0, 0.1, 0.34, 0.5, 0.9, 1.0`; low vs critical colour; every telltale
  leaving reserved LEDs untouched; telltale priority.
- **Real widget pixels:** build the real `LEDBar`, set its state, `grab()` it and
  sample the centre pixel of every LED. Assert the reserved LEDs are only ever
  off / low / critical, that the outer LEDs carry the telltale colour, and that
  both are visible in the same frame (`lico = 0.5` + `wheel_lock`). Include
  `led_count = 3` (tell tales have nowhere to go, must not crash) and a
  vertical-orientation smoke check.

Then wire it into this repo's suite as `dev/scripts/test_lico_led_layout.js` (thin
wrapper, `[PASS]`/`[FAIL]`, skips cleanly when the sibling checkout or its Qt venv
is missing — same pattern as `dev/scripts/test_shipped_turn_label_placements.js`)
and add the feature key `tinypedal-lico-led` to `package.json` `testFeatures`
together with `test_runner_self_test.js` and `test_protocol_enforcement.js`.

## Implement

- `../tinypedal/tinypedal/widget/lift_and_coast_led.py`: add the named brush
  indices, `lico_led_span()`, `led_brush_indexes()` and a `telltale_brush()`
  helper on `LEDBar`; rewrite the LED loop of `paintEvent` to consume the pure
  function. Keep the file under the 437-line ceiling.
- `../tinypedal/docs/customization.md`: document the reserved-centre behaviour in
  the "Lift and coast LED" section, including the `n = 10 → 3, 4, 5` example.
- `../tinypedal/docs/changelog.txt`: one `WIP` bullet under the existing
  "Lift and coast LED Widget" entry.

## Acceptance

```bash
cd ../tinypedal && ./.venv/Scripts/python.exe tests/test_lift_and_coast_led.py   # RESULT: PASS
cd ../tinypedal && ./.venv/Scripts/python.exe tests/test_shipped_placements.py    # still PASS (untouched widget)
bash scripts/test-summary.sh --feature tinypedal-lico-led                          # from lap-telemetry
```

Optional review images: `LICO_ARTIFACTS=<folder>` makes the sibling test save one
PNG per case; copy the interesting ones into this slice's `artifacts/`.

Then: commit in both repos, update the status table in `PLAN.md`, write
`handoff.md` and `learnings.md`, stop. Live eyeball in LMU during a saving stint
is the user's confirmation — note it as pending in `handoff.md`.
