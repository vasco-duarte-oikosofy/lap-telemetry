# Slice 02 — merge upstream (test strategy first)

**Outcome:** upstream merged into the sibling fork, with the fork's features
covered by a test suite that was written and proven green *before* the merge,
and green again afterwards.

**Target:** upstream `v2.53.0` (`a12ae3fe`) — not `upstream/master`, because the
42 commits after the tag are polish and one of them moves `Relative Module` into
`Vehicles Module` (`9578dfb5`), i.e. a restructure we do not need in the same
slice. Re-evaluate for the next merge.

## Phase A — test strategy, implementation, green baseline (BEFORE the merge)

1. Write the strategy: `artifacts/test-strategy.md`.
2. Implement the missing guards in the sibling `tests/`:
   - `_tiny_support.py` — the only place that knows version-dependent imports
     (`const_file`/`constant`, `setting`/`configuration`,
     `template/setting_widget`/`setting/default_widget`) and the RestAPI host
     resolution difference; existing scripts now import it instead of upstream
     internals.
   - `test_widget_contract.py` — every widget module imports, has a default
     options block, and constructs from a real loaded preset; the fork's own
     options still exist with the defaults they need.
   - `test_userfile_robustness.py` — a NUL/truncated/empty user file returns the
     defaults instead of killing a module thread; a readable file is still read.
   - `test_localhost_connect.py` — the RestAPI client reaches a loopback server
     configured as `localhost` within the request timeout, and a stalled server
     yields an empty body rather than an exception.
   - `test_turn_label_data.py` — the packaged-file contract: schema, track name,
     lap length, turn numbers/names, `s_frac` range and uniqueness, agreement
     with `apex_s_m`, placement+orientation pairing, loader round-trip.
   - `run_all.py` — one command, one process per script, PASS/FAIL gate.
3. Prove the guards bite: the userfile test must FAIL on the commit before the
   `csv.Error` fix (`558bec7b^`), and pass after it.
4. Baseline: `tests/run_all.py` green on the unmerged fork.
5. Commit the tests in the sibling repo before touching the merge.

## Phase B — the merge

1. Merge `v2.53.0` in a worktree, resolve the three conflicts
   (`.gitignore`, `async_request.py`, `track_map.py`).
2. Re-integrate the turn-label drawing onto upstream's sector-aware map path and
   settle the orientation precedence (packaged vs `minfo.mapping.orientation`).
3. Repair only the shim (`_tiny_support.py`) for renames; nothing else in the
   test suite may need a version-dependent edit.
4. Re-init submodules from `thirdparty/`, update the fork's docs (`CLAUDE.md`,
   `GETTING_STARTED.md`, `start.*`) for the new layout.

## Phase C — end-to-end after the merge

1. `tests/run_all.py` green (all scripts, including upstream's new
   `test_async_request.py`, `test_lmu_connector.py`, `test_rf2_connector.py`,
   `test_acc_connector.py`).
2. Render every shipped placement through the real widget at 250/400/600 px and
   0/90° with the driver's own map, compare against the pre-merge images
   (`test_turn_labels_render.py --save`).
3. LICO centre-LED pixel test green on the merged widget.
4. Driver's real preset still loads (widget contract test uses it) and the
   turn-label options are present.
5. Record results in `artifacts/test-results-post-merge.md`.

## Acceptance

- Phase A committed and green **before** the merge commit.
- Merge commit on the sibling `main`/`master`, no conflict markers, no
  `--ours`/`--theirs` leftovers.
- Post-merge `tests/run_all.py` green; review images visually unchanged except
  where upstream's features change them (documented in the handoff).
- `learnings.md` + `handoff.md` written; `PLAN.md` updated with the hashes.
