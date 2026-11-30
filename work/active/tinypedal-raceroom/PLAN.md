# Mission: RaceRoom (R3E) support in TinyPedal

**Goal:** RaceRoom becomes a first-class TinyPedal sim. The driver starts
RaceRoom, starts TinyPedal, picks "RaceRoom" in the API setting, and every
widget works off RaceRoom's own shared memory — TinyPedal's own UI, own
architecture, no second HUD process.

**Spec:** [`docs/specs/raceroom-api.md`](../../../docs/specs/raceroom-api.md).

**Why it is cheap:** RaceRoom publishes a named shared-memory region (`$R3E`)
from the game itself — no plugin, no REST endpoint, no UDP bridge. TinyPedal
already has the seam: `adapter/_connector.py` defines `Connector` and the
twelve-section `APIDataReader`, and LMU/rF2/ACC are three worked examples of
filling it. This is a fourth adapter, not a new architecture.

**Scope boundary (the point of the mission):** a working RaceRoom HUD already
exists at `C:\Users\duart\rehud`. We take **only** the telemetry-capture
knowledge from it — the `r3e.h` v3.4 struct (`Models/R3E.cs`), the game process
names, and field semantics that are not obvious from the struct. We take none of
its application, UI, lap store, HUD design, or IPC. Nothing in TinyPedal may
depend on that checkout existing.

**Where it lives:** code and tests in the sibling TinyPedal checkout
(`C:\Users\duart\tinypedal`). This folder holds planning artifacts only — same
layout as `work/completed/tinypedal-upstream-merge/` and
`work/completed/tinypedal-lico-led/`.

**Tests:** TinyPedal-only work, per `AGENTS.md`. Run the sibling headless
scripts in `tinypedal/tests/` (`python tests/run_all.py`), plus the new R3E
scripts as they land. Do **not** run the lap-telemetry feature or full suites,
and do **not** add a `testFeatures` key for this mission — the TinyPedal
exception overrides that rule.

---

## Decisions taken when filing this mission

Recorded here so the next agent does not re-litigate them; change only on the
driver's word.

1. **API selection is manual**, like every other sim (`common.json` →
   `api_name`). Auto-detecting `RRRE.exe` and switching sims on the fly is out
   of scope. Rationale: TinyPedal already starts exactly one API, and a
   watcher is a new moving part that no other adapter needs.
2. **Track maps are recorded, not shipped.** `module_mapping.py` writes
   `<track_name>.svg` from one out-lap; RaceRoom tracks work that way from day
   one. Bulk map/turn-label coverage is its own later piece of work, not a
   blocker here (AGENTS.md already forbids hand-editing shipped label
   payloads).
3. **Version gate, not version tolerance.** We parse `$R3E` as v3.4 and refuse
   anything else, reporting "not available". A layout change must be a
   deliberate slice, not silent garbage.

## Vertical slices

| Slice | Status | Vertical outcome |
|---|---|---|
| [`01-read-r3e-shared-memory`](01-read-r3e-shared-memory/prompt.md) | 🔲 Not started | `tinypedal/adapter/r3e_sharedmemory.py` exists: ctypes structs mirroring `r3e.h` v3.4 plus a `$R3E` named-mapping reader, proved by a **synthetic mapping the test creates itself** and a golden offsets table. No app change yet; a throwaway CLI prints version/track/car/speed from a live game |
| [`02-connector-and-core-readers`](02-connector-and-core-readers/prompt.md) | 🔲 Not started | `SimR3E` registered (`API.NAME_R3E`, defaults, `api_control`, hotkey list) with `State`/`Engine`/`Inputs`/`Lap`/`Session`/`Switch` readers. **Start RaceRoom + TinyPedal → dashboard, session, timing, fuel and relative widgets live** |
| [`03-tyres-and-wheels`](03-tyres-and-wheels/prompt.md) | 🔲 Not started | `Tyre` + `Wheel` readers: temps (L/C/R current + optimal/cold/hot), pressure, wear, load, suspension deflection, ride height, camber, off-material, compounds, brake temps |
| [`04-track-map-and-lap-timing`](04-track-map-and-lap-timing/prompt.md) | 🔲 Not started | Track map records and loads from `carCgLocation`, `track_name()` resolves from `trackName`/`layoutName`, and lap/sector times + delta come from the right R3E fields (R3E lags one lap like LMU — the bug-28 trap) |
| [`05-energy-flags-and-relative`](05-energy-flags-and-relative/prompt.md) | 🔲 Not started | ERS/battery/virtual energy, Push-to-Pass, DRS, flags and penalties, per-lap fuel/VE derivation for the fuel-to-end widget, plus relative/radar support from `driverData[]` |
| [`06-gap-table-and-docs`](06-gap-table-and-docs/prompt.md) | 🔲 Not started | The "what RaceRoom does not expose" table is enforced in code (widgets show N/A, never 0 or stale), README/GETTING_STARTED list RaceRoom, sibling changelog + fork docs updated, mission closed |

---

## Risks the slices must answer

- **Struct drift.** The ctypes layout is the whole mission's foundation. A wrong
  field or pack setting silently shifts every value, so slice 01's golden
  offsets table is the guard — not a live spot check.
- **No game process watcher exists in TinyPedal today.** `psutil` there is used
  for system load and the PID file only. If RaceRoom is closed while TinyPedal
  runs, the mapping vanishes; the connector must handle that as "not running",
  not crash.
- **Session restarts.** RaceRoom restarts reset `player.completedLaps` and can
  duplicate rows — the same class of bug as
  [`work/active/bugs/19-session-restart-duplicate-lap-snapshot/`](../bugs/19-session-restart-duplicate-lap-snapshot/bug.md)
  and `34-duplicate-rows-stalled-clock`. Do not carry those bugs into a new sim:
  detect backwards counters and stalled `sessionTime` at the source.
- **Track naming.** TinyPedal keys maps and turn labels on
  `api.read.session.track_name()`. RaceRoom's `trackName` + `layoutName` will
  produce new slugs; existing SVGs will not match, and that is expected.
- **Widgets that assume LMU-only channels** (lift-and-coast progress, weather,
  brake wear, setup) must degrade visibly. Slice 06 is where that gets proven,
  not hand-waved.

## References

- Spec: [`docs/specs/raceroom-api.md`](../../../docs/specs/raceroom-api.md)
- Capture reference (read-only): `C:\Users\duart\rehud` — `Models/R3E.cs`,
  `Services/SharedMemoryService.cs`, `Services/R3EDataService.cs`,
  `Utils/RaceRoomObserver.cs`
- Sibling: `tinypedal/CLAUDE.md`, `tinypedal/adapter/`, `tinypedal/tests/`
- Prior TinyPedal missions: `work/completed/tinypedal-upstream-merge/`,
  `work/completed/tinypedal-lico-led/`
