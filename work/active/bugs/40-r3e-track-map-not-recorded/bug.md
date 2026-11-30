# Bug 40 — The RaceRoom track map never redraws (widget stuck on its circular frame)

Surfaced during the `tinypedal-raceroom` mission (slices 01–03 live acceptance).
It is filed separately because it is a *map* failure with several independent
causes, and because one of the fixes touches shared code (`widget/track_map.py`),
not only the R3E adapter.

## Symptom

The track map widget shows only its circular frame — no circuit outline — after
laps that the game itself calls valid. On the first occurrence the map had been
drawn before, then reverted to the empty frame; on a fresh track (Portimao) it
never appeared at all. Everything else works at the same time: dashboard, fuel
and virtual-energy widgets update normally.

Two earlier, related symptoms in the same area:

- the map drew the **wrong sector lines** (only the start/finish line);
- a Silverstone map was labelled with **Barcelona's corner names**.

## Evidence

**The map file is the ground truth.** A widget with no coordinates draws its
frame and nothing else, so the first question is always "does
`trackmap/<track>.svg` exist?".

| When | Observation |
|---|---|
| 2026-11-30 ~15:3x | `trackmap/Silverstone Circuit - Modern.svg` written, but with `viewBox="-20 -20 40 40"` — a single dot: **every position was the origin** |
| ~17:0x | file deleted (its sector index `-1,278` was baked wrong), never re-created after several laps |
| ~20:0x | Portimao, HY: fuel + VE widgets live, **no map file at all** |
| 2026-11-30 18:00:35 | console: `reset #1 (jumped back 5872 -> 0 m)` **31 ms before** `lap 4 complete … prevValid 1` |

That last pair is the decisive one: the reset fires on every lap boundary, and
every reset makes the map module replay from scratch.

## Root causes (five, each independently fatal)

1. **Positions were zero.** `position_longitudinal/lateral` returned `0.0` for
   every car, so the recorder wrote one point (dot map) and the radar considered
   all cars permanently nearby. Fixed in `9698746b` (world plane: `x`, `-z`, `y`).
2. **`trackSector` is 1-based.** Read as 0-based, S1 became 1, S2 became 2 and S3
   was clamped onto 2 — so the recorder never saw the third transition and only
   one boundary line was drawn. Measured live at 0.291 of the lap with
   `sectorStartFactors` putting S2 at 0.2918. Fixed in `8ffd79a7`.
3. **Turn labels were cached per map file**, not per track, so a track with no
   label data kept the previous track's corners. Shared code —
   `widget/track_map.py`, declared touchpoint, marked `# FORK(turn-labels)`.
   Fixed in `da00cdd8`.
4. **`is_last_valid()` was too strict.** It required `prevLapValid == 1`, a field
   that reads 0 while the lap in hand is still running and can be −1 right after
   a session change; the recorder asks this one second after the line and threw
   away real laps. R3E also publishes `lapValidState` (0 = this and next lap
   valid), which implies the finished lap was valid. Fixed in `964ec668`.
5. **`inPitlane` is tri-state** (−1 N/A, 0 no, 1 yes) and was tested for
   truthiness: `bool(-1)` is `True`, so an N/A reading flagged the lap as a pit
   lap and the recorder refuses pit laps. That is exactly the reported split —
   fuel/VE live, map silent. Fixed in `fe31eb6e`.
6. **A lap wrap was mistaken for a teleport.** RaceRoom resets `lapDistance` a
   frame *before* `completedLaps` increments, so the teleport heuristic
   ("backwards more than half a lap while the lap count did not change") fired on
   every lap boundary, resetting the recorder mid-validation. Fixed in
   `ef682913` with `LAP_WRAP_GUARD` (0.9 of the lap): near the line it is a wrap,
   a jump from mid-lap to the pits is still a reset.

## Not a bug — the two-crossing rule

The recorder **opens** at a line crossing (`lap.completed()` changes with
`0 < lap.distance() < 200`) and **closes** one second after the *next* crossing.
So:

- starting from the pits: out-lap crosses the line → recording opens → one clean
  lap → map appears ~1 s after that lap;
- TinyPedal attached mid-lap: finish the current lap → recording opens → one
  clean lap → map.

"One clean lap and nothing" is therefore expected if that lap was the first
crossing. Recorded here so it is not debugged again. The alternative — opening
the recording whenever the car is within 200 m of the line — was rejected: it
would start the shape late and leave a gap in the drawn circuit.

## Tests

- `tests/test_r3e_track_map_recording.py` — drives the **real**
  `record_track_map` generator with a fake R3E reader and asserts: one clean lap
  writes a map; an out-lap is rejected and the next valid lap writes it;
  validity reported only by `lapValidState` still saves; an invalid lap never
  becomes a map.
- `tests/test_r3e_vehicle_and_clock.py` — world-plane axes, "two cars are not at
  the same point", `inPitlane` −1/0/1, blanked lap times.
- `tests/test_r3e_reader.py` — `1/2/3 → sector index 0/1/2`.
- `tests/test_track_map_widget_labels.py` — labels follow the track name, not the
  map file.

## Diagnostics left in place

Cheap, permanent, and each one answers a question that cost a live run:

```
sharedmemory: lap 4 complete in 120.615s (R3E reports 120.615s) best 119.643s,
              sector 1, prevValid 1, lapValidState 0, inPitlane 0, resets 0
sharedmemory: reset #1 (jumped back 5872 -> 0 m)
sharedmemory: active=True paused=False (menus 0, paused 0, replay 0, control 0, …)
AUTODETECT: watching for rrre/rrre64 every 2s
```

## Status

🔧 Fixed in code + tests (`ef682913` and predecessors in `../tinypedal`, branch
`raceroom`); awaiting live confirmation.

Acceptance: from the pits — out-lap, **cross the line**, one clean lap, cross the
line → `trackmap/<track>.svg` appears ~1 s later, draws the full circuit with
both sector lines, and survives a session restart. Then the same on a track that
has no map yet (Portimao) and on one that already has a recorded map.
