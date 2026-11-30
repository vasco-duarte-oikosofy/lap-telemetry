# Slice 04 — track map, track names, lap and sector timing

## Mission

The track map draws RaceRoom circuits, and lap/sector times and the delta work —
the parts that make TinyPedal useful on a new sim rather than merely populated.

Depends on slices 01–02.

## Contract for this slice

1. **R1 — `track_name()` is RaceRoom's own identity.** Resolve it from
   `trackName` and `layoutName` (both, when a layout exists) into the single
   string TinyPedal keys everything on. Existing LMU-named SVGs will not match
   and must not be reused by accident: `module_mapping.py` records a new map, and
   `widget/track_map.py` + `turn_labels` load it by that name.
2. **R2 — the map records from the game's own path.** `carCgLocation` per frame
   is the polyline source and `player.lapDistance` the distance pairing, exactly
   as `record_track_map(output, filepath, min_node_distance)` expects. A full
   out-lap produces a usable `<track_name>.svg` on the first run.
3. **R3 — sector boundaries come from the game.** `sectorStartFactors`
   (`SectorStarts`) gives the per-sector fractions R3E itself uses; do not
   invent 1/3 boundaries. They feed the sector display and the delta's sector
   logic.
4. **R4 — lap times: previous is authoritative.** `lapTimePreviousSelf` for the
   completed lap, `lapTimeCurrentSelf` for the running one, `lapTimeBestSelf`
   for the session best, plus `currentLapValid` / `lapInvalidated`-style flags.
   R3E updates a lap one frame-late like LMU — the last-lap display must not
   flash the previous lap's time as the current one.
5. **R5 — sector times.** `sectorTimeCurrentSelf[3]`, `sectorTimePreviousSelf[3]`,
   `sectorTimeBestSelf[3]` map onto the sector display; unknown (`-1`) sectors
   are unavailable, not 0.000.
6. **R6 — lap counting survives restarts.** `completedLaps` plus
   `sessionIteration` / `sessionPhase` are the lap identity. A restart must not
   produce a duplicate lap row or a negative lap time (bug 19 / bug 34 family).
7. **R7 — the delta works or says so.** If `lapTimeDeltaSelf` is usable, use it;
   if not, derive delta from current lap distance/time like the LMU path does —
   but pick one, document it, and never mix.

## Test first

- Synthetic mapping: a lap-completion sequence that must yield exactly one
  completed lap with the right time, from `lapTimePreviousSelf`;
- sector factors of a known track produce the expected sector boundaries;
- `-1` sector times surface as unavailable;
- restart sequence (session phase change, `completedLaps` reset) leaves no
  duplicate and no negative time;
- `track_name()` for a track with and without a layout, and the resulting map
  filename.

Then live: record one map, restart TinyPedal, confirm the map loads from disk,
and confirm the delta behaves on consecutive laps.

## Non-goals

- No bulk map coverage for RaceRoom's layouts — one recorded map per track is
  the accepted outcome (see `PLAN.md` decision 2).
- No turn labels / placement work; that is `docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md`
  territory and needs a curated coaching model we do not have for RaceRoom.
- No reference-lap comparison, no lap-telemetry integration.

## Acceptance

- A recorded RaceRoom map appears in `tinypedal/trackmap/` and renders in the
  widget with the car dot following the correct position.
- Lap/sector timing agrees with RaceRoom's own timing screen on consecutive
  laps (screenshot in `artifacts/`).
- Delta behaves; a restart in the pits produces no phantom lap.

## Handoff must record

The `track_name()` format chosen, the file names it produced, whether
`lapTimeDeltaSelf` was usable or a derivation was needed, and the sector-factor
precision that survived.
