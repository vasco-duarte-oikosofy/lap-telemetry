# Mission: RaceRoom (R3E) support in TinyPedal

> **We are implementing this mission.** Branch `raceroom` in `../tinypedal`,
> **not merged to `master`** until the batch gate passes.
>
> **In hand right now:** [bug 40 — the RaceRoom track map never redraws](../bugs/40-r3e-track-map-not-recorded/bug.md).
> It is not a slice of its own; it is the live-acceptance feedback loop of slices
> 01–03, and it blocks them: the mission cannot be called accepted while a map
> shows only its circular frame. Six independent causes are fixed in code and
> tests; the remaining step is a live run (out-lap → cross the line → one clean
> lap → cross the line → map appears).
>
> Everything below is the plan as filed. Slice status lives in the table further
> down; this block is the "where we are" marker and moves as work moves.

**Goal:** RaceRoom becomes a first-class TinyPedal sim, and it starts itself.
The driver starts RaceRoom, and the overlay appears — TinyPedal's own widgets,
own architecture, no second HUD process, no sim to pick in settings.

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

**Batching exception (driver decision, recorded).** Slices **01–03 land in one
go** on a `raceroom` topic branch, merged to `master` once. One slice per
commit and test-first are unchanged; only the merge is batched. The batch gate
is `tests/run_all.py` fully green plus each prompt's live acceptance (read
`$R3E` → widgets live → start-RaceRoom-and-it-appears). Slice 04 onward returns
to one-at-a-time.

**Fork isolation rules (binding on every slice).** `tinypedal/docs/FORK.md` is
the contract and `tests/test_fork_manifest.py` enforces it:

1. **New files by default.** All RaceRoom code lives in new files:
   `adapter/r3e_sharedmemory.py`, `adapter/r3e_reader.py`,
   `adapter/r3e_connector.py`, `adapter/_process_watch.py`, plus new tests.
2. **Upstream edits only at the pre-registered points** — `adapter/__init__.py`,
   `constant.py`, `setting/default_api.py`, `api_control.py`,
   `hotkey/command.py`. A sixth file needs a written decision in `FORK.md`
   first. `overlay_control.py` is forbidden: the overlay already shows/hides on
   `api.read.state.active()`.
3. **Mark every added block** with `# FORK(raceroom):`; never reformat around it,
   never re-sort imports wholesale.
4. **Nothing else may break** — `tests/run_all.py` green before and after. Only
   the RaceRoom integration may need re-integration on the next upstream merge.

---

## Decisions taken when filing this mission

Recorded here so the next agent does not re-litigate them; change only on the
driver's word.

1. **The driver starts RaceRoom and the overlay appears, with no clicks.**
   TinyPedal watches the process list for `RRRE` / `RRRE64`, opens `$R3E` when
   it appears, and releases it when the game exits (slice 03). The overlay's
   own show/hide already keys off `api.read.state.active()` in
   `overlay_control.py`, so the visibility half needs no new code — only a
   truthful R3E `active()`.
2. **Track maps are recorded, not shipped.** `module_mapping.py` writes
   `<track_name>.svg` from one out-lap; RaceRoom tracks work that way from day
   one. Bulk map/turn-label coverage is its own later piece of work, not a
   blocker here (AGENTS.md already forbids hand-editing shipped label
   payloads).
3. **Version gate, not version tolerance.** We parse `$R3E` as v3.4 and refuse
   anything else, reporting "not available". A layout change must be a
   deliberate slice, not silent garbage.
4. **The mapping is opened, never created.** `platform_mmap` creates a named
   mapping when absent; doing that to `$R3E` would collide with the game's own
   `CreateFileMapping`. ReHUD's `OpenExisting` is the model.
5. **Auto-detect defaults ON, but never steals a session** (slice 03). The
   prompt's R4 said default off; decision 1 says the overlay appears by itself.
   Decision 1 wins, with a guard: if `realtime_state.active` is true the game is
   ignored and logged once. The switch is `enable_auto_detect` in the `api_r3e`
   block, read directly so it works while another API is selected.
6. **Upstream footprint shrank to four files.** `hotkey/command.py` needs no
   edit: the API cycle is derived from `api.available`, i.e. from
   `_get_available_api()`. Recorded in `docs/FORK.md` so it is not re-added.
7. **The reader is five files, not one.** The 437-line ceiling forced it, and the
   split is load-bearing: `tostr` is rebound per module by the connector.

## Vertical slices

