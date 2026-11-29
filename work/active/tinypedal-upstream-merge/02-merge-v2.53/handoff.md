# Handoff — slice 02 (upstream v2.53.0 merged)

## State on disk

**Sibling repo `C:\Users\duart\tinypedal`** — clean tree, three new commits:

```
87ac70c9  merge: upstream TinyPedal v2.53.0
6b98f3d0  test(fork): pin what we care about before merging upstream
9ce045d9  feat(turn labels): package the Laguna Seca driver placement   (fork base)
```

- `git merge-base master v2.53.0` is now `a12ae3fe` (the tag itself).
- Submodules live in `thirdparty/` and are initialised (`git submodule status`
  shows all three at the merged commits). The old root `pyLMUSharedMemory/` and
  `pyRfactor2SharedMemory/` directories were removed — they shadowed the
  `thirdparty/` imports.
- `.gitignore` now also ignores `/.venv/`, `/var/`, `/config.lock`; the test
  whitelist is one rule (`!/tests/*.py`) and the turn-label data negation sits
  after the `*.json` rule.
- Local runtime data (`settings/`, `trackmap/`, `deltabest/`, …) untouched.
- `var/review-pre/` and `var/review-post/` hold the 20 rendered track images
  used for the pixel comparison (ignored by git).

## What is live now

- Upstream's features from v2.47.0 … v2.53.0: combined overlay mode, ACC
  support, multi-colour track-map sectors, per-map `Orient (°)`, six new
  widgets, reworked fuel calculator, LMU penalty types, pit-speeding warning,
  optimisation pass.
- Fork features unchanged: turn labels (with packaged placements and rotation),
  LICO centre LEDs, `csv.Error` loader fix (still fork-only — upstream has not
  fixed it), launchers (`start.bat`/`start.ps1`).
- New test entry point: `.venv/Scripts/python.exe tests/run_all.py` (one process
  per script, PASS/FAIL gate, skips dialogs / review scripts / connector
  scripts). Version-sensitive imports live only in `tests/_tiny_support.py`.

## Commands

```bash
cd C:/Users/duart/tinypedal
.venv/Scripts/python.exe tests/run_all.py            # 11/11, ~13 s
.venv/Scripts/python.exe tests/run_all.py test_widget_contract.py
git submodule update --init --recursive              # after any fresh clone
```

Do **not** set `QT_QPA_PLATFORM=offscreen` on Windows: the label tests need the
system fonts. (Headless Linux: set it and install a font set.)

## Deferred / next

- Merge `upstream/master` (42 commits after the tag) next time; it moves the
  Relative Module into the Vehicles Module and renames several widget APIs.
- PR the `csv.Error` loader fix upstream (`558bec7b`); it is the only fork patch
  upstream would plausibly take.
- Human check of removed upstream options against `settings/vasco.json`
  (`Import from LMU Rest API`, engine oil/water temperature, brake-temperature
  `inner_gap`).
- Optional: run the driver's overlay live for one stint to confirm the merged
  map (sector colours) and combined-mode defaults are what he wants.
