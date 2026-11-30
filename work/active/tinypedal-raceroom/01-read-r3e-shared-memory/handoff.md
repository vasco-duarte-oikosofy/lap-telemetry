# Slice 01 — handoff

## What is on disk (tinypedal, branch `raceroom`)

| File | Job |
|---|---|
| `tinypedal/adapter/r3e_structures.py` | the whole published region: 25 ctypes structs, `pack = 1`, field names exactly as `r3e.h`. `R3E_MAPPING_NAME = "$R3E"`, `R3E_SUPPORTED_VERSION = (3, 4)`, `R3E_DRIVER_SLOTS = 128`, `is_available()` |
| `tinypedal/adapter/r3e_sharedmemory.py` | `R3EMapping(name="$R3E", access_mode=0)`: `open()`, `update()`, `drivers()`, `close()`, `.available`, `.data`, `.reason` |
| `tests/test_r3e_sharedmemory.py` | 38 assertions over a synthetic mapping the test creates itself |

No upstream file was touched. Suite **14/14** green; `tests/test_fork_manifest.py`
unaffected (new files are free).

## Numbers the next slice needs

- `sizeof(R3EData)` = **43,996** bytes. Everything below is verified by the golden
  table in the test, not by eye.
- `player` at 40, `trackName` at 600, `lapTimePreviousSelf` at **1084**,
  `lapTimeCurrentSelf` at 1100, `carSpeed` at 1392, `fuelLeft` at 1456,
  `numCars` at 2008, `driverData` at 2012.
- `driverData` stride = `DriverData` size = **328** bytes (`allDriversOffset`
  points at `numCars`, not at the array — it is 2008, the array is 2012).
- `PlayerData` = 560, `DriverInfo` = 128, `Flags` = 56, `TireTempInformation` = 24.

## API shape, for slice 02

```python
reader = R3EMapping()          # copy access by default (access_mode=0 → 1 direct)
if reader.open():              # False + .reason when absent or layout != 3.4
    reader.update()            # refresh the copy; False when not mapped
    data = reader.data         # R3EData | None — never a half-filled struct
    for driver in reader.drivers(): ...   # bounded by numCars, clamped to 128
    reader.close()
```

`open()` refuses and closes on: absent region, region smaller than the v3.4
layout, or a version other than 3.4. `reason` is for the log line, never for the
UI.

## Deferred, on purpose

- **Live dump not yet taken.** RaceRoom was not running when this slice closed.
  The throwaway CLI is at
  `work/active/tinypedal-raceroom/01-read-r3e-shared-memory/artifacts/r3e_dump.py`:

  ```bash
  cd C:/Users/duart/tinypedal
  .venv/Scripts/python.exe ../lap-telemetry/work/active/tinypedal-raceroom/01-read-r3e-shared-memory/artifacts/r3e_dump.py
  ```

  It prints version, track/layout, player and car, gear/speed, lap times, fuel,
  virtual energy, inputs, tyre FL, and the first five opponents. Run it with the
  game **in the pits** before trusting the widgets. Its "not running" path is
  already verified (`game not running ($R3E not found)`).
- The live check is the only thing standing between slice 01 and a full ✅.

## Gotchas for slice 02

- Exit detection is **not** observable in memory (a mapped view outlives the
  process that created it) — do not try to infer it here.
- Copy access is the default; a widget reading `reader.data` mid-frame gets the
  last copy, which is the point.
- `is_available(value)` is the `-1.0` sentinel rule. `virtualEnergyLeft`,
  `fuelPerLap`, `virtualEnergyPerLap` and `brakeBias` all use it. A real `0.0`
  is a value.
