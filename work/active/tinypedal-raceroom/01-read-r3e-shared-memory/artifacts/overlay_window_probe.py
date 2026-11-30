"""Throwaway: is the overlay window hidden, or just underneath the game?

Run this with TinyPedal AND RaceRoom both running, sitting in the car (not in a
menu), then paste the output.

    cd C:/Users/duart/tinypedal
    .venv/Scripts/python.exe ../lap-telemetry/work/active/tinypedal-raceroom/01-read-r3e-shared-memory/artifacts/overlay_window_probe.py

It answers one question the log cannot: does the overlay window still exist and
report itself visible (so the problem is z-order / presentation), or has Qt
hidden it (so the problem is `auto_hide` and `active()`)?
"""

import ctypes
import os
import sys
from ctypes import wintypes

import psutil

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.EnumWindows.argtypes = (ctypes.c_void_p, wintypes.LPARAM)
user32.GetWindowTextW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
user32.GetClassNameW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
user32.GetWindowRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
user32.IsWindowVisible.argtypes = (wintypes.HWND,)
user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowLongW.argtypes = (wintypes.HWND, ctypes.c_int)
user32.GetWindowLongW.restype = wintypes.LONG

GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
WS_EX_TRANSPARENT = 0x00000020
WS_EX_LAYERED = 0x00080000
WS_EX_TOOLWINDOW = 0x00000080


def pids_by_script(script: str, names: tuple[str, ...] = ()) -> set[int]:
    """Processes started with `script` as an argument, or whose name matches.

    Matching on a whole argument, not a substring: a shell command or a log line
    that merely mentions "run.py" would otherwise look like a running TinyPedal.
    """
    found = set()
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        name = (proc.info["name"] or "").lower()
        args = [arg.lower().replace("\\", "/") for arg in proc.info["cmdline"] or []]
        if any(arg.endswith(script.lower()) for arg in args) or name in {n.lower() for n in names}:
            found.add(proc.info["pid"])
    found.discard(os.getpid())
    return found


def describe(hwnd):
    title = ctypes.create_unicode_buffer(256)
    klass = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(hwnd, title, 256)
    user32.GetClassNameW(hwnd, klass, 256)
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    flags = []
    if ex & WS_EX_TOPMOST:
        flags.append("TOPMOST")
    if ex & WS_EX_LAYERED:
        flags.append("LAYERED")
    if ex & WS_EX_TRANSPARENT:
        flags.append("CLICK-THROUGH")
    if ex & WS_EX_TOOLWINDOW:
        flags.append("TOOL")
    return {
        "hwnd": hwnd,
        "pid": pid.value,
        "title": title.value,
        "class": klass.value,
        "visible": bool(user32.IsWindowVisible(hwnd)),
        "rect": (rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top),
        "flags": "|".join(flags) or "-",
    }


def main():
    windows = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def collect(hwnd, _):
        windows.append(hwnd)
        return True

    user32.EnumWindows(collect, 0)

    tiny = pids_by_script("run.py")
    game = pids_by_script("RRRE", names=("RRRE.exe", "RRRE64.exe"))
    print(f"TinyPedal pids: {sorted(tiny) or 'none found'}")
    print(f"RaceRoom pids:  {sorted(game) or 'none found'}")

    foreground = user32.GetForegroundWindow()
    info = describe(foreground)
    print(f"foreground window: {info['title']!r} (pid {info['pid']})")
    print()
    print("top-level windows in Z-ORDER (first = highest):")
    shown = 0
    for hwnd in windows:
        item = describe(hwnd)
        if not item["visible"] or not item["title"]:
            continue
        mark = " <- TinyPedal" if item["pid"] in tiny else ""
        print(f"  {shown:>2}. pid={item['pid']:<6} flags={item['flags']:<18} "
              f"rect={item['rect']} class={item['class']!r} title={item['title'][:40]!r}{mark}")
        shown += 1
        if shown >= 12:
            break
    print()
    print("TinyPedal windows:")
    for hwnd in windows:
        info = describe(hwnd)
        if info["pid"] in tiny:
            print(f"  visible={info['visible']!s:<5} pid={info['pid']} "
                  f"rect={info['rect']} flags={info['flags']} "
                  f"class={info['class']!r} title={info['title']!r}")
    print()
    print("RaceRoom windows:")
    for hwnd in windows:
        info = describe(hwnd)
        if info["pid"] in game and (info["visible"] or info["title"]):
            print(f"  visible={info['visible']!s:<5} pid={info['pid']} "
                  f"rect={info['rect']} flags={info['flags']} "
                  f"class={info['class']!r} title={info['title']!r}")
    print()
    print("reading:")
    print("  TinyPedal windows visible=True but you see nothing -> z-order or "
          "presentation (game draws over it)")
    print("  TinyPedal windows visible=False -> Qt hid it: auto_hide with "
          "active() false, or the overlay was toggled off")
    print("  no TinyPedal windows at all -> the overlay never got created "
          "(check the TinyPedal log)")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
