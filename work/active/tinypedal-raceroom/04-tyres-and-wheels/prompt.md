# Slice 03 — tyres, wheels, and brake temperatures

## Mission

The tyre and wheel widgets become trustworthy in RaceRoom: per-tyre
temperatures, pressures, wear, load, suspension travel, ride height, camber,
off-track state, compounds, brake temperatures.

Depends on slice 02 (the connector and the section skeleton).

## Contract for this slice

1. **R1 — three temperatures per tyre.** R3E exposes left/centre/right current
   plus `optimal`/`cold`/`hot` per tyre (`TireTempInformation`). Map the centre
   value to TinyPedal's carcass channel and the surface triple to the tread
   channels; the cold/optimal/hot triple feeds the widget's colour scale rather
   than being thrown away.
2. **R2 — pressures in the unit the widgets expect.** R3E reports tyre
   pressure in kPa; TinyPedal's settings/preset files carry the user's preferred
   display unit. Convert once, in the reader, and say so in a comment — never
   leave a widget to guess.
3. **R3 — wear is 0..1 in R3E, and its direction matters.** `tireWear` is
   remaining-life-flavoured, while TinyPedal's tyre widget draws wear. Confirm
   the direction from live values (a fresh set vs a worn set) *before* wiring
   it, and record the finding — getting this backwards silently inverts a
   colour scale.
4. **R4 — off-track state comes from `tireOnMtrl` / `tireSurfaceType`.** Per
   wheel, not per car. This feeds the surface/terrain display and the
   "off track" telltale.
5. **R5 — suspension deflection and ride height are per corner.** Map
   `suspensionDeflection[4]` and `rideHeight*` into the wheel/suspension widget
   channels with the game's units converted, not scaled by a magic factor.
6. **R6 — brake temperature per corner** (`brakeTemp[4]`, current + optimal +
   cold + hot) is available and must be wired; brake *wear* is not available in
   R3E and must report unavailable (never 0 %).
7. **R7 — compounds.** `tireTypeFront/Rear` and `tireSubtypeFront/Rear` map to
   the widget's compound display; an unknown value shows the raw identifier,
   not a blank.
8. **R8 — no fabricated channels.** Tyre slip angle (lateral), carcass temp as a
   distinct channel, toe and tyre rotation are not exposed. They stay
   unavailable. Longitudinal slip may be derived from `tireSpeed` vs
   `player.carSpeed` — but only if a widget actually needs it, and then as a
   documented derivation, not blended into an existing channel.

## Test first

Synthetic mapping per bullet: fill a known temperature triple, pressure set,
wear set, off-material flags, deflection set, brake temps, then assert what the
reader returns — including the conversions in R2/R3/R5. Then the degenerate
cases: all-zero tyre block on a car with `tireWearActive = False`, and a wheel
with `tireOnMtrl` set while the car is in the pits.

Then one live run: a few laps, a deliberate off-track moment, a pit stop to see
fresh vs worn wear values.

## Non-goals

- No tyre-pressure *recommendation* logic, no heatmap tuning, no new widget.
- No changes to the shared tyre module maths other than plumbing RaceRoom
  values in.
- No setup-file reading (RaceRoom setups are not exposed).

## Acceptance

- Tyre and wheel widgets show correct-looking values live, cross-checked
  against RaceRoom's own in-game tyre display for at least one corner.
- Brake wear and slip angle show "not available", not zero.
- Wear direction confirmed from live data and written down in `learnings.md`.
- `python tests/run_all.py` green.

## Handoff must record

The unit conversions used, the confirmed wear direction, the compound
identifier mapping, and which tyre/wheel widget rows remain unavailable.
