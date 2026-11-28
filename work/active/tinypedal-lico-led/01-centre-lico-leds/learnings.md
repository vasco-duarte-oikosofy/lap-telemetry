# Learnings — slice 01, centre LEDs for lift and coast

- **TinyPedal's `.gitignore` ignores `test*.py`.** Any new test file under
  `tests/` needs its own `!/tests/…` negation next to the turn-label entries, or
  `git add` silently refuses it. `test_shipped_placements.py` is tracked only
  because it was added before that pattern grew (or with `-f`), so it is not a
  precedent for leaving the negation out.

- **Importing any `tinypedal.widget.*` module needs a loaded preset first.**
  `tinypedal/api_control.py` reads `cfg.telemetry[...]` at import time, so a bare
  `import tinypedal.widget.lift_and_coast_led` raises
  `'Preset' object has no attribute 'config'`. Reuse
  `tests/test_turn_labels_render.py::load_cfg()` (import it as `support`) *before*
  importing the widget — that is what the existing widget tests do.

- **The vertical orientation flips the viewport.** `set_viewport_orientation()`
  returns a negative-height rect for orientation 1, so a grabbed pixmap read
  top-down lists the LEDs in reverse draw order. Assert on the *set* of colours in
  the middle three for a vertical bar, not on their order, or the test fails for a
  reason that has nothing to do with the change.

- **Pixel sampling is a cheap, honest widget test.** With `led_radius = 0` and
  `led_outline_width = 0`, `QWidget.grab()` + `QImage.pixelColor()` returns the
  exact brush colour, headless, with no window shown and no `QTest` timing. 26
  assertions cover two signals at once in well under a second. That beats asserting
  on the function's return value alone, because the whole bug was in the painter.

- **Even LED counts cannot be centred.** `(n - 3) // 2` puts the extra outer LED on
  the right for `n = 10`. It is arbitrary, so the test pins `(3, 3)` for 10 and
  `(4, 3)` for 12 explicitly — a future "off-by-one fix" has to be a deliberate
  decision rather than a silent shift of the whole bar.

- **The telltale priority chain was worth keeping verbatim.** Pulling it into
  `telltale_brush()` (one `if` per flag, same order) meant the diff of *behaviour*
  stayed at "telltales paint fewer LEDs" — no accidental reordering of
  lock > ABS > slip > TC.

- **`mLiftAndCoastProgress` is dead in LMU (2026-11-28).** 3839 live samples in a
  GT3 (Ferrari 296) and 530 in a Hypercar (Ferrari 499P), two underfueled stints
  ending at 0.4 L fuel / 0.5 % VE, at 5 Hz and again at 20 Hz: the byte never left
  0. The widget's middle LEDs were therefore correct and permanently dark. The
  game's REST API showed an empty pit plan at the same moment, so the only
  untested trigger is a deliberate short fuel/VE target in the pit menu. Everything
  LMU has shipped about "lift and coast lights" is per-car dash hardware, which is
  consistent with a channel that is not wired up as generic telemetry.

- **Probe at one rate only and you learn nothing about aliasing.** The 5 Hz run
  alone left "maybe it is a 100 ms pulse" open; the 20 Hz run closed it. For a
  per-frame indicator, sample faster than the widget repaints before concluding.

- **A probe must name the car.** "The byte is 0" and "this class never publishes the
  byte" are indistinguishable without it; the first run's verdict was ambiguous
  until the model/class were printed (`1577c60`).

- **Cosmetic, not a bug:** the Windows console prints the `check()` detail
  separator `—` as `?` when capturing the sibling test's output without UTF-8
  mode; the wrapper passes `-X utf8`/`PYTHONUTF8=1`, which fixes it.
