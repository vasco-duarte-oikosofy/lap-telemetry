# Bug 37 — Multi-shard recordings are read in lexicographic shard order

## Symptom

The gate and the exporter read every recording as one table. When a recording
is sharded (`.partN`), the shard list is sorted **as text**, so `part10` comes
before `part2`. Laps that straddle a shard boundary are then interleaved with
other laps and the segment guards invent lap times that never happened.

Worst case seen, 2026-11-28 Laguna Seca practice
`session_20261128T112031Z_weathertech-raceway-laguna-seca_lmu_practice` (54
shards, `AF Corse #21:LM` / Ferrari 488 GTE Evo):

| read order | laps found | fastest |
|---|---|---|
| lexicographic (`part0, part1, part10, …`) | 4 and 7 missing, lap 9 = 81.749 s | **81.749 s (bogus)** |
| numeric (`part0, part1, part2, …`) | all 11 complete laps | 83.889 s (lap 5) |

3 s of fiction. Left alone it would have exported
`..._time_01.21.749.parquet` and **deleted** the correct 1:24.825 reference,
then re-geometried the coaching model from a lap that never existed.

## Root cause

The recorder names shards unpadded (`part0` … `part53`), and three places sorted
them with plain `sorted()`:

- `dev/scripts/export_fastest_reference_laps.py::collect_session_files`
- `.agents/skills/update-coach/scripts/session_lookup.py::collect_sessions`
- the documented manual merge snippet in
  `dev/scripts/EXTRACT_AND_STORE_REFERENCE_LAP.md` ("Multi-shard sessions")

`build_segments` groups contiguous `lap_number` runs, so a shuffled table does
not merely reorder laps: it splits and re-joins them, and `authoritative_duration`
then measures whatever ET difference remains. The wall-clock agreement guard
(`|span − lap_time| ≤ max(3 s, 5 %)`) is too loose to catch a 3 s error.

## Fix

`export_fastest_reference_laps.natural_key` sorts by (recording stem, shard
number). The exporter uses it for directory scans; the skill's discovery takes
the same key from the exporter so the rule lives in one place; the doc snippet
sorts numerically.

## Regression test

`dev/scripts/test_update_coach_resolver.py` case 9: a recording written as
shards **sliced mid-lap** must keep its lap order. Before the fix it reported a
69.633 s lap in a session whose true best was 88.0 s.
## Status

✅ Fixed in `dc9758b` (regression test green in the `update-coach` suite).
Folder moves to `work/completed/bugs/` only after the user confirms a live run
against the fixed gate.
