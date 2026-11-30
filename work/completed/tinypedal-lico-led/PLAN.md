# Mission: Lift-and-coast LEDs that survive the telltales

**Goal:** Make TinyPedal's Lift and coast LED widget readable in the one situation
it exists for — a fuel/energy-saving stint — by giving lift and coast its own
LEDs instead of losing the whole bar to TC/ABS/wheel-lock/wheel-slip.

**Why now.** The widget paints a single bar with five mutually exclusive meanings
(`wheel_lock > ABS > wheel_slip > TC > lift and coast`). Any telltale repaints
*every* LED, so the lift-and-coast progress — the only part the game computes
(`mLiftAndCoastProgress`, LMU only) — disappears exactly when the driver is on the
brakes or on the power, which is most of the lap. The result is a widget that has
never been usable in anger.

**Spec:** [`docs/customization.md`](../..//../tinypedal/docs/customization.md)
"Lift and coast LED" section (sibling repo), extended by this mission's slice
prompt: the central three LEDs are reserved for lift and coast, the remaining
outer LEDs carry the telltales, so both signals are visible at once.

**Where it lives:** the sibling TinyPedal checkout, `tinypedal/widget/lift_and_coast_led.py`.

**Feature tests:** `bash scripts/test-summary.sh --feature tinypedal-lico-led`

---

## Vertical slices

| Slice | Status | Vertical outcome |
|---|---|---|
| [`01-centre-lico-leds`](01-centre-lico-leds/prompt.md) | ✅ Done — TinyPedal `e82adfa0` + `a8741031`; lap-telemetry `ce80abc` | The three central LEDs show lift-and-coast progress only (`ceil(lico × 3)`, low then critical); wheel lock / ABS / wheel slip / TC paint the outer LEDs only, with the priority chain unchanged. Both signals visible in the same frame, no new settings. 26 sibling assertions sample the grabbed widget pixel by pixel. Live probe result: the game never writes `mLiftAndCoastProgress` (3839 samples GT3 + 530 Hypercar, 0 demand, down to 0.4 L / 0.5 % VE), so the middle LEDs are correct but undriven — see the slice's handoff |

**TinyPedal-only work.** Per `AGENTS.md`, a TinyPedal update runs only TinyPedal
tests: the mission's own wrapper plus sibling widget tests that touch the same
code. Do not run the lap-telemetry feature or full suites for this mission.

---

## References

- `tinypedal/widget/lift_and_coast_led.py` (sibling) — `LEDBar.paintEvent`, the
  single-brush override that this mission replaces
- `tinypedal/adapter/lmu_reader.py:218` (sibling) — `mLiftAndCoastProgress / 255`
- `../tinypedal/Support/SharedMemoryInterface/InternalsPlugin.hpp` (game) —
  `uint8_t mLiftAndCoastProgress`, the LMU-only source
- `tinypedal/tests/test_shipped_placements.py` (sibling) — the plain-script
  `[PASS]`/`[FAIL]` + `RESULT:` test convention this slice follows
