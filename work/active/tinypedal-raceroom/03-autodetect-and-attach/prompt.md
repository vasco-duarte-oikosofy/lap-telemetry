# Slice 03 — detect RaceRoom, attach, and let the overlay appear by itself

## Mission

The driver's actual ask: **start RaceRoom, and the overlay just works.** No
picking a sim in settings, no restarting TinyPedal, no relaunching anything.

Two halves, and only one of them is missing today:

1. **Detect and attach** — TinyPedal notices `RRRE.exe` appear, opens `$R3E`,
   reads it. Notices it disappear, lets go. Notices it again, re-opens. This is
   new code: TinyPedal has **no** process detection at all today (`psutil` is
   used only for system load and the PID file).
2. **Show the overlay** — already implemented upstream and must not be
   re-invented: `overlay_control.__updating()` polls `api.read.state.active()`
   every 0.2 s and emits `overlay_signal.hidden` from
   `cfg.overlay["auto_hide"] and not active`. So the overlay appears when the
   player becomes *active*. This slice's job is to make R3E's `State.active()`
   truthful, not to add a second visibility mechanism.

## Contract for this slice

1. **R1 — open the mapping, never create it.**
   `pyLMUSharedMemory._common.platform_mmap` does `mmap.mmap(-1, size, name)`,
   which **creates** the named mapping when it does not exist. For `$R3E` that
   is wrong: TinyPedal runs first, creates `$R3E` at our size, and the game's
   own `CreateFileMapping` then collides with a foreign size. ReHUD avoids this
   (`MemoryMappedFile.OpenExisting("$R3E")`). So `r3e_sharedmemory` must open an
   existing mapping only — `OpenFileMappingW` + `MapViewOfFile` through ctypes —
   and report "not running" when it is absent. Document this deviation from the
   LMU pattern where the code does it.
2. **R2 — detection is a name match on a short poll.** `psutil.process_iter`
   (already a dependency), matching `RRRE` / `RRRE64` (ReHUD's list,
   `Utils/RaceRoomObserver.cs`), case-insensitive, `RRRE.exe` on Windows. Poll
   no faster than every ~2 s, off the UI thread, and log a state change **once**
   — not once per poll.
3. **R3 — attaching is idempotent.** Detect → open → `api.connect(NAME_R3E)` →
   `start()`. Game exit → `stop()` but stay alive. Game returns → attach again.
   Double-detect must not create two mappings or two threads (`APIControl`
   already has `_same_api_loaded`; use it, do not duplicate it).
4. **R4 — one sim at a time, and the default does not change.** With automatic
   mode off (default), behaviour is exactly as today: `common.json` →
   `api_name` decides. With automatic mode on, a running sim is preferred over a
   not-running one, and a sim that exits leaves the API stopped rather than
   silently hopping to a different sim mid-session. Decide and document what
   happens when two supported sims run at once (I expect: first detected wins,
   log a warning, never switch while `State.active()` is true).
5. **R5 — `active()` is the master switch, not just the overlay's.** ~31 reads
   across 12 files: visibility (`overlay_control`), the repaint timer, preset
   auto-load, and every data module that accumulates only while active —
   including `module_mapping`, i.e. **the track map does not record at all if
   `active()` is false**. `resets()` matters too: modules discard accumulated
   data when it changes (teleport to pits).

   LMU reads `mInRealtime || ignition > 0` from the game; R3E has no such field.
   Follow ReHUD's rule, which is already written down in
   `rehud/Extensions/R3EDataExtensions.cs`:

   ```
   IsInMenus = gameInMenus == 1 || (gamePaused == 1 && gameInReplay == 0) || sessionType == -1
   IsDriving = !IsInMenus && controlType == 0 && gameInReplay == 0
   ```

   So: ESC pause counts as menus, replay does not, `sessionType == -1` means no
   session, `controlType == 0` means the player has the controls (the R3E
   analogue of the player-index override / spectating). `paused()` maps to
   `gamePaused`. The existing `enable_active_state_override` / `active_state`
   settings remain the manual escape hatch.
6. **R6 — no overlay code changes.** If a change to `overlay_control.py`,
   `state.py` or the widget visibility path looks necessary, stop and ask: that
   means `active()` or the connector contract is wrong.
7. **R7 — nothing new for the user to install or configure** beyond turning the
   mode on. No autostart, no service, no registry, no shortcut.

## Test first

Detection is pure logic once the process list is injected, so none of this needs
RaceRoom running:

- a fake process source that yields `RRRE.exe`, then nothing, then
  `RRRE.exe` again → exactly one attach, one detach, one re-attach;
- `RRRE64.exe` (and a name that merely contains "RRRE") matched/not matched
  correctly;
- attached with a fake mapping that then disappears (game exit) → "not running",
  no traceback, no busy retry storm (assert the poll interval is respected);
- `active()` truth table: menu, garage, on track, pit lane, paused, replay;
- two sims "running" at once → warning, no mid-session switch;
- auto mode off → detection never touches the configured API.

Then the live check that is the whole point: start TinyPedal with RaceRoom
closed, then start RaceRoom, load into a session, and confirm the overlay
appears on its own — no clicks. Then quit RaceRoom and restart it.

## Fork isolation

The watcher is a new file (`adapter/_process_watch.py`) — no upstream edit should
be needed at all. If attaching turns out to require touching `api_control.py`
beyond the pre-registered single tuple entry, stop: that is a design problem in
the connector, not a licence to expand the footprint (`tinypedal/docs/FORK.md`).

## Non-goals

- No auto-detection for LMU / rF2 / ACC in this slice (the watcher should be
  written so they can be added later, but only R3E is wired).
- No auto-launch of RaceRoom from TinyPedal.
- No changes to `overlay_control.py`, `state.py`, or widget visibility.
- No new setting beyond the automatic-mode switch, and no change to the default.
- No auto-load-preset behaviour changes (`enable_auto_load_preset` already keys
  off `active()`).

## Acceptance

- With auto mode on: start TinyPedal first, then RaceRoom → overlay appears at
  the session, no user action; quit and restart RaceRoom → works again.
- With auto mode off: identical to today.
- A log line per state change, no per-poll spam; CPU impact of the watcher
  measured and stated (this mission sits next to `coach-cpu-performance`, so a
  busy loop is not acceptable).
- `python tests/run_all.py` green.

## Handoff must record

How "automatic mode" is spelled in `common.json`, the polling interval and its
measured cost, the `active()` derivation table, and the exact collision
behaviour avoided by opening (`OpenFileMappingW`) instead of creating the
mapping.
