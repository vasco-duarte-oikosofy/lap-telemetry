# Bug 39 — handoff

## State on disk

**`../tinypedal` (commit `dd4727ef`)**
- `tinypedal/userfile/consumption_history.py`, `delta_best.py`, `fuel_delta.py`,
  `sector_best.py` — each `save_*_file()` now wraps its `open(...)/writerows`
  in `try: ... except (OSError, csv.Error) as error:` → `logger.error(...)` and
  return. The `USERDATA: …saved` log line moved after the `try`, so it only
  fires on success. No signature, constant or format change.
- `tests/test_userfile_save_robustness.py` (new, 6 checks) — unwritable folder
  for all four writers; the real `module_stint.record_consumption_history`
  generator survives a failed save and keeps bumping
  `consumptionDataVersion`; a writable folder still receives all four files.
- `tests/_tiny_support.py` — added `EXT_FUEL` to the version-tolerant extension
  bridge (fork base `FileExt.FUEL`).

**`lap-telemetry`** — this folder: `bug.md`, `learnings.md`, `handoff.md`.

## Verified

- `~/tinypedal/.venv/Scripts/python.exe tests/run_all.py` → **12/12 scripts
  pass** (including the new script). TinyPedal-only run, per AGENTS.md.
- Red-before-green was demonstrated: before the fix the same script reported
  `no writer raises … FileNotFoundError` and `the module generator survives the
  failed save … FileNotFoundError`.
- No `npm run build` / no lap-telemetry suite run: nothing in this repo changed
  (`dist/compare.html` untouched).

## Live state at handoff (2026-11-29 20:10)

- LMU running (PID 11916, started 19:38), overlay running as **PID 8768,
  started 14:21** — i.e. the process whose `module_stint` and `module_fuel`
  threads died at 17:57:25. **It still runs the old code and its dead threads;
  quit it from the tray and run `start.bat` to pick up `dd4727ef`.**
- Two 0-byte files still on disk and safe to delete (they load as a fallback):
  `deltabest/Circuit de Spa-Francorchamps Endurance - Hyper.consumption` and
  `…- Hyper.fuel`. The next save rewrites them.

## Deferred TODO

- Live confirmation (bug stays in `work/active/bugs/` until then): restart the
  overlay, complete a lap, confirm the history block gains a row; then force a
  failed save (e.g. rename `deltabest/` briefly) at a session reset and confirm
  the widget keeps updating. Only then move this folder to
  `work/completed/bugs/`.
- Not fixed, out of scope: the *trigger* (the filesystem refused writes for a
  few seconds at 17:57 while the disk sat at 92 %). TinyPedal now survives it,
  but a save lost that way is still lost data. If 0-byte files reappear, look at
  free space at race end, not at the writers.
