# Learnings — slice 01 (upstream merge assessment)

- **Upstream's LICO refactor did not touch the code we replaced.** `b4083a36`
  ("cleanup duplicated code in LICO LED widget") rewrote `__init__`/`timerEvent`
  into `set_leds()` + `bars_lico`, but left `LEDBar.paintEvent` — the single-brush
  override our centre-LED change replaces — byte-identical. So our LED feature
  merges with zero conflicts while three unrelated files need hand resolution.
  Don't assume "upstream touched the same widget" means "conflict".

- **Upstream independently implemented our packaged orientation.** `9ec748b8`
  added an `Orient (°)` column per map in the Track Info Editor
  (`minfo.mapping.orientation`, added to `display_orientation` in
  `create_map_path`). We carry the same idea inside each `*.turns.json`. A merge
  that just keeps both rotates the labels twice. Precedence must be decided
  explicitly.

- **`calc.dist` looks absent but exists.** Upstream dropped `calc.distance` and
  `calc.rotate_map`/`calc.deg2rad`; `calculation.py` does `from math import …
  dist …`, so `calc.dist(a, b)` works on module attributes even though there is
  no `def dist`. Grepping the module for `def dist` gives a false negative.

- **`cfg` is no longer importable.** `tinypedal.setting` became
  `tinypedal.configuration`, and the global `cfg` is only created inside
  `_init_globals()`; `from tinypedal.setting import cfg` fails both because the
  module is gone and because the name does not exist at import time. Tests must
  build a local `Configuration()` (its `load_global` / `set_next_to_load` /
  `load_user` / `preset_files` API survived).

- **One import can break several test scripts.** `test_shipped_placements.py` and
  `test_lift_and_coast_led.py` import `test_turn_labels_render` as a support
  module, so a single dead import inside the render test fails four scripts. Fix
  the support module first and re-measure before declaring the suite broken.

- **Our `csv.Error` fix is genuinely fork-only.** Upstream's rewritten userfile
  loaders still use `except (IndexError, ValueError, TypeError)`: a NUL-truncated
  CSV still kills the module thread upstream. That is a good PR candidate — the
  only fork patch upstream would plausibly take.

- **The `.gitignore` negation lines are load-bearing.** Upstream's rewrite groups
  ignore rules and our 20 label files only survive because negations come *after*
  `*.json`. Merging the lists in the wrong order silently drops 88 KB of shipped
  data from the commit.

- **The RestAPI IPv4 fix may be redundant after the merge.** Upstream added a
  `localhost_resolve()` race across `{host, localhost, 127.0.0.1}` with a 1 s
  acceptance window, which covers the slow-`::1` failure our `AF_INET` kwarg
  worked around — but not a reconnect after a failed resolve. Keep the diagnosis
  (our commit message explains the symptom) in case it comes back.

- **A trial merge is cheaper than reading diffs.** `git merge-tree --write-tree`
  (git ≥ 2.38) gave the conflict list in one command with no working tree, and a
  throwaway `git worktree` + `--ours` resolution measured the real breakage
  (5/5 scripts) in minutes. The deleted worktree is what makes this a spike
  rather than a merge.
