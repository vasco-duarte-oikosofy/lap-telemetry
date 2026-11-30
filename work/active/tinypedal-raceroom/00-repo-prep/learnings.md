# Slice 00 — learnings

## The manifest rail earned its keep on day one

- The first run failed on **`docs/FORK.md` not mentioning four paths**: the
  `tinypedal/userfile/*.py` rows were written as a glob. A prose/registry pair
  drifts within minutes of being written, which is exactly why the test parses
  the prose. Fixed by naming the four files.
- The test originally diffed `HEAD`, so an upstream edit made **mid-slice** was
  invisible — the exact moment the rail matters. It now diffs the working tree
  (`git diff <baseline>`, no `..HEAD`). Untracked files still do not appear,
  which is correct: additions are the free half of the fork.

Measured delta at slice 00: **10 upstream files modified, 45 added** against
`v2.53.0`. That 10 is the real merge cost and it predates the marker convention,
so those edits stay unmarked on purpose.

## `origin` was not what it looked like

- `gh repo view` says `isFork: false`, `parent: null` — the public repo is a
  **standalone repository** with upstream's history, not a GitHub fork link. So
  flipping it private later is possible without fighting the fork network, and
  GitHub has no say in its visibility.
- It was **277 commits behind** local `master`, i.e. nothing from the RaceRoom
  era (or the v2.53.0 merge) had ever been pushed. Worth knowing before trusting
  it as a backup.

## The `$R3E` mapping must be opened, never created (spike, verified)

`pyLMUSharedMemory._common.platform_mmap` is `mmap.mmap(-1, size, name)`, which
**creates** the named mapping when absent. Copying that pattern for `$R3E` would
mean TinyPedal owns `$R3E` at our size and the game's `CreateFileMapping`
collides with a foreign size. ReHUD avoids this with
`MemoryMappedFile.OpenExisting` (`Services/SharedMemoryService.cs`).

Throwaway spike (Python 3.10, `.venv`, `ctypes` → `kernel32`):

- `OpenFileMappingW(FILE_MAP_READ, False, "$R3E_x")` on an absent name returns
  **NULL**, `ERROR_FILE_NOT_FOUND` (2) — "not running" is a clean state and
  probing never creates anything;
- opening a mapping created by `mmap.mmap(-1, 4096, name)` succeeds and
  `MapViewOfFile` reads the bytes written by the creator;
- `UnmapViewOfFile` + `CloseHandle` from the opener does not disturb the owner,
  which keeps writing.

This also proves the slice 01 **synthetic mapping** test strategy: the test can
create the mapping itself and the reader opens it exactly as it opens the game's.

## `R3E.cs` field names are not the `r3e.h` names

Corrections found while checking the spec against the real struct, which would
have poisoned the golden offsets table:

- `allCarsOffset` does not exist — it is **`allDriversOffset`**, and it sits with
  `driverDataSize` at the **top** of `R3EData` (fields 3 and 4), not next to
  `numCars`.
- version is **flat**: `versionMajor` / `versionMinor` as `Int32`s, not a nested
  `version` struct.
- `numCars` and `driverData[128]` are the **tail**; ReHUD hardcodes 128 driver
  slots (`[MarshalAs(ByValArray, SizeConst = 128)]`), so the array size is fixed
  in practice while the count is not.

## `active()` needs no derivation at all

The spec assumed we would infer "is the player driving" from `sessionPhase` /
`player` presence. `R3EData` has **`gamePaused`, `gameInMenus`, `gameInReplay`**
(and `gameUsingVr`). So slice 03's job is a field mapping, not a heuristic —
much less to get wrong. That also removes the risk of the overlay showing in the
menus.

## Environment facts worth keeping

- RaceRoom is installed: `C:\Program Files (x86)\Steam\steamapps\common\raceroom
  racing experience\Game\RRRE.exe` and `RRRE64.exe`.
- A **`backup_RRRE_jan14.exe`** sits in the same folder — so process matching
  must not be a loose substring test on `RRRE`.
- `psutil` 6.1.1 and Python 3.10.11 are in the sibling `.venv`, so the watcher
  needs no new dependency.
- `typedstruct(pack=1)` (thirdparty `_common.py`) builds `_fields_` from class
  annotations — usable for the R3E structs, but slice 01 may prefer an explicit
  `_fields_` list for a 1000-line-layout struct. Decide there, with the golden
  table as the arbiter.
- Suite baseline moved **12/12 → 13/13**; 13 is the floor for every later merge.
- The untracked `Circuit de Spa-Francorchamps.turns.json` was real generated data
  (its 17 offsets matched lap-telemetry's `spa-francorchamps` preset exactly) and
  is now committed, after its generator inputs were committed in lap-telemetry
  `21a8186`.
