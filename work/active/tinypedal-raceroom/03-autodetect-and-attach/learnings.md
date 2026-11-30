# Slice 03 — learnings

## The `backup_RRRE_jan14.exe` trap is real

Steam's RaceRoom folder holds `RRRE.exe`, `RRRE64.exe` **and**
`backup_RRRE_jan14.exe` (a stale backup from a game update). A substring match on
"RRRE" would attach to a binary that never runs. Matching is therefore: drop
`.exe`, lowercase, compare to `{"rrre", "rrre64"}` exactly.

## A process scan costs more than expected, so it polls at two rates

Measured here: **~10.7 ms per `psutil.process_iter(["name"])` over 219
processes**. At a flat 2 s that is ~0.5 % of one core forever, for a watcher that
is usually doing nothing. So: 2 s while waiting for the game (latency matters,
the user just clicked play) and 5 s once attached (~0.2 %), where exit detection
latency costs nothing because the data has already frozen.

## The setting has to be read from a block that is not selected

`cfg.api` returns the block of the *currently selected* API. Auto-detect fires
while a different API is selected (that is its whole point), so the switch is
read straight from `cfg.user.setting["api_r3e"]["enable_auto_detect"]`, with a
missing key treated as the default (true). It still lives in the R3E block, which
means no new upstream file: `setting/default_api.py` was already declared.

## Default on, with a guard — a deliberate reading of R4

The slice prompt said automatic mode should default **off** so nothing changes for
LMU users. The mission's decision 1 says the driver starts RaceRoom and the
overlay appears. Those conflict, and decision 1 is the mission. Resolution: on by
default, but **never steal a session** — if `realtime_state.active` is true the
watcher logs one warning and leaves the API alone. A driver mid-stint in LMU who
starts RaceRoom by mistake keeps their overlay.

## No `__slots__` surgery on `APIControl`

The watcher is a module-level singleton in a new file, started by one call in
`APIControl.start()`. That keeps the upstream edit to two small blocks (one
import, one call) instead of adding a slot, initialising it in `__init__` and
closing it in `close()`.

## A detach must be earned

`_detach()` only acts if **this watcher** did the attaching (`self.attached`).
Otherwise, a watcher that was started while the user had LMU selected would stop
the API as soon as it noticed no RaceRoom process — killing an unrelated session
for no reason.

## Testability came from the injection point, not from mocking

`process_source` is a callable returning process names, so the entire behaviour -
appear, disappear, reappear, disabled, mid-session, never-attached - is asserted
in milliseconds with a list. The thread is only tested for "starting twice reuses
one thread" and "it attaches without being polled".
