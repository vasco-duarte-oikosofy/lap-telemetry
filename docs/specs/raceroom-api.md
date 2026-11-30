# RaceRoom (R3E) support in TinyPedal

**Status:** proposed, not implemented. Mission: `work/active/tinypedal-raceroom/`.

**Goal.** Start RaceRoom, start TinyPedal, and the overlay works — TinyPedal's own
widgets, its own UI, its own settings, no external HUD process. RaceRoom support
is a fourth sim adapter next to LMU, rFactor 2 and ACC.

## Scope boundary — what we borrow and what we do not

An existing RaceRoom HUD lives at `C:\Users\duart\rehud` (.NET 6 backend +
Electron/TypeScript frontend). We consult it **only** as a map of the game's
shared-memory contract:

| Taken from ReHUD | Not taken |
|---|---|
| `Models/R3E.cs` — the authoritative `r3e.h` mirror (v3.4 struct, `Pack = 1`) | Its .NET/Electron application, process model, IPC |
| Process names to watch (`RRRE`, `RRRE64`) — `Utils/RaceRoomObserver.cs` | Its SQLite lap store, its lap-selection logic |
| Field semantics that are not obvious from the struct: virtual energy (MJ, `-1.0` = N/A, distinct from `batterySoC`), `tireOnMtrl`, `aidSettings` "5 = active" | Its HUD elements, layout, drawing, theming, settings |
| How they poll the mapping (`Services/SharedMemoryService.cs`, ~60 fps) and derive per-lap fuel/VE deltas (`Services/R3EDataService.cs`) | Its virtual-energy HUD design (`Specs/001-virtual-energy-hud.md`) |

No ReHUD code is copied. Nothing in TinyPedal may depend on the `rehud`
checkout existing.

## The data contract

RaceRoom publishes **one named shared-memory region, `$R3E`** (no plugin, no
REST API, no UDP). Unlike rFactor 2 there is nothing to install — which is why
"start the game and it just works" is achievable.

- Region name: `$R3E` (Windows named file mapping; `Constant.sharedMemoryName`
  in ReHUD).
- Layout: the `R3EData` struct in `rehud/Models/R3E.cs`, `StructLayout.Sequential,
  Pack = 1`, `sharedMemoryVersion` **3.4**. We read `version.major/minor` first
  and refuse to parse a layout we do not know.
- Cadence: the game writes continuously; we poll at ~60 Hz like ReHUD, through
  TinyPedal's own update loop (no new thread).
- **Version.** `versionMajor` / `versionMinor` are the first two `Int32`s. The
  installed build reports **3.6**, not ReHUD's 3.4, so the gate is an explicit
  allowlist of *measured* layouts — `(3, 4)` and `(3, 6)` — not a range. 3.6 was
  verified field by field on a live session (see below); 3.5 is still refused
  because nobody measured it.
- **Variable-length tail.** `allDriversOffset` and `driverDataSize` sit at the
top of the struct (fields 3 and 4); `numCars` and the `driverData[128]` array sit
at the tail. Read the game's own sizes, never a hardcoded car count — and note
ReHUD hardcodes 128 driver slots, so the array is fixed in practice while the
count is not.

### Verified: the mapping can be opened without creating it

A throwaway spike (Python 3.10, same `ctypes` route slice 01 will use) confirmed
the whole approach on this machine:

- `OpenFileMappingW` on a name that does not exist returns **NULL** with
  `ERROR_FILE_NOT_FOUND` (2) — so "game not running" is a clean state, and
  merely probing never creates `$R3E`;
- opening a mapping created the way the game creates it
  (`mmap.mmap(-1, size, name)`) succeeds, and `MapViewOfFile` reads it;
- the opener can unmap and close without disturbing the owner, which keeps
  writing to the same mapping.

That is why the synthetic-mapping test strategy below is not aspirational: a
test can create the mapping itself, and the reader opens it exactly as it would
open the game's.

