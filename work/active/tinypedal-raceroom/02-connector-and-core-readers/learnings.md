# Slice 02 — learnings

## The 437-line ceiling did the design work

The reader was 599 lines on the first pass. Splitting by section group was not
cosmetic — it exposed a real trap: `tostr = bytes_decoder(...)` is rebound by
`setup()` in the *one* module upstream keeps all sections in (LMU). With several
modules, an `import tostr` at the top of another file would freeze the old
encoder. So the split was made along a line that matters: only `r3e_reader_lap`
and `r3e_reader_vehicle` decode strings, and each of those is rebound in
`setup()` by the connector. Any future section that needs `tostr` must be added
to that rebinding or it will silently decode with the default codec.

## `active()` must fetch its own frame

`overlay_control.__updating()` asks `api.read.state.active()` **before any widget
has read data**. With the first design (`active` returning a value set by the
last `frame()` call), the first polls returned `False` and the overlay stayed
hidden until something else touched the reader — a self-inflicted "start the game
and nothing happens". The property now calls `self.frame()` itself; the test that
caught it was the plain "driving on track is active" assertion.

## The player's data is published twice, and the copies disagree

`R3EData` has player fields at the top (`lapDistance`, `completedLaps`,
`trackSector`, `carSpeed`) *and* the player also appears in `driverData`. In a
synthetic frame where only the top was filled, `sector_index()` read 0 from the
row while the top said 1. Rule now: **`index is None` → top-level fields;
opponents → `driverData`.**

## The manifest caught the footprint before I could rationalise it

Adding the four registration edits made `test_fork_manifest.py` fail immediately
with the exact paths. That is the rail working as designed; they were declared in
the same commit.

And the footprint is **smaller than planned**: `hotkey/command.py` needs no edit,
because the API cycle is derived from `api.available` → `_get_available_api()`,
which comes from `adapter.__all__`. The pre-registered "one entry in the API
cycle list" was a guess made from reading the function name. `docs/FORK.md` now
says so explicitly, so nobody re-adds the entry.

## Two config instances cannot coexist in one test process

`api_control` does `from .. import cfg` at import time, binding the package
attribute *then*. A second `load_config()` produces an invisible config, so
`cfg.selected_api = NAME_R3E` had no effect and the assertion failed confusingly.
Tests now build one config once (`setup_package()`) and share it.

## Names that will appear in the user's settings

- Full name: `"RaceRoom Racing Experience"` — this is what `common.json` →
  `api_name` stores and what the API selector shows.
- Alias: `"R3E"` — used by `API.MAP_ALIAS`, e.g. in the status text.
- Config block: `"api_r3e"` — the section key in the setting preset.

## Still unconfirmed, needs the live run

`engineRps` is treated as **radians/second** (`RPM = rps * 60 / 2π`) because
`r3e.h`'s comment contradicts itself ("revolutions per second", unit rad/s) and
ReHUD never converts it. If `maxEngineRps` reports ~850 (rad/s for 8,100 rpm) the
choice is right; if it reports ~8,500 the conversion is wrong and `RPS_TO_RPM`
must go. The live dump prints both readings on purpose.
