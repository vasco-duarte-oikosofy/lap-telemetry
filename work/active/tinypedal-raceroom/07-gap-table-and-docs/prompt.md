# Slice 06 — gap table, honest degradation, docs, and closing the mission

## Mission

Make the accepted gaps explicit in code and on paper, prove the overlay never
lies about a channel RaceRoom does not have, and close the mission.

Depends on slices 01–06.

## Contract for this slice

1. **R1 — the gap table is executable, not prose.** Every channel in the spec's
   "what RaceRoom does not expose" list has a test that asserts the widget
   surface reports unavailable. A channel that reports `0`, `0.0 %`, or a stale
   previous value fails the test. The list: weather/air/track temperature/rain/
   wetness/grip, brake wear and compound, setup, tyre carcass temperature,
   tyre rotation, toe, lateral slip angle, suspension force/damage detail,
   exhaust temperature, safety car, `lift_and_coast_progress`.
2. **R2 — the lift-and-coast LED widget degrades by design.** Its whole input is
   `mLiftAndCoastProgress`, LMU-only. In RaceRoom it must be visibly inactive
   (no LEDs lit, no stale frame), and the widget's own settings explanation
   must say the channel is LMU-only. Do not fake progress from brake/throttle.
3. **R3 — one place documents the gap.** The spec's gap table is the single
   source; the sibling repo gets a short "RaceRoom" section in its
   `docs/customization.md` (or equivalent) that points at it rather than
   duplicating it.
4. **R4 — the sim shows up where sims are listed.** README / GETTING_STARTED /
   supported-sim lists include RaceRoom with its caveats; `tinypedal/docs/
   changelog.txt` (fork section) records the addition.
5. **R5 — settings preset sanity.** A `RaceRoom.json` preset for the sibling
   `settings/` folder with `api_name` set to the RaceRoom API name — replacing
   the current file of that name, which is an LMU preset wearing a misleading
   filename (verify before overwriting; it may be a driver's live preset).
6. **R6 — the mission closes with evidence.** `handoff.md` + `learnings.md`
   written, `PLAN.md` rows marked ✅ with hashes (sibling + lap-telemetry), and
   the folder moves to `work/completed/tinypedal-raceroom/` once the driver has
   run a full session — not before.

## Test first

- one test per gap-table row (R1), driven through the reader section that
  feeds the widget;
- the lift-and-coast widget's inactive path in RaceRoom (no lit LEDs from an
  unavailable channel);
- a config-loading test that the new preset selects the RaceRoom API and that
  the API name string round-trips through `MAP_ALIAS` / `MAP_CONFIG`.

## Non-goals

- No new sim features, no auto-detection, no map coverage sweep.
- No upstream TinyPedal PR work (fork-internal until proven).
- No lap-telemetry code changes.

## Acceptance

- Every gap-table row has a green test asserting unavailable.
- A full live session (practice + a short race) with no "not available" leaking
  as zero and no stale values.
- Docs updated; `python tests/run_all.py` green.
- Mission folder moved to `work/completed/` after the driver confirms the
  session.

## Handoff must record

Final API name/alias strings, the list of widgets that work, the list that
shows unavailable, and anything deferred to a future RaceRoom mission (map
coverage, turn labels, auto-detection).