### Verified live: 3.6 is layout-identical for everything we read

Measured on the driver's build with `artifacts/r3e_probe.py`:

- the game's own header says `allDriversOffset` **2008** and `driverDataSize`
  **328** — the same 43,996-byte total as the 3.4 struct, with no extra bytes;
- every field the reader uses returned plausible, self-consistent data:
  `trackName` `"Silverstone Circuit - Modern"` / `layoutName` `"Grand Prix"`,
  `layoutLength` 5872.9 m, `playerName` `"Vasco Duarte"`, car
  `"Ferrari 296 GT3 DTM"`, `gear` 3 of 6, `carSpeed` ≈ 0 when stationary,
  `fuelLeft` 50 / `fuelCapacity` 105 L, tyre 180 kPa / 85 °C, brake 279 °C,
  `numCars` 1 with a matching `driverData[0]`;
- `maxEngineRps` 785 rad/s = **7500 rpm**, that car's redline — which also
  settles the `engineRps` unit question: the header's "revolutions per second"
  comment is wrong, the value is radians per second.

The gate therefore has two independent halves, because they fail differently: an
allowlist of versions someone actually measured, plus a **structural check** that
trusts the game's own header over its version number — if `allDriversOffset` or
`driverDataSize` move, the region is refused even on a known version.

## Architecture — three new files in the adapter seam

TinyPedal already has exactly the seam this needs:

- `tinypedal/adapter/_connector.py` — `Connector` (`NAME`, `LEGACY`, `start()`,
  `stop()`, `reader()`, `setup()`, `close()`) and the `APIDataReader` NamedTuple
  of twelve section interfaces (`state`, `brake`, `emotor`, `engine`, `inputs`,
  `lap`, `session`, `switch`, `timing`, `tyre`, `vehicle`, `wheel`).
- `tinypedal/adapter/lmu_sharedmemory.py` — `MMapControl` / `MMapDataSet`, the
  copy-vs-direct mapping pattern we follow.
- `tinypedal/thirdparty/pyLMUSharedMemory/_common.py` — the `typedstruct(...)`
  decorator and `enum_map` helper to reuse for `ctypes.Structure` definitions.

New:

| File | Job |
|---|---|
| `tinypedal/adapter/r3e_sharedmemory.py` | The `$R3E` ctypes structs (mirroring `r3e.h` v3.4) + the named-mapping reader. No Qt, no widgets, no settings. |
| `tinypedal/adapter/r3e_reader.py` | `R3EState`, `R3EEngine`, `R3EInputs`, `R3ELap`, `R3ESession`, `R3ESwitch`, `R3ETiming`, `R3ETyre`, `R3EVehicle`, `R3EWheel` (+ brake/emotor stubs) — one section each, implemented against the reader. |
| `tinypedal/adapter/r3e_connector.py` | `SimR3E(Connector)` — owns the mapping, exposes `reader()`, handles game-not-running. |
| `tinypedal/adapter/_process_watch.py` | Detects a running sim from the process list (`psutil.process_iter`) and drives attach/detach. Sim-agnostic: a name list in, a state change out. |

Registration points (all existing, all mechanical):

- `tinypedal/adapter/__init__.py` — export `SimR3E`.
- `tinypedal/constant.py` — `API.NAME_R3E`, `ALIAS_R3E`, `CONFIG_R3E`, plus the
  `MAP_ALIAS` / `MAP_CONFIG` entries.
- `tinypedal/setting/default_api.py` — `API_DEFAULT[API.CONFIG_R3E]` block.
- `tinypedal/api_control.py` — `_get_available_api()` tuple.
- `tinypedal/hotkey/command.py` — the API cycling list.
- `tinypedal/setting/default_common.py` — leave the default as LMU.

Selection is **manual by default** in `common.json` (`api_name`), like every
other sim, plus an **automatic mode** (slice 03) that detects a running sim from
the process list and attaches without user action. Either way TinyPedal runs one
API at a time; automatic mode does not multiplex sims.

