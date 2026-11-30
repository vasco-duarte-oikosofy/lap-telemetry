"""Throwaway: measure the LIVE $R3E region against our 3.4 struct.

Not shipped. Prints the game's own header fields (its all_drivers_offset and
driver_data_size tell us where ITS layout puts things) plus every offset the
TinyPedal reader uses, so a mismatch is visible as nonsense instead of a wrong
widget.

    cd C:/Users/duart/tinypedal
    .venv/Scripts/python.exe ../lap-telemetry/work/active/tinypedal-raceroom/01-read-r3e-shared-memory/artifacts/r3e_probe.py
"""

import ctypes
import struct
import sys
from ctypes import wintypes

sys.path.append(".")
sys.path.append("thirdparty")
sys.path.append("tests")

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenFileMappingW.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR)
k32.OpenFileMappingW.restype = wintypes.HANDLE
k32.MapViewOfFile.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD,
                              wintypes.DWORD, ctypes.c_size_t)
k32.MapViewOfFile.restype = wintypes.LPVOID
k32.UnmapViewOfFile.argtypes = (wintypes.LPVOID,)
k32.CloseHandle.argtypes = (wintypes.HANDLE,)

FILE_MAP_READ = 0x0004


def i32(view, offset):
    return struct.unpack_from("<i", ctypes.string_at(view + offset, 4))[0]


def f32(view, offset):
    return struct.unpack_from("<f", ctypes.string_at(view + offset, 4))[0]


def text(view, offset, size=64):
    return ctypes.string_at(view + offset, size).split(b"\x00")[0].decode(errors="replace")


def main():
    handle = k32.OpenFileMappingW(FILE_MAP_READ, False, "$R3E")
    if not handle:
        print("not running: $R3E not found")
        return 1
    # Map the whole region: we do not know its size, and 3.6 is bigger than 3.4.
    view = k32.MapViewOfFile(handle, FILE_MAP_READ, 0, 0, 0)
    if not view:
        print("no view")
        return 1
    try:
        major, minor = i32(view, 0), i32(view, 4)
        all_drivers, driver_size = i32(view, 8), i32(view, 12)
        print(f"header    version {major}.{minor}  allDriversOffset {all_drivers}  "
              f"driverDataSize {driver_size}")
        expect_total = all_drivers + 4 + 128 * driver_size
        print(f"          game's own layout total = {expect_total} bytes "
              f"(our 3.4 struct = 43996)")
        print()
        print("our offsets, read raw:")
        print(f"  player at 40:      userId {i32(view, 40)}  "
              f"simTime {struct.unpack_from('<d', ctypes.string_at(view + 48, 8))[0]:.3f}")
        print(f"  trackName 600:     {text(view, 600)!r}")
        print(f"  layoutName 664:    {text(view, 664)!r}")
        print(f"  trackId 728:       {i32(view, 728)}   layoutId {i32(view, 732)}")
        print(f"  layoutLength 736:  {f32(view, 736):.1f} m")
        print(f"  sessionType 780:   {i32(view, 780)}   sessionIteration {i32(view, 784)}")
        print(f"  sessionPhase 796:  {i32(view, 796)}   inPitlane {i32(view, 848)}")
        print(f"  completedLaps 1028:{i32(view, 1028):>5}   sector {i32(view, 1036)}   "
              f"lapDist {f32(view, 1040):.1f}")
        print(f"  lastLap 1084:      {f32(view, 1084):.3f}   current 1100 {f32(view, 1100):.3f}  "
              f"best 1068 {f32(view, 1068):.3f}")
        print(f"  playerName 1324:   {text(view, 1324)!r}")
        print(f"  carInfo 1196:      {text(view, 1196)!r}")
        print(f"  controlType 1388:  {i32(view, 1388)}")
        print(f"  carSpeed 1392:     {f32(view, 1392):.3f} m/s  ({f32(view, 1392) * 3.6:.1f} km/h)")
        print(f"  engineRps 1396:    {f32(view, 1396):.1f} rad/s -> {f32(view, 1396) * 9.5493:.0f} rpm")
        print(f"  maxEngineRps 1400: {f32(view, 1400):.1f} rad/s -> {f32(view, 1400) * 9.5493:.0f} rpm")
        print(f"  gear 1408:         {i32(view, 1408)} of {i32(view, 1412)}")
        print(f"  fuel 1456:         {f32(view, 1456):.2f} / {f32(view, 1460):.2f} L  "
              f"perLap {f32(view, 1464):.3f}")
        print(f"  virtualEnergy 1468:{f32(view, 1468):.2f} / {f32(view, 1472):.2f} MJ")
        print(f"  throttle 1500:     {f32(view, 1500):.2f}  brake {f32(view, 1508):.2f}  "
              f"steer {f32(view, 1524):.2f}")
        print(f"  tireWear 1680:     FL {f32(view, 1680):.3f}  FR {f32(view, 1684):.3f}")
        print(f"  tirePressure 1712: FL {f32(view, 1712):.0f} kPa")
        print(f"  tireTemp 1744:     FL L {f32(view, 1744):.1f} C / C {f32(view, 1748):.1f}")
        print(f"  brakeTemp 1856:    FL {f32(view, 1856):.0f} C")
        print(f"  numCars 2008:      {i32(view, 2008)}")
        print(f"  driverData 2012:   slotId {i32(view, 2012 + 44)}  "
              f"place {i32(view, 2012 + 132)}  name {text(view, 2012)!r}")
        print()
        print("verdict:")
        expected = {"version": (3, 6), "allDrivers": 2008, "driverSize": 328,
                    "numCars": i32(view, 2008)}
        checks = [
            ("allDriversOffset matches our numCars offset (2008)", all_drivers == 2008),
            ("driverDataSize matches our DriverData (328)", driver_size == 328),
            ("trackName decodes as text", bool(text(view, 600).strip())),
            ("layoutLength is a plausible track length",
            100 < f32(view, 736) < 30000),
            ("numCars is 0..128", 0 <= i32(view, 2008) <= 128),
            ("gear is -2..numGears", -2 <= i32(view, 1408) <= max(i32(view, 1412), 1)),
            ("maxEngineRps in a plausible range (100..2000 rad/s)",
             100 < f32(view, 1400) < 2000),
        ]
        for label, ok in checks:
            print(f"  [{'OK' if ok else 'SUSPECT'}] {label}")
        print(f"  region holds at least our 43996-byte struct: "
              f"{expect_total >= 43996}")
        print(f"  extra bytes beyond our struct: {expect_total - 43996}")
    finally:
        k32.UnmapViewOfFile(view)
        k32.CloseHandle(handle)
    return 0


if __name__ == "__main__":
    sys.exit(main())
