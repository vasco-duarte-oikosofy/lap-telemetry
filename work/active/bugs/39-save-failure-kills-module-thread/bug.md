# Bug 39 — A failed save kills the module thread (lap time history freezes)

## Symptom

The TinyPedal **lap time history** widget stops gaining rows: the top row
(current lap number, time, delta, fuel) keeps ticking, the last-10-laps block
stays frozen on the placeholder or on the laps loaded at session start — and
stays frozen for every following session too, until the overlay is restarted.

Fuel/energy prediction (`.fuel`, `.energy`) freezes with it, because the same
thing happens to `module_fuel`.

Reported live 2026-11-29 20:01, in the middle of a Spa practice session
(LMU started 19:38), on an overlay process started at **14:21**.

## Evidence (2026-11-29, 17:57)

Every write from `17:57:25.58` onward produced a **0-byte** file, in two
different processes:

| time | file | size |
|---|---|---|
| 17:57:25.576 | `deltabest/…Spa-Francorchamps Endurance - Hyper.sector` | 163 B ✅ (4 ms earlier) |
| 17:57:25.586 | `deltabest/…Spa-Francorchamps Endurance - Hyper.fuel` | **0** |
| 17:57:25.616 | `deltabest/…Spa-Francorchamps Endurance - Hyper.consumption` | **0** |
| 17:57:25.770 | `AppData/Roaming/TinyPedal/driver.stats.backup-…` | **0** |
| 17:57:26.597 | `settings/tracks.json.backup-…` | **0** |
| 17:57:28.55–59 | LMU `Results/…-20R1.xml`, `BatchTemplateR1.ini`, `player/{direct input,gamepad,keyboard}.json` | **0** (all five) |

LMU failing its own small Result-XML write 2 s later rules out "TinyPedal asked
for something impossible": the **filesystem** refused writes at that moment
(disk was at 92 %, a 353 MB replay landed in the same minute; 45.6 GB free by
20:00, so space was reclaimed afterwards).

Live proof that the threads are dead, not just data-less — at the 19:59:58
session reset every module saves at once:

| file | writer | written at 19:59:58? |
|---|---|---|
| `…Spa-Francorchamps - LMP3.sector` | `module_sectors` | ✅ 198 B |
| `…Spa-Francorchamps - LMP3.consumption` | `module_stint` | ❌ untouched since 2026-10-15 |
| `…Spa-Francorchamps - LMP3.fuel` | `module_fuel` | ❌ untouched since 2026-10-15 |
| `…Spa-Francorchamps - LMP3.csv` | `module_delta` | ❌ untouched since 2026-06-27 |

## Root cause

Bug 31/`558bec7b` (2026-11-27) fixed the **readers**: `csv.Error` from a
NUL-truncated file escaped `load_*_file()` and killed `module_stint`,
`module_fuel`, `module_sectors`. The **writers** were left unguarded — the same
hole on the other side of the same contract:

```python
def save_consumption_history_file(dataset, filepath, filename, extension=…):
    if len(dataset) < 2 or invalid_save_name(filename):
        return
    with open(f"{filepath}{filename}{extension}", "w", newline="", encoding="utf-8") as csvfile:
        …
```

`open(..., "w")` truncates the file, the rows sit in the buffer, and
flush/close raises `OSError` (`ENOSPC`, `PermissionError`, `FileNotFoundError`
for a missing folder). Nothing catches it: the exception escapes the module
generator, escapes `DataModule.update_data()`, and the thread ends. The 0-byte
file on disk is the fingerprint — truncation happened, the buffered payload
never landed.

Reproduced (unwritable folder standing in for `ENOSPC`, same `OSError` class):

```
appended, version: 2
ESCAPED the generator (kills module thread): FileNotFoundError [Errno 2] …
```

The widget only refreshes its history rows when
`minfo.history.consumptionDataVersion` changes, and only `module_stint` bumps
it — hence "the widget is not updating" while its current-lap row is fine.

## Fix

Make the four CSV writers total functions, matching the loaders' contract: log
the failure and return; never raise. `save_consumption_history_file`,
`save_fuel_delta_file`, `save_sector_best_file`, `save_delta_best_file` catch
`(OSError, csv.Error)` and the "saved" log line only fires on success.

Not a fix for the filesystem event itself — a save lost during an unclean
shutdown is lost data, and the next save rewrites the file cleanly. The point is
that losing a save must cost the session's *history file*, not every later
update in a process that keeps running for hours.

## Operational remedy (already applied / to apply)

- Delete the two 0-byte files: `…Endurance - Hyper.consumption`, `…Hyper.fuel`
  (they load as a fallback anyway; the next save rewrites them).
- **Restart the overlay** — the running process still holds the dead threads.
  Code on disk cannot revive a thread from outside.

## Status

🐛 Fixed in code + regression test (`dd4727ef` in `../tinypedal`); awaiting live
confirmation — restart the overlay, complete a lap, check the history block
gains a row, then force a failed save at a session reset and confirm the widget
keeps updating.