### Attaching to `$R3E`: open, do not create

The LMU/rF2/ACC adapters reuse
`pyLMUSharedMemory._common.platform_mmap(name, size)`, which is
`mmap.mmap(-1, size, name)` on Windows — that **creates** the named mapping when
it does not exist. For `$R3E` that is a hazard: if TinyPedal starts first it
would own `$R3E` at our size, and the game's own `CreateFileMapping` collides
with a foreign size. ReHUD avoids exactly this with
`MemoryMappedFile.OpenExisting("$R3E")` (`Services/SharedMemoryService.cs`).
Our reader therefore opens an existing mapping only (`OpenFileMappingW` +
`MapViewOfFile` via ctypes) and reports "not running" while it is absent.
### Showing the overlay is already solved

The overlay appears by itself today: `overlay_control.__updating()` polls
`api.read.state.active()` every 0.2 s and hides/shows on
`cfg.overlay["auto_hide"] and not active`. RaceRoom support therefore needs no
visibility code — it needs a truthful `State.active()`. That single call gates
far more than the overlay: ~31 reads across 12 files, and every data module
(`module_mapping`'s track-map recorder, `module_fuel`, `module_hybrid`,
`module_delta`, `module_sectors`, `module_stint`, …) only accumulates while it is
true. `State.resets()` is the companion: modules discard accumulated data when
it changes, which is how they survive a teleport to the pits.

LMU gets this from the game (`mInRealtime || ignition > 0` with a valid player
index). R3E has no `isActive`, so the rule comes from ReHUD, which already wrote
it down in `rehud/Extensions/R3EDataExtensions.cs`:

```
IsInMenus = gameInMenus == 1 || (gamePaused == 1 && gameInReplay == 0) || sessionType == -1
IsDriving = !IsInMenus && controlType == 0 && gameInReplay == 0
```

Note what that encodes: the ESC pause counts as menus, a replay does not, and
`sessionType == -1` means no session at all. `controlType == 0` is the
player-has-controls test — the R3E analogue of TinyPedal's player-index override
(spectating). TinyPedal's `active()` should follow this rule, with
`enable_active_state_override` / `active_state` kept as the manual escape hatch.

## Field mapping (section → R3E source)

Exact field names and offsets are **derived from `rehud/Models/R3E.cs` in slice
01** and pinned in a golden offsets table. Representative mapping:

| Reader section | R3E fields |
|---|---|
| `State` | `gameMode`, `gamePaused`, `gameInMenus`, `gameInReplay`, `sessionType`, `sessionPhase`, `player.inPitlane`, `player.inPit`, `player.carSpeed`, `player.engineRps`, `player.maxEngineRps`, `player.lapDistance`, `player.trackSector`, `flags`, `player.currentLapValid` |
| `Engine` | `player.engineRps`, `player.maxEngineRps`, `player.upshiftRps`, `player.gear`, `player.numGears`, `player.maxEngineRps`/`engineState` |
| `Inputs` | `player.throttle`, `throttleRaw`, `brake`, `brakeRaw`, `clutch`, `clutchRaw`, `steerInputRaw`, `steerWheelRangeDegrees`, `steerLockDegrees` |
| `Lap` | `player.lapDistance`, `lapDistanceFraction`, `completedLaps`, `currentLapValid`, `lapTimeCurrentSelf`, `lapTimePreviousSelf`, `lapTimeBestSelf`, `sectorTimeCurrent/Previous/BestSelf[3]`, `sectorStartFactors` (the `SectorStarts` struct gives per-sector lengths ⇒ our sector boundaries) |
| `Session` | `sessionType`, `sessionPhase`, `sessionTimeDuration`, `sessionTimeRemaining`, `numberOfLaps`, `startLights`, `tireWearActive`, `fuelUseActive`, `maxIncidentPoints`, `player.inPit`/`pitStopStatus` |
| `Switch` | `aidSettings` (TC/ABS/ESC/speed-limiter; value "5" means active), `speedLimiter`, `player.inPitlane`, `pitMenu`, `drs.drsState`, `pushToPass.ptpState` |
| `Timing` | `driverData[]` (size `driverDataSize`, count `numCars`): place, classId, lapDistance, completedLaps, carSpeed, lap times, finishStatus, inPitlane |
| `Tyre` | `tireTypeFront/Rear`, `tireSubtypeFront/Rear`, `tirePressure[4]`, `tireTemperature[4]` (left/centre/right current + optimal/cold/hot), `tireWear[4]`, `tireLoad[4]`, `tireOnMtrl[4]`, `tireSurfaceType[4]`, `brakeTemp[4]` |
| `Wheel` | `suspensionDeflection[4]`, `rideHeight*`, `camber*`, `tireSpeed[4]`, `localVelocity`, `carOrientation` |
| `Brake` / `ElectricMotor` | brake bias where exposed; `batterySoC`, `virtualEnergy*`, `pushToPass`, `drs` |