| Slice | Status | Vertical outcome |
|---|---|---|
| [`00-repo-prep`](00-repo-prep/prompt.md) | ✅ Done — tinypedal `22794bb0`, `af60fe5d`, `bc213ff4`, `0865043c`; pushed to `private` | `docs/FORK.md` + `docs/fork-touchpoints.txt` + `docs/fork-baseline.txt` + `tests/test_fork_manifest.py`: the fork delta is *measured against the merged upstream tag and enforced in both directions*, the RaceRoom footprint is pre-registered (5 files, 6 edits), and the merge procedure is a command list. Suite 12/12 → 13/13. No product code |
| [`01-read-r3e-shared-memory`](01-read-r3e-shared-memory/prompt.md) | ✅ Done — tinypedal `3dba9f4c`; live dump bundled into the driver's acceptance run | `tinypedal/adapter/r3e_sharedmemory.py` exists: ctypes structs mirroring `r3e.h` v3.4 plus a `$R3E` named-mapping reader, proved by a **synthetic mapping the test creates itself** and a golden offsets table. No app change yet; a throwaway CLI prints version/track/car/speed from a live game |
| [`02-connector-and-core-readers`](02-connector-and-core-readers/prompt.md) | ✅ Code + headless tests — tinypedal `2d2557ed`; widget-live half pending the driver's run | `SimR3E` registered (`API.NAME_R3E`, defaults, `api_control`, hotkey list) with `State`/`Engine`/`Inputs`/`Lap`/`Session`/`Switch` readers. **Start RaceRoom + TinyPedal → dashboard, session, timing, fuel and relative widgets live** |
| [`03-autodetect-and-attach`](03-autodetect-and-attach/prompt.md) | ✅ Code + headless tests — tinypedal `07acb87d`; start-game-and-it-appears pending the driver's run | **Start RaceRoom and the overlay appears, no clicks.** TinyPedal watches the process list for `RRRE`/`RRRE64`, opens `$R3E` (open-only, never create), attaches, releases on exit, re-attaches on relaunch. R3E's `active()` becomes truthful so the existing `auto_hide` show/hide does the rest |
| [`04-tyres-and-wheels`](04-tyres-and-wheels/prompt.md) | 🔲 Not started | `Tyre` + `Wheel` readers: temps (L/C/R current + optimal/cold/hot), pressure, wear, load, suspension deflection, ride height, camber, off-material, compounds, brake temps |
| [`05-track-map-and-lap-timing`](05-track-map-and-lap-timing/prompt.md) | 🔲 Not started | Track map records and loads from `carCgLocation`, `track_name()` resolves from `trackName`/`layoutName`, and lap/sector times + delta come from the right R3E fields (R3E lags one lap like LMU — the bug-28 trap) |
| [`06-energy-flags-and-relative`](06-energy-flags-and-relative/prompt.md) | 🔲 Not started | ERS/battery/virtual energy, Push-to-Pass, DRS, flags and penalties, per-lap fuel/VE derivation for the fuel-to-end widget, plus relative/radar support from `driverData[]` |
| [`07-gap-table-and-docs`](07-gap-table-and-docs/prompt.md) | 🔲 Not started | The "what RaceRoom does not expose" table is enforced in code (widgets show N/A, never 0 or stale), README/GETTING_STARTED list RaceRoom, sibling changelog + fork docs updated, mission closed |

---

## Risks the slices must answer

- **Struct drift.** The ctypes layout is the whole mission's foundation. A wrong
  field or pack setting silently shifts every value, so slice 01's golden
  offsets table is the guard — not a live spot check.
- **No game process watcher exists in TinyPedal today.** `psutil` there is used
  for system load and the PID file only, so slice 03 writes the watcher from
  scratch. Keep it a short poll with a state-change log line, not a busy loop —
  the mission sits next to `coach-cpu-performance`.
- **`auto_hide` is the whole visibility story.** If the overlay shows in the
  menus or hides while driving, the fault is `State.active()`, not
  `overlay_control.py`. Slice 03 forbids touching the overlay path.
- **Session restarts.** RaceRoom restarts reset `player.completedLaps` and can
  duplicate rows — the same class of bug as
  [`work/active/bugs/19-session-restart-duplicate-lap-snapshot/`](../bugs/19-session-restart-duplicate-lap-snapshot/bug.md)
  and `34-duplicate-rows-stalled-clock`. Do not carry those bugs into a new sim:
  detect backwards counters and stalled `sessionTime` at the source.
- **Track naming.** TinyPedal keys maps and turn labels on
  `api.read.session.track_name()`. RaceRoom's `trackName` + `layoutName` will
  produce new slugs; existing SVGs will not match, and that is expected.
  **Measured (live, 2026-11-30):** RaceRoom reports `trackName`
  `"Silverstone Circuit - Modern"` / `layoutName` `"Grand Prix"`, while the
  shipped label files are `Silverstone Grand Prix Circuit - ELMS.turns.json`,
  `Silverstone International Circuit.turns.json` and `Silverstone National
  Circuit.turns.json` - so **no label file matches any RaceRoom track today**.
  Slice 05 must add the alias step (the same `accepted_sim_track_names` idea used
  for the Spa outline in lap-telemetry), or every RaceRoom track silently shows
  no turn names. A widget-side caching bug on top of this made a *previous*
  track's labels persist (fixed in tinypedal `da00cdd8`).
- **Widgets that assume LMU-only channels** (lift-and-coast progress, weather,
  brake wear, setup) must degrade visibly. Slice 07 is where that gets proven,
  not hand-waved.

## References

- Spec: [`docs/specs/raceroom-api.md`](../../../docs/specs/raceroom-api.md)
- Capture reference (read-only): `C:\Users\duart\rehud` — `Models/R3E.cs`,
  `Services/SharedMemoryService.cs`, `Services/R3EDataService.cs`,
  `Utils/RaceRoomObserver.cs`
- Sibling: `tinypedal/CLAUDE.md`, `tinypedal/adapter/`, `tinypedal/tests/`
- Prior TinyPedal missions: `work/completed/tinypedal-upstream-merge/`,
  `work/completed/tinypedal-lico-led/`
