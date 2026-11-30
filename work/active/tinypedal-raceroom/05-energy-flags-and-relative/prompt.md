# Slice 05 — energy, Push-to-Pass, DRS, flags, and the relative

## Mission

RaceRoom's race-engineering channels come alive: fuel and virtual energy to the
end, Push-to-Pass, DRS, flags and penalties, and a relative that lists the cars
around the player.

Depends on slices 01–02 (and 04 for a sane lap identity).

## Contract for this slice

1. **R1 — fuel is read, fuel-per-lap is derived.** `fuelLeft` and
   `fuelCapacity` are direct. There is no trustworthy per-lap channel: derive
   `fuelPerLap` across completed laps (the way `R3EDataService` does), ignore
   the first lap, and never divide by a partial lap.
2. **R2 — virtual energy is a separate quantity from battery.** R3E exposes
   `virtualEnergyLeft` / `virtualEnergyCapacity` in MJ with `-1.0` meaning
   "not applicable", distinct from `batterySoC`. They must not be blended: a
   `-1.0` reports unavailable, and the fuel-to-end widget chooses VE when the
   session uses it, battery when it does not.
3. **R3 — Push-to-Pass and DRS are state machines, not booleans.**
   `pushToPass.ptpState` / `ptpNumActivationsLeft` / `ptpNumActivationsTotal`
   and `drs.drsState` / activation counts map onto the existing status widget
   channels (available / engaged / depleted). Do not collapse them to a flag.
4. **R4 — flags and penalties.** `flags` (green/yellow/blue/white/checkered,
   per-sector yellow state) drives the flag display; `numPenalties` /
   `penalties[]` and `cutTrackWarnings` drive the penalty display. Unknown flag
   states show nothing rather than a guess.
5. **R5 — the relative reads `driverData[]`.** Place, class, lap distance,
   completed laps, last lap and in-pit state per opponent, using the game's
   `numCars` / `driverDataSize`. Filter by session phase: in a practice session
   the array still contains everyone.
6. **R6 — the radar/relative must not invent proximity.** Anything not exposed
   (gap in seconds when a car is a lap ahead, for instance) is derived from lap
   distance and only shown when the derivation is valid; otherwise blank.
7. **R7 — aid settings use R3E's own convention.** `aidSettings` uses `5` to
   mean "active" for TC/ABS; map it to the aid display rather than assuming
   0/1. TC/ABS *intervention* is not exposed — the aid-setting display is not an
   intervention telltale.

## Test first

- fuel/VE derivation across a synthetic 3-lap sequence, including a pit stop
  (refuel resets the accumulator) and the `-1.0` VE sentinel;
- P2P/DRS state transitions from a scripted sequence of activation counts;
- flag bitmask decoding for a known combination;
- `driverData[]` boundary: last car read exactly once, `numCars = 0` yields an
  empty relative, not a stale one;
- a car a lap ahead produces "no valid gap", not an absurd number.

Then live: a short race or sprint with P2P/DRS available and at least one
penalty or cut-track warning, to see the flag and penalty paths fire.

## Non-goals

- No strategy recommendation logic beyond what the fuel-to-end widget already
  does for LMU.
- No safety-car handling (not exposed).
- No new widget.

## Acceptance

- Fuel-to-end and energy widgets work in a RaceRoom session with and without VE.
- P2P/DRS/flag/penalty displays respond correctly live.
- Relative lists the correct field around the player.
- `python tests/run_all.py` green.

## Handoff must record

The VE/fuel selection rule, the P2P/DRS state mapping, the aid-setting
convention, and any relative column left blank because R3E cannot supply it.
