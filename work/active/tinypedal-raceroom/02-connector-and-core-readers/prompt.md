# Slice 02 — register RaceRoom as an API, with the core readers

## Mission

Start RaceRoom, start TinyPedal, select "RaceRoom", and the overlay's core
widgets come alive: dashboard, session, timing, fuel, relative. That is the
vertical outcome of this slice — not "the adapter compiles".

Depends on slice 01 (`tinypedal/adapter/r3e_sharedmemory.py`).

## Contract for this slice

1. **R1 — a fourth adapter, nothing more.** `tinypedal/adapter/r3e_connector.py`
   defines `SimR3E(Connector)` exactly like `lmu_connector.SimLMU`:
   `NAME = API.NAME_R3E`, `LEGACY = False`, `start()`, `stop()`, `reader()`,
   `setup()`, `close()`. It owns one reader instance and one mapping.
2. **R2 — registration is mechanical and complete.** All six touch points, in
   one slice, or the sim is half-present: `adapter/__init__.py`,
   `constant.py` (`NAME_R3E`, `ALIAS_R3E`, `CONFIG_R3E`, `MAP_ALIAS`,
   `MAP_CONFIG`), `setting/default_api.py` (`API_DEFAULT[API.CONFIG_R3E]`),
   `api_control._get_available_api()`, `hotkey/command.py` cycle list.
   `default_common.py` keeps LMU as the default.
3. **R3 — the twelve sections exist.** `r3e_reader.py` provides every section
   the `APIDataReader` NamedTuple declares. Implemented for real in this slice:
   `State`, `Engine`, `Inputs`, `Lap`, `Session`, `Switch`, `Timing`, and the
   parts of `Vehicle` the core widgets need. `Tyre` / `Wheel` may return
   honest-empty values until slice 04; `Brake` / `ElectricMotor` stubs follow
   LMU's shape.
4. **R4 — unavailable is a state, not a zero.** No game / no mapping / unknown
   version / not in a session must surface as unavailable so widgets render
   their "not available" path. Returning `0.0` for speed or `False` for
   "in pits" is a bug: it draws a plausible lie.
5. **R5 — time source: R3E lags one lap.** `lapTimePreviousSelf` is the
   authoritative "last completed lap"; `lapTimeCurrentSelf` is the running lap.
   Do not read a completed lap from `lapTimeCurrentSelf` — same trap as
   LMU/rF2 (`work/active/bugs/` for the family).
6. **R6 — session restart is detected at the source.** `player.completedLaps`
   or `sessionTimeRemaining` going backwards, or `sessionType` changing, must
   reset lap state instead of producing duplicate/negative laps. Same class as
   bugs 19 and 34; do not re-earn them in a new sim.
7. **R7 — no new threads.** Poll in TinyPedal's existing update loop, ~60 Hz.

## Test first

Synthetic-mapping tests (no game) for each reader method, plus the behaviours
that are pure logic:

- `_get_available_api()` includes `SimR3E` and still honours `LEGACY` filtering;
- the reader's section classes are constructible and every declared method
  returns a value of the right type on an empty mapping;
- `lapTimePreviousSelf` is what `Lap` reports as last lap after a completion;
- session restart (counters going backwards) resets instead of duplicating;
- unknown version → unavailable, and a widget-level smoke that the "not
  available" path is taken.

Then one live stint: RaceRoom in a practice session with the merged overlay.

## Fork isolation

This is the slice that spends the pre-registered budget in
`tinypedal/docs/FORK.md`: five upstream files, six edits, each block marked
`# FORK(raceroom):`, no reformatting. Every edit must be reflected by a line in
`docs/fork-touchpoints.txt` in the same commit — `tests/test_fork_manifest.py`
fails otherwise, which is the point. `overlay_control.py` is not on the list.

## Non-goals

- No tyre/wheel detail (slice 04), no energy/flags/relative (06), no track map
  or delta wiring (05).
- No auto-detection of the running game — that is slice 03, and it is the only
  slice allowed to touch startup/selection.
- No new widget, no new setting beyond the API block.
- No edits to `module_*` files other than where an API name list is enumerated.

## Acceptance

- Core widgets show live RaceRoom data in a real session (dashboard, session,
  timing, fuel, relative) — with a screenshot in `artifacts/`.
- Closing RaceRoom while TinyPedal runs leaves the overlay in "not available",
  no crash, no traceback flood.
- `python tests/run_all.py` green in the sibling checkout.

## Handoff must record

Which sections are real vs stubbed, the widget list that works, the API-name
strings chosen (they appear in user settings), and every `module_*` place that
had to learn about a fourth sim.
