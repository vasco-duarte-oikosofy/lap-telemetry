# Slice 03 — handoff

## What is on disk (tinypedal, branch `raceroom`, commit `07acb87d`)

| File | Job | Lines |
|---|---|---|
| `adapter/r3e_autodetect.py` | `AutoDetect` (injectable process source) + module singleton + `autodetect_start(api)` | 230 |
| `tests/test_r3e_autodetect.py` | 23 assertions over an injected process list | 190 |

Upstream edits: two small blocks in `api_control.py` (one import, one call in
`start()`), one key in `setting/default_api.py`. Both files were already
declared; `docs/FORK.md` records that the `api_control.py` edit is now two lines
of behaviour, not just a tuple entry.

## How it is switched

`api_r3e` → `"enable_auto_detect": true` (default). Read straight from the R3E
block, so it works while LMU/rF2/ACC is the selected API.

Behaviour: game appears → `connect("RaceRoom Racing Experience")` + `start()`;
game exits → `stop()` and stays stopped; game returns → attaches again. Never
switches while `realtime_state.active` is true.

Log lines to look for (INFO):
```
AUTODETECT: watching for rrre/rrre64 every 2s      <- printed once at startup
AUTODETECT: RaceRoom Racing Experience started, attaching
CONNECTING: RaceRoom Racing Experience API
sharedmemory: ACTIVE: $R3E (Copy Access)
CONNECTED: RaceRoom Racing Experience API (3.4)
AUTODETECT: game exited, releasing RaceRoom Racing Experience
```

## The driver's acceptance run

Branch `raceroom` is checked out in `C:\Users\duart\tinypedal`; the working tree
is the thing to run — **restart TinyPedal**, it will not pick up a new adapter
without it.

**Step 0 — before starting the game (30 s, optional but decisive):**
```bash
cd C:/Users/duart/tinypedal
.venv/Scripts/python.exe ../lap-telemetry/work/active/tinypedal-raceroom/01-read-r3e-shared-memory/artifacts/r3e_dump.py
```
With RaceRoom closed this prints `not running: game not running ($R3E not found)`.
With the game in the pits it dumps version, track, car, gear/speed, lap times,
fuel, VE, inputs, tyre FL and the first five opponents — that is slice 01's live
acceptance, and it settles the `engineRps` question (see below).

**Step 1 — overlay appears by itself.** TinyPedal running, RaceRoom closed. Start
RaceRoom, enter a practice session. Expected: within ~5 s of the process
appearing, the overlay shows and the core widgets (dashboard, session, timing,
fuel, relative) are live. No clicks, no sim selection.

**Step 2 — exit and relaunch.** Quit RaceRoom → overlay hides, no traceback in the
log. Start it again → overlay comes back.

**What to report back, in this order:**
1. `r3e_dump.py` output with the game in the pits (the whole block).
2. Whether the overlay appeared on its own, and how long after the game started.
3. Which widgets are live and which are blank/frozen.
4. Anything in `tinypedal.log` with `AUTODETECT` / `$R3E` / `ERROR`.

## The one number still unverified

`engineRps` is treated as **radians/second**. If the dashboard RPM looks ~6.28×
too high (or too low), that constant is wrong — it is `RPS_TO_RPM` in
`adapter/r3e_reader.py`, a one-line fix. `r3e_dump.py` prints `engineRps` raw, so
the correct reading is visible in its output.

## Gates

- `tests/run_all.py`: **16/16** green (13 baseline + 3 raceoom scripts).
- `tests/test_fork_manifest.py`: green, 14 upstream files modified, 57 added.
- Suite before this slice: 15/15; before that 14/14; baseline 13/13.

## Not yet done on purpose

- `raceroom` is **not merged into `master`** yet: the batch gate includes the live
  acceptances above. Merge after the driver's run.
- Branch pushed to `private` (`d926cc62`); `master` untouched.
- Whole live path was exercised *without the game* by starting a process renamed
  `RRRE.exe` next to a running TinyPedal: attach, connect, `$R3E not found
  (waiting for game)`, then detach on exit — all in the log, no traceback. What
  that does not prove is the game's own data and `active()`.