## What RaceRoom does not expose (accepted gaps)

These must render as "not available", not as zero and not as a stale value:

- Weather, air/track temperature, rain, wetness, grip state — no weather channel.
- Brake wear and brake compound.
- Setup data (no setup JSON/INI export equivalent to LMU's).
- Tyre carcass temperature, tyre rotation, toe, tyre slip *angle* (longitudinal
  slip is derivable from `tireSpeed` vs `player.carSpeed`; lateral is not).
- Suspension force/damage detail, exhaust temperature.
- Safety car state, `lift_and_coast_progress` (LMU only).
- Fuel/energy *per lap* as a first-class channel: derive it across laps like
  `R3EDataService` does, do not read it.

## Testing strategy — no game required for most of it

TinyPedal's existing connector tests (`tests/test_lmu_connector.py`) attach to a
**running game**, which makes them unusable in CI. We do not repeat that for R3E:

- **Synthetic mapping (the core trick).** The test creates its own named mapping
  with the same name the reader expects, fills the struct through the same
  ctypes definitions, and asserts every reader method. Runs headless, no game.
- **Golden offsets table.** A committed table of `(field, offset, size)` for the
  fields we read, derived from `r3e.h` v3.4. A mistaken `ctypes` layout shifts
  every value, so this is the guard that matters most.
- **Version refusal.** Feeding `version.major/minor` != 3.4 must yield "not
  available" rather than garbage.
- **Degenerate frames.** Not running, mapping absent, `numCars = 0`, stalled
  clock, `virtualEnergyLeft = -1.0` (N/A sentinel), session restart (`player`
  index / lap counter going backwards).
- **Detection logic** (slice 03) is pure once the process list is injected: a
  fake source that yields `RRRE.exe`, nothing, then `RRRE.exe` again must
  produce exactly one attach, one detach, one re-attach. No game, no sleep in
  the test.
- **`active()` truth table.** Menu / garage / on track / pit lane / paused —
  the overlay's visibility is driven entirely by this, so it is tested as a
  table, not spot-checked.

Per `lap-telemetry/AGENTS.md`, this is TinyPedal-only work: run the sibling
headless scripts in `tinypedal/tests/` (`run_all.py`), **not** the
lap-telemetry feature or full suites. No `testFeatures` entry is added.

## References

- `rehud/Models/R3E.cs`, `rehud/Services/SharedMemoryService.cs`,
  `rehud/Services/R3EDataService.cs`, `rehud/Utils/RaceRoomObserver.cs`
- `tinypedal/adapter/_connector.py`, `_reader.py`, `lmu_sharedmemory.py`,
  `lmu_connector.py`, `acc_connector.py`
- `tinypedal/thirdparty/pyLMUSharedMemory/_common.py`
- `docs/HOW_TO_UPDATE_TINYPEDAL_MAP.md` — track maps and turn labels
