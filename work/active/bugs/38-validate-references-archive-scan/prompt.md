# Bug 38: `validate_reference_laps.py` can only scan the whole archive

## Status

📋 Open — not started. Prompt only.

## Symptom

The documented, required post-export check cannot be run the way it is
documented. Every reference-lap refresh is supposed to end with a validation of
**the file that changed**; the shipped tool has no way to express that, so the
only available invocation is an archive-wide scan that reads the whole session
corpus.

Hit on 2026-11-28, immediately after a legitimate update. The `/update-coach`
skill's step 4 says:

> Validate the changed reference against its own source session. Do **not** run
> an archive-wide scan (`validate_reference_laps.py`) unless the user asks.

and then offers this script as the validation step — a contradiction that the
agent cannot resolve. The scan was started anyway (there was no alternative),
did not finish inside a 300 s timeout, and was abandoned. So the reference
update shipped with **no validation at all**.

Scale of what a single-refresh validation currently costs:

| fact | value |
|---|---|
| reference laps on disk | 44 parquet files |
| session corpus indexed for provenance | 1 563 MB (`sessions/`) + 164 MB (`dev/sessions/`) |
| sessions per busiest track | Barcelona 55, Fuji 35, Le Mans 32, Jerez 30, Mugello 28 |
| measured cost of **3** refs + their provenance | 1.1 s, 107 MB read |
| full run | did not finish in 300 s |

The 3-ref measurement is the interesting one: the cost is not the reference
files (they are small), it is `pq.read_table()` over **every candidate source
session for every track that has a reference**, repeated per reference on that
track. A track with four reference cars gets its ~30 sessions read four times.

## Root cause

`dev/scripts/validate_reference_laps.py::main()` has no filter of any kind:

```python
refs = sorted(REF_DIR.glob("*.parquet"))       # all 44
...
for d in SESSION_DIRS:                          # whole corpus, eagerly
    for p in sorted(d.glob("session_*.parquet")):
        sessions_by_track.setdefault(...).append(p)
...
for ref in refs:                                # and then reads per ref
    for sp in sessions_by_track.get(track, []):
        table = pq.read_table(sp, columns=[...])
```

There is no `argparse` at all — the module docstring describes the archive-wide
behaviour as *the* behaviour, and `main()` takes no arguments. `--help` runs the
whole scan (it was tried: it printed validation output instead of usage).

The knowledge of *which* file changed already exists two lines away: the updater
prints `AUDIT: 1 reference lap changed (added: [...], superseded: [...])`. It is
simply not passed anywhere.

## Impact

- The documented per-refresh validation is unenforceable: agents either skip it
  (what happened today) or block for minutes on I/O they do not need.
- Because it is slow, it gets run *after* several refreshes or not at all, which
  is exactly the wrong cadence for a check meant to guard each write.
- `--help` is destructive of time rather than informative.
- It scans `dev/sessions/` too (a 164 MB tree of ad-hoc recordings), which no
  per-refresh validation needs.

## Proposed fix

Give the script a CLI, with **changed-only as the default**:

```
python dev/scripts/validate_reference_laps.py                     # changed refs only (default)
python dev/scripts/validate_reference_laps.py --ref <path> [...]  # named refs only
python dev/scripts/validate_reference_laps.py --all               # the current archive-wide scan
```

- **Default (no flags)** = references that differ between the working tree and
  `HEAD` inside `product/data/reference-laps/` (added, modified **and deleted**),
  computed with git (`git status --porcelain` / `git diff --name-status HEAD`).
  Deleted files are reported as "superseded, nothing to validate" and are not a
  failure.
- **`--ref`** validates exactly the paths given (repeatable, or `nargs="+"`);
  paths outside the reference directory are an argument error, not a silent pass.
- **`--all`** keeps today's behaviour byte-for-byte, including exit codes, and
  should be the only path that scans `dev/sessions/`.
- **`--base <rev>`** optional, for validating against something other than
  `HEAD` (useful in a scripted export). YAGNI unless trivially cheap.
- **Lazy provenance indexing**: build `sessions_by_track` only for the tracks of
  the refs actually being validated. That is the whole performance fix.
- **No git available** (tarball checkout, detached workspace): print an
  actionable error naming `--ref` and `--all`. Never fall back to a silent
  archive scan.
- **Exit codes**: `0` all validated references OK (or nothing changed — say so
  in one line, not an error), `1` any validation failure, `2` usage error.
  Keep today's `1` for "no reference laps found" when `--all` finds an empty
  directory.

Out of scope, but worth noting for whoever implements: the updater already knows
the changed path at the end of its run, so a `--validate` flag on
`update_reference_and_coaching_model.py` is an alternative that would make this
unskippable. Do not build it as part of this bug.

## Tests to add (test-first, in `dev/scripts/`)

A new `dev/scripts/test_validate_reference_laps_scope.py` (+ the standard
`.js` wrapper), using a temporary reference directory and a temporary session
directory:

1. **Default validates only the changed ref.** One good ref, one *broken* ref
   (wrong filename time). With only the good ref registered as changed, the run
   exits `0` and prints exactly one OK line. This is the regression that proves
   it is not scanning the archive.
2. **A broken changed ref still fails.** Same fixture, changed ref = the broken
   one → exit `1`, and the failure names that file.
3. **`--ref` is exact.** Passing a good ref while a broken one sits beside it →
   exit `0`, one line of output.
4. **Deleted reference is not a failure.** Changed set = a path that no longer
   exists → exit `0` with a "nothing to validate (superseded)" line.
5. **`--all` is unchanged.** Both fixtures present → exit `1`, both files
   visited; an empty directory still exits `1` with "No reference laps found."
6. **No git** → exit `2` with a message naming `--ref` / `--all`, and **no**
   reference file is read (assert via a directory the test can prove was not
   touched, or by monkeypatching `pq.read_table`).

Keep the real-archive behaviour pinned by one existing-style assertion: with
`--all` over the shipped directory, the count of validated files equals the
number of `*.parquet` files present.

## Acceptance

- After `update_reference_and_coaching_model.py` refreshes one reference,
  `python dev/scripts/validate_reference_laps.py` validates exactly that file,
  in about a second, and prints one line.
- `--all` reproduces today's output and exit code on the shipped archive.
- `--help` prints usage and does not scan anything.
- `bash scripts/test-summary.sh dev/scripts/test_validate_reference_laps_scope.js`
  passes, plus the `session-debrief` and `update-coach` feature suites (both
  document the validation step).
- Update the two places that teach the old invocation: the `/update-coach`
  skill (step 4) and `dev/scripts/EXTRACT_AND_STORE_REFERENCE_LAP.md`. **Do not**
  edit `AGENTS.md` — ask the user first (standing order).

## Notes for the implementing agent

- Read `docs/TESTING_LESSONS.md` before writing the Python test wrapper (L12).
- One slice: this bug only. Do not also fix the missing `--help`, the eager
  corpus index for `dev/sessions/`, or the sibling updater flag — the first two
  fall out of the fix, the third is deliberately deferred.
- Verify on the real input before closing: refresh one reference through the
  guarded updater, then run the new default and confirm it validates only that
  file. Do not hand-edit anything under `product/data/`.
