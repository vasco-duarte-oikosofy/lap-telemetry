# Slice 01 — read the `$R3E` shared memory from Python

## Mission

Prove, with tests, that TinyPedal can read RaceRoom's shared memory correctly —
before any widget, any registration, any settings entry.

RaceRoom publishes one named shared-memory region, `$R3E`, described by the
`R3EData` struct in `C:\Users\duart\rehud\Models\R3E.cs` (`StructLayout.Sequential,
Pack = 1`, `sharedMemoryVersion` 3.4). That file is our only source of truth for
the layout; it mirrors the game's `r3e.h`.

Deliverable: `tinypedal/adapter/r3e_sharedmemory.py` — the `ctypes.Structure`
definitions plus a reader class — and the tests that prove it. Nothing else in
the app changes in this slice.

## Contract for this slice

1. **R1 — the mapping is named, not fixed.** The reader takes the region name as
   a parameter defaulting to `$R3E`, so tests can point it at their own mapping.
2. **R2 — the layout is v3.4 or nothing.** `versionMajor` / `versionMinor` are
   the first two `Int32`s of `R3EData`. Anything other than 3.4 reports "not
   available" — never parse fields we have not verified.
3. **R3 — game-owned sizes on both ends.** `allDriversOffset` and
   `driverDataSize` are fields 3 and 4 at the *top* of the struct; `numCars` and
   the `driverData[]` tail are at the *bottom*. Never hardcode a car count, and
   never read past `allDriversOffset + numCars * driverDataSize`.
4. **R4 — copy mode by default.** Follow `lmu_sharedmemory.MMapControl`: copy
   the struct out of the mapping on update (access mode 0) so a torn read
   cannot outlive the frame; direct mode stays available but is not the default.
5. **R5 — absent mapping is normal state.** Game not running, region missing,
   zero-length region: report not-running and stay quiet (no traceback spam on
   every poll).
6. **R6 — golden offsets.** A committed table of `(field, offset, size)` for
   every field the readers will use, derived from `R3E.cs`. The test asserts
   `ctypes` agrees with it, and asserts the total struct size.
7. **R7 — no Qt, no settings, no widgets.** This module must be importable in a
   headless test process with no TinyPedal UI imports.

## Test first

The trick that makes this testable without the game: **the test creates the
mapping itself**. In the test process:

```python
# Windows: create a named mapping, hand the same name to the reader, fill it
# through the very same ctypes definitions, then assert what the reader returns.
```

Then, before writing each reader method, write the assertion that fails without
it:

- version accepted (3.4) / rejected (2.9, 4.0) → `IsRunning` / availability flag;
- each struct field round-trips through the mapping at its offset;
- `numCars = 0`, `driverDataSize` respected at the boundary car;
- `virtualEnergyLeft = -1.0` reported as unavailable, not as `-1` MJ;
- region removed between polls → not-running, no exception.

Wire the script into `tinypedal/tests/run_all.py` following the existing
convention (`_tiny_support.py` import bridge, `[PASS]`/`[FAIL]` protocol).

## Live check (one, at the end)

A throwaway CLI in the slice's `artifacts/` — not shipped — that opens `$R3E`
and prints `version`, `trackName`, `player.driverInfo` name/car, `gear`,
`carSpeed`, `lapDistance`, `numCars`. Run it once with RaceRoom sitting in the
pits. Paste the output into `learnings.md`. If the offsets are wrong, this is
where it shows up — every value will look like noise.

## Fork isolation

New file only — this slice touches no upstream file. Mark the module's public
entry points with `# FORK(raceroom):` per `tinypedal/docs/FORK.md`, and keep
`tests/run_all.py` green (13/13 before this slice).

## Non-goals

- No `Connector`, no `APIDataReader` sections, no `adapter/__init__.py` change.
- No `constant.py` / `default_api.py` / `api_control.py` / hotkey edits.
- No widget, track map, or lap-timing work.
- No game-process watcher.
- No settings file, no user-facing option.

## Acceptance

- New test script passes headless with no game running.
- Golden offsets table matches the `ctypes` layout exactly.
- One live run recorded in `learnings.md` (version + a few real values).
- `python tests/run_all.py` in the sibling checkout stays green.

## Handoff must record

The exact struct field names we settled on, the offsets that surprised us, the
`driverData` stride, and whether copy mode had to differ from LMU's pattern.
