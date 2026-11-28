#!/usr/bin/env python3
"""Live check: does lift and coast reach the widget?

Answers the one question the offline test cannot: is the game actually feeding
`mLiftAndCoastProgress` while you drive, and would the Lift and coast LED widget
light its three middle LEDs for it?

It reads LMU's shared memory through TinyPedal's own library and its own preset
loading, then asks the widget's own `led_brush_indexes()` / `telltale_brush()`
what the bar would paint — no second copy of the rule lives here. Nothing is
grabbed or shown, so it runs headless next to the game.

Run it with the sibling TinyPedal venv (it needs PySide2 and `tinypedal`), from
anywhere:

    ../tinypedal/.venv/Scripts/python.exe dev/scripts/probe_lift_and_coast.py
    ../tinypedal/.venv/Scripts/python.exe dev/scripts/probe_lift_and_coast.py --seconds 90

How to make the lift and coast demand appear (LMU): it is the game's own prompt,
so it only lights while the game wants you to save. Set a fuel/NRG amount (pit
menu or MFD) below what the stint would burn at your normal pace, then drive a
lap. If the byte stays 0 for the whole run the result is INCONCLUSIVE, not FAIL:
nothing was asked for, so nothing could be shown.

Exit codes: 0 = the demand reached the widget, 1 = the read path or the widget
decision broke, 2 = inconclusive (no demand from the game during the run).
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TINY = ROOT.parent / "tinypedal"

# TinyPedal's widget modules read the loaded preset at import time, and the
# shared-memory struct lives next to them, so use both from the sibling checkout.
sys.path.insert(0, str(TINY))
os.chdir(TINY)

SEPARATOR = "-" * 78


def load_widget_module():
    """Import the real LED bar with a real preset loaded first."""
    from PySide2.QtWidgets import QApplication

    QApplication.instance() or QApplication([])
    from tinypedal.const_file import FileExt
    from tinypedal.setting import cfg

    cfg.load_global()
    cfg.set_next_to_load(f"{cfg.preset_files()[0]}{FileExt.JSON}")
    cfg.load_user()

    from tinypedal.widget.lift_and_coast_led import (  # noqa: F401  (real defaults)
        LEDBar,
        led_brush_indexes,
        lico_led_span,
    )

    return LEDBar, led_brush_indexes, lico_led_span


def make_fonts(bar):
    """One glyph per brush index, so the printed pattern is the painted pattern."""
    brushes = bar.brush_led
    return {
        0: "o",  # off
        1: "*",  # lift and coast, below the critical multiplier
        2: "!",  # lift and coast, critical
        **{index: "#" for index in range(3, len(brushes))},  # telltales
    }


def pattern_text(indexes, glyphs):
    return "".join(glyphs.get(index, "?") for index in indexes)


def read_vehicle(shared):
    """Which car publishes this channel matters: it is not every car/class."""
    from pyLMUSharedMemory import lmu_enum

    index = shared.LMUData.telemetry.playerVehicleIdx
    vehicle = shared.LMUData.telemetry.telemInfo[index]
    scoring = shared.LMUData.scoring.vehScoringInfo[index]
    try:
        vehicle_class = lmu_enum.LMUVehicleClass(vehicle.mVehicleClass).name
    except ValueError:
        vehicle_class = str(vehicle.mVehicleClass)
    return (vehicle.mVehicleModel.decode("utf-8", "replace"), vehicle_class,
            scoring.mDriverName.decode("utf-8", "replace"))


def read_player(shared):
    """Plain values only.

    Keeping a ctypes view of the shared buffer alive stops the map from closing
    ("cannot close exported pointers exist"), so the view dies inside this call.
    """
    index = shared.LMUData.telemetry.playerVehicleIdx
    vehicle = shared.LMUData.telemetry.telemInfo[index]
    return (int(vehicle.mLiftAndCoastProgress), bool(vehicle.mABSActive),
            bool(vehicle.mTCActive), float(vehicle.mFuel), float(vehicle.mVirtualEnergy))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seconds", type=float, default=60.0,
                        help="how long to watch (default 60)")
    parser.add_argument("--hz", type=float, default=10.0,
                        help="poll rate (default 10 per second)")
    parser.add_argument("--simulate", action="store_true",
                        help="walk a synthetic 0..255 ramp instead of reading the game")
    args = parser.parse_args()

    try:
        LEDBar, led_brush_indexes, lico_led_span = load_widget_module()
        from pyLMUSharedMemory import lmu_data
    except Exception as error:  # noqa: BLE001 — a probe, report and stop
        print(f"FAIL: could not load the widget or the shared-memory struct: {error!r}")
        print("  run with the sibling venv: ../tinypedal/.venv/Scripts/python.exe")
        return 1

    bar = LEDBar(parent=None, led_width=10, led_height=10, led_radius=0, led_count=10,
                 margin=0, inner_gap=2, orientation=0, show_background=False,
                 background_color="#000000", led_outline_color="#88888888",
                 led_outline_width=0, lift_and_coast_color_off="#111111",
                 lift_and_coast_color_low="#00FF88", lift_and_coast_color_critical="#FF0000",
                 tc_activation_color="#FFAA00", abs_activation_color="#0088FF",
                 wheel_lock_color="#FF2200", wheel_slip_color="#FFFF00",
                 lift_and_coast_multiplier_critical=0.8)
    first, span = lico_led_span(bar.led_count)
    glyphs = make_fonts(bar)

    if args.simulate:
        print("SIMULATED run: values are a synthetic ramp, the game is not read.")
        shared = None
    else:
        try:
            shared = lmu_data.SimInfo()
        except Exception as error:  # noqa: BLE001
            print(f"FAIL: could not open LMU shared memory: {error!r}")
            print("  is LMU running with plugins enabled "
                  "(Settings -> Gameplay -> Enable Plugins)?")
            return 1

    if shared is not None:
        model, vehicle_class, driver = read_vehicle(shared)
        print(f"Car: {model} ({vehicle_class}), driver {driver}")

    print(SEPARATOR)
    print(f"Watching mLiftAndCoastProgress for {args.seconds:.0f}s at {args.hz:.0f} Hz")
    print(f"Bar: {bar.led_count} LEDs, lift and coast reserved = #{first}-#{first + span - 1}"
          f"  (o off, * lift and coast, ! critical, # telltale)")
    print(SEPARATOR)

    interval = 1.0 / max(args.hz, 1.0)
    start = time.monotonic()
    deadline = start + args.seconds
    buckets = [0] * 5  # 0, 1-63, 64-127, 128-191, 192-255
    frames = lit_frames = 0
    highest = 0
    steps = set()
    telltale_frames = 0
    last_state = None
    last_print = 0.0

    try:
        while time.monotonic() < deadline:
            if shared is None:  # --simulate
                raw = int(255 * (1 - math.cos(frames / 12)) / 2)
                abs_active, tc_active = frames // 40 % 2 == 0, frames // 25 % 2 == 0
                fuel, virtual_energy = 30.0, 0.5
            else:
                raw, abs_active, tc_active, fuel, virtual_energy = read_player(shared)

            bar.lico = raw / 255
            bar.abs_active = abs_active
            bar.tc_active = tc_active

            indexes = led_brush_indexes(
                bar.led_count, bar.lico, bar.lico_critical, bar.telltale_brush())
            reserved = indexes[first:first + span]
            lit = sum(1 for brush in reserved if brush in (1, 2))

            frames += 1
            highest = max(highest, raw)
            buckets[0 if raw == 0 else min(4, 1 + (raw - 1) // 63)] += 1
            lit_frames += raw > 0
            if any(brush >= 3 for brush in indexes):
                telltale_frames += 1
            if lit:
                steps.add(lit)

            state = (raw, lit, bar.telltale_brush())
            now = time.monotonic()
            if state != last_state or now - last_print >= 2.0:
                last_state, last_print = state, now
                elapsed = now - start
                print(f"  t+{int(elapsed // 60)}:{int(elapsed % 60):02d}  "
                      f"raw {raw:3d}/255  lico {bar.lico:0.2f}  "
                      f"middle {pattern_text(reserved, glyphs)}  "
                      f"bar {pattern_text(indexes, glyphs)}  "
                      f"fuel {fuel:5.1f}L  VE {virtual_energy:0.3f}")

            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n  stopped early")
    finally:
        if shared is not None:
            try:
                shared.close()
            except Exception:  # noqa: BLE001
                pass

    print(SEPARATOR)
    print(f"frames {frames}  with demand {lit_frames}  telltale outside {telltale_frames}"
          f"  highest raw {highest}  middle steps seen {sorted(steps) or 'none'}")
    print("raw spread: " + " | ".join(
        f"{label} {count}"
        for label, count in zip(("0", "1-63", "64-127", "128-191", "192-255"), buckets)))
    if highest <= 0:
        print("RESULT: INCONCLUSIVE — the game never asked for lift and coast.")
        print("  Set a fuel/NRG target below what the stint needs, then drive a lap.")
        return 2
    if not steps or steps - {1, 2, 3}:
        print("RESULT: FAIL — the game sent a demand but the middle LEDs did not follow it.")
        return 1
    print("RESULT: PASS — the demand reaches the widget and fills the middle LEDs.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
