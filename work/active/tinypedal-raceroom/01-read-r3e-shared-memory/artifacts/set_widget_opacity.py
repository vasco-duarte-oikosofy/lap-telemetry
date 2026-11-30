"""Set every widget's window opacity in one preset, in one shot.

Why this exists: with `compatibility.enable_translucent_background` off (the only
mode that survives over RaceRoom), each widget's window is a *constant-alpha*
layered window, and `opacity` is that alpha. Lowering it makes the dark
background see-through - but it dims the whole widget, text included, because it
is one alpha for the entire window. That is the trade-off; tune the number.

The alternative is real per-pixel transparency (crisp text, no dark background):
turn `enable_translucent_background` back on, which only works over RaceRoom if
Windows stops promoting the game to a flip-model presentation - i.e. untick
"fullscreen optimizations" on RRRE64.exe / RRRE.exe.

Usage (TinyPedal MUST be closed - it rewrites the preset on exit):

    .venv/Scripts/python.exe <this file> 0.7
    .venv/Scripts/python.exe <this file> 0.6 --preset settings/Other.json
"""

import argparse
import json
import pathlib
import sys


def tinypedal_running() -> bool:
    try:
        import psutil
    except ImportError:
        return False
    for proc in psutil.process_iter(["cmdline"]):
        args = [arg.lower().replace("\\", "/") for arg in proc.info["cmdline"] or []]
        if any(arg.endswith("run.py") or arg.endswith("tinypedal.exe") for arg in args):
            return True
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("opacity", type=float, help="0.0 - 1.0, e.g. 0.7")
    parser.add_argument("--preset", default="settings/RaceRoom.json",
                        help="preset file to edit (default: settings/RaceRoom.json)")
    parser.add_argument("--force", action="store_true",
                        help="edit even if TinyPedal is running (it will overwrite)")
    args = parser.parse_args(argv)

    if not 0.0 < args.opacity <= 1.0:
        print("opacity must be in (0.0, 1.0]")
        return 2
    if tinypedal_running() and not args.force:
        print("TinyPedal is running - close it first, or it will save over the change.")
        return 1

    path = pathlib.Path(args.preset)
    if not path.is_file():
        print(f"no such preset: {path}")
        return 1

    sys.path.append(".")
    sys.path.append("thirdparty")
    sys.path.append("tests")
    import _tiny_support  # noqa: F401  (package globals)
    from tinypedal.setting.default_widget import WIDGET_DEFAULT

    data = json.loads(path.read_text(encoding="utf-8"))
    backup = path.with_suffix(path.suffix + ".backup-pre-opacity")
    if not backup.exists():
        backup.write_text(json.dumps(data, indent=4), encoding="utf-8")
        print(f"backup written: {backup}")

    changed = []
    for name, block in data.items():
        if name in WIDGET_DEFAULT and isinstance(block, dict):
            block["opacity"] = args.opacity
            changed.append(name)
    path.write_text(json.dumps(data, indent=4), encoding="utf-8")
    print(f"{len(changed)} widgets set to opacity {args.opacity} in {path}")
    print("restart TinyPedal to see it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
