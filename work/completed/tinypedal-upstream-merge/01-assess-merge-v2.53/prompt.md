# Slice 01 — assess the upstream merge (v2.53.0 / upstream master)

**Outcome:** a decision, backed by measurements, on whether the fork
(`C:\Users\duart\tinypedal`, `master` @ `9ce045d9`) should merge upstream
`TinyPedal/TinyPedal` — and a precise description of the work if it does.

**This slice does NOT merge.** No commit, no conflict resolution and no file
change is made in the sibling repo. The trial merge happens in a throwaway git
worktree and is deleted afterwards.

## Do

1. Add an `upstream` remote to the sibling repo (fetch only, never push) and
   fetch tags + `upstream/master`.
2. Identify the merge base and quantify both sides:
   - upstream-only commits, files, line counts, renames, deletions, new submodules;
   - fork-only commits, files, line counts;
   - which files both sides changed (the conflict surface).
3. Run `git merge-tree --write-tree master upstream/master` to get the textual
   conflicts without touching a working tree.
4. Do a throwaway trial merge in `/tmp` (`git worktree add --detach`) to see the
   conflict hunks, then check what breaks *after* a naive resolution:
   run every fork-owned test script in `tests/` and record the failures.
5. Read the upstream `docs/changelog.txt` for v2.47.0 … v2.53.0 and the WIP
   section, and separate what matters for an LMU-only driver from what does not.
6. Write the artifacts:
   - `artifacts/upstream-delta.md` — what upstream changed and why
   - `artifacts/conflict-report.md` — textual conflicts + measured semantic breaks
   - `artifacts/merge-spike.md` — exact commands and results of the trial merge
   - `artifacts/proposal.md` — recommendation, options, effort, risks
7. Delete the worktree. Leave the sibling repo's working tree untouched.

## Acceptance

- `artifacts/proposal.md` answers "worth merging?" with a recommendation, the
  effort, and the failure modes.
- Every claim in the artifacts is a number or a command output, not an impression.
- The sibling repo has no new commits, no modified files, and no merge in
  progress; only the `upstream` remote is added.
- Slice status in `PLAN.md` is ✅ and `handoff.md` / `learnings.md` exist.
