# Slice 01 — learnings

## Summing the golden table by hand, before writing any ctypes, paid off

25 struct sizes and 47 field offsets were derived from `r3e.h`/`R3E.cs` by adding
up field widths, then written into the test **before** the module existed. Every
single one matched on the first run — including the total `R3EData` size of
**43,996 bytes** (`2012 + 128 × 328`). That is the opposite of how this usually
goes, and it is because the table was built from the header, not from ctypes.

The one place the arithmetic nearly bit: in `PlayerData` the **nine doubles sit
between the `Vector3` block and the `TireData` block** (steeringForce … torqueMguK
at 280–344). Miscount them and `suspensionDeflection` (352), `camber` (416) and
`rideHeight` (448) all shift by 40 bytes — the tyres-and-wheels slice would have
read suspension data as camber, plausibly, for weeks.

Two facts worth keeping: `allDriversOffset` is the offset of **`numCars`**
(2008), while `driverData` starts at 2012; and `DriverData` is 328 bytes, of
which the first 128 are the driver name/ids block.

## Two files, not one

The layout is 151 fields on its own; with the reader in the same file the module
would have been well over the 437-line ceiling. Split by job:

- `adapter/r3e_structures.py` — the published region, nothing else;
- `adapter/r3e_sharedmemory.py` — policy: open, gate the version, copy or share,
  bound the opponent array.

Both are new files, so the fork manifest is untroubled.

## Copy mode is not the LMU pattern, because the mapping is read-only

`lmu_mmap.MMapControl` copies with `self._buffer[:] = self._mmap_buffer` because
`platform_mmap` hands it a **writable** mapping it created itself. We must not
create `$R3E`, so the view is read-only, and:

- `ctypes.from_buffer` refuses a read-only view — copy access goes through
  `from_buffer_copy(string_at(view, size))`;
- direct access uses `R3EData.from_address(view)`, no buffer protocol involved.

At 43,996 bytes per frame, copy access is ~2.6 MB/s at 60 Hz — the same order as
LMU's copy, so it stays the default.

## Mapping exactly our struct size *is* the size guard

Requesting `MapViewOfFile` for `sizeof(R3EData)` bytes fails if the game published
a smaller region, which gives the refusal for free — no `VirtualQuery`, no
probing. Combined with the version gate, the only two ways to be "available" are:
v3.4 and at least as large as the v3.4 layout.

## A mapped view outlives the game, so exit detection cannot come from memory

This corrects an assumption in the slice prompt. Closing the producer in the
test does not make the reader "not running": the kernel mapping object is
reference-counted and our handle keeps it alive, so the view stays readable and
frozen. `open()` therefore reports what was true *at open time*, and the
**process watcher in slice 03 is load-bearing**, not a nicety. There is also no
"region removed between polls" event to test for; the honest test is "absent at
open time" (which exists) plus "the watcher calls `close()` when the process
goes away" (slice 03).

## Small traps

- `R3EData.player.__class__` is a `CField`, not the struct type — the offsets
  test has to import `PlayerData` explicitly to reach `.offset`.
- The synthetic mapping needs a name unique per run (`$R3E_test_<pid>`); two
  concurrent test processes would otherwise fight over one region.
- Windows `mmap.mmap(-1, size, "$R3E")` and `OpenFileMappingW` see the same
  session-local namespace, so the test and the reader agree without any prefix.
- Suite: **13/13 → 14/14**.

## The gate refused the real game — and that was the gate working

The installed build publishes **3.6**, not the 3.4 ReHUD mirrors, so the reader
refused it. Refusing was correct; being *silent* about it was not, and that cost
a live session (see slice 03's learnings: the reader opened once, at attach, and
TinyPedal is always started before the game, so the refusal never reached the
log).

Measuring the live region settled it in one run (`artifacts/r3e_probe.py`): the
game's own header reports `allDriversOffset` 2008 and `driverDataSize` 328, i.e.
exactly the 43,996-byte total of the 3.4 struct, and every field we read is
plausible and self-consistent. So 3.6 is now an accepted layout — as a second
entry in an explicit allowlist, not as a range, because 3.5 has never been
measured.

Two numbers that had been guesses are now measurements: `maxEngineRps` 785 rad/s
= 7500 rpm on a Ferrari 296 GT3 DTM (so the value is radians/second and
`RPS_TO_RPM` is right), and `virtualEnergyLeft` really is `-1.0` when the car has
no VE, alongside a `-1.0` battery SoC.

### Also learned: a "known version" is not a layout check

`driverDataSize`/`allDriversOffset` are published by the game itself. Reading
them costs four bytes and catches the case the version number cannot: a build
that keeps `versionMinor` but moves the driver array. That structural gate is now
the second half of the check.
