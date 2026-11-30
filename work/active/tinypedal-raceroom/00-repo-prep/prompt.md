# Slice 00 — make the fork cheap to merge, and give RaceRoom a home

## Mission

Before a single line of RaceRoom code exists, make the fork's upstream merges
mechanical. The standing requirement from the driver:

> all changes in the TinyPedal repo, but they must be easy to merge when
> TinyPedal updates come, and nothing should break — except the RaceRoom API
> integration.

That last clause is the acceptance test for every future merge: everything green
except RaceRoom, which is allowed to need re-integration.

This slice adds no product code. It adds the rails that keep slices 01–03 (and
every later fork feature) from turning the next upstream merge into archaeology:

1. a **declared, machine-checked fork delta**;
2. a **pre-registered touchpoint list** for the RaceRoom integration, so its
   upstream footprint cannot grow silently;
3. a **baseline** so the delta is measured against the upstream release we
   actually merged;
4. the **remote topology** (public upstream, private integration repo) and the
   branch policy that keeps `master` mergeable.

## Contract for this slice

1. **R1 — the delta is measured, never remembered.**
   `docs/fork-baseline.txt` names the upstream release tag merged into `master`
   (currently `v2.53.0`). `tests/test_fork_manifest.py` diffs that tag against
   `HEAD` and enforces the result.
2. **R2 — the manifest is enforced in both directions.**
   `docs/fork-touchpoints.txt` lists the upstream files the fork may modify.
   - a modified upstream file **missing** from the list fails (undeclared merge
     cost);
   - a listed path that is **no longer** modified also fails (a stale list lies
     about the delta);
   - a listed path that does not exist fails (typo / deleted file);
   - `docs/FORK.md` must mention every listed path (prose cannot drift from the
     enforced list — the test caught exactly this once already).
3. **R3 — new files are free.** The test reports added files but never fails on
   them. The convention is "new behaviour in new files"; the manifest exists to
   police the exception, not the rule.
4. **R4 — the RaceRoom footprint is pre-registered.** Five upstream files, six
   edits, written down in `docs/FORK.md` *before* the code exists:
   `adapter/__init__.py`, `constant.py`, `setting/default_api.py`,
   `api_control.py`, `hotkey/command.py`. `overlay_control.py` is explicitly
   **not** on the list (the overlay already shows/hides on
   `api.read.state.active()`). A sixth file needs a written decision first.
5. **R5 — markers going forward.** Any block added to an upstream file carries
   `# FORK(<feature>):` so a merge conflict is self-explaining and
   `git grep -n 'FORK(' -- tinypedal/` lists every touch. The ten existing fork
   edits **predate** the convention: they stay as they are, recorded in the
   manifest. A marker sweep across working code buys nothing and risks exactly
   the breakage this slice exists to prevent.
6. **R6 — the merge procedure is a command list, not folklore.** In
   `docs/FORK.md`: baseline first, `git merge --no-ff <tag>` of releases (never
   `upstream/master`), suite before and after, bump the baseline, re-run.
   Fork commits are merged, never rebased onto upstream.
7. **R7 — remote topology.** `upstream` = `TinyPedal/TinyPedal`, fetched for
   tags only in practice; the integration fork is the private repo we push to.
   The exact remote names are recorded here once the driver picks the repo name
   (see "Remote setup" below).
8. **R8 — no stubs.** No `r3e_*.py` placeholder files, no empty test files, no
   config block for an API that does not exist yet. Test-first applies: slice 01
   starts with a failing test, not with scaffolding that pretends to work.

## Remote setup

Decided by the driver: **keep `origin` public**, private integration repo as a
second remote.

| Remote | URL | Use |
|---|---|---|
| `upstream` | `TinyPedal/TinyPedal.git` | fetch releases/tags only, never push |
| `private` | `vasco-duarte-oikosofy/tinypedal-private.git` (PRIVATE) | every fork commit; `master` tracks `private/master` |
| `origin` | `vasco-duarte-oikosofy/tinypedal.git` (PUBLIC) | publication copy, deliberately lags (277 commits behind at slice 00) |

Created and pushed:

```bash
gh repo create vasco-duarte-oikosofy/tinypedal-private --private --description ...
git remote add private https://github.com/vasco-duarte-oikosofy/tinypedal-private.git
git push -u private master      # 0865043c, verified private/master == master
```

`origin` is a standalone repo, not a GitHub fork link (`isFork: false`,
`parent: null`), owned by the driver with admin rights — so it can be flipped
private later without fighting the fork network, and it was deliberately left
alone. The documented rule (`docs/FORK.md`): push to `private` routinely, to
`origin` only when the work is meant to be public; never let the two drift
silently.

## Branch policy

- `master` is the integration branch: always merges upstream cleanly, always
  passes `tests/run_all.py`.
- RaceRoom work happens on `raceroom` and merges into `master` when the batch
  gate passes.

## Batching exception (driver decision)

The driver asked for slices **01–03 to land in one go**. That is an explicit
override of the usual one-slice-at-a-time rule, recorded here so no later agent
"fixes" it:

- `raceroom` may accumulate slices 01 → 02 → 03 as three reviewable commits
  (still one slice per commit, still test-first) and merge to `master` once.
- The merge gate for that batch is: `tests/run_all.py` fully green **plus** the
  live acceptance in each of the three prompts (read `$R3E`, widgets live,
  start-RR-and-it-appears).
- Any slice after 03 goes back to one-at-a-time.

## Test first

`tests/test_fork_manifest.py` is written before the manifests it enforces, and
it must prove its own teeth:

- it fails on an undeclared modified upstream file (temporarily touch a file in
  the list, then remove it);
- it fails on a stale entry;
- it fails when `docs/FORK.md` forgets a path — this one fired for real during
  this slice, on the four `tinypedal/userfile/*.py` rows written as a glob.

Record the baseline run: `tests/run_all.py` must be **13/13** after this slice
(12/12 before it), and that number is the floor for every later merge — "nothing
should break" is only checkable against a recorded baseline.

## Non-goals

- No `r3e_*.py`, no `_process_watch.py`, no API registration (slices 01–03).
- No change to any existing fork feature to satisfy the manifest.
- No GitHub Actions / CI workflows: the gate is local, run by the agent.
- No upstream pull request, no contact with upstream maintainers.
- No re-marker sweep of the ten existing fork edits.

## Acceptance

- `tests/test_fork_manifest.py` passes, and has been observed failing for each of
  its three failure modes.
- `tests/run_all.py` = 13/13.
- `docs/FORK.md` states the delta (10 modified / 41 added against `v2.53.0`), the
  six pre-registered RaceRoom edits, the merge procedure and the branch policy.
- Remote configured per the driver's choice, `master` pushed to it.
- `work/active/tinypedal-raceroom/PLAN.md` carries slice 00 as ✅ with hashes and
  the batching exception.

## Handoff must record

The chosen remote name and repo, the baseline tag, the exact gate command, the
manifest's failure modes, and anything the driver deferred (e.g. the untracked
`tinypedal/data/turn_labels/Circuit de Spa-Francorchamps.turns.json` still
sitting in the working tree).
