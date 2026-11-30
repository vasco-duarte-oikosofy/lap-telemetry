"""Throwaway: print what TinyPedal reads out of a running RaceRoom.

Not shipped, not imported by the app. Run it from the **tinypedal** checkout
with the game sitting in the pits:

    cd C:/Users/duart/tinypedal
    .venv/Scripts/python.exe ../lap-telemetry/work/active/tinypedal-raceroom/01-read-r3e-shared-memory/artifacts/r3e_dump.py

If the struct layout is wrong, every number below is noise - that is the point
of looking at it once, by eye, before any widget depends on it.
"""

import ctypes
import sys

sys.path.append(".")
sys.path.append("thirdparty")
sys.path.append("tests")

import _tiny_support  # noqa: E402,F401  (package globals + thirdparty path)

from tinypedal.adapter.r3e_sharedmemory import R3EMapping  # noqa: E402


def text(raw):
    return bytes(raw).split(b"\x00")[0].decode(errors="replace")


def main():
    reader = R3EMapping()
    if not reader.open():
        print(f"not running: {reader.reason}")
        return 1
    reader.update()
    data = reader.data
    print(f"region            $R3E, layout {data.versionMajor}.{data.versionMinor}, "
          f"{ctypes.sizeof(data)} bytes (reader expects 43996)")
    print(f"track             {text(data.trackName)!r} / {text(data.layoutName)!r}")
    print(f"track length      {data.layoutLength:.1f} m   session type {data.sessionType} "
          f"phase {data.sessionPhase}")
    print(f"player            {text(data.playerName)!r} {text(data.vehicleInfo.name)!r} "
          f"(car #{data.vehicleInfo.carNumber})")
    print(f"state             menus {data.gameInMenus} paused {data.gamePaused} "
          f"replay {data.gameInReplay} control {data.controlType} "
          f"pitlane {data.inPitlane}")
    print(f"gear / speed      {data.gear} / {data.carSpeed * 3.6:.1f} km/h   "
          f"rps {data.engineRps:.0f}")
    print(f"lap               {data.completedLaps} completed, "
          f"distance {data.lapDistance:.1f} m, sector {data.trackSector}")
    print(f"lap times         previous {data.lapTimePreviousSelf:.3f}  "
          f"current {data.lapTimeCurrentSelf:.3f}  best {data.lapTimeBestSelf:.3f}")
    print(f"fuel              {data.fuelLeft:.2f} / {data.fuelCapacity:.2f} L  "
          f"per lap {data.fuelPerLap:.3f}")
    print(f"virtual energy    {data.virtualEnergyLeft:.2f} / "
          f"{data.virtualEnergyCapacity:.2f} MJ (batterySoC {data.batterySoC:.1f}%)")
    print(f"inputs            throttle {data.throttle:.2f} brake {data.brake:.2f} "
          f"steer {data.steerInputRaw:.2f} clutch {data.clutch:.2f}")
    print(f"tyres             wear FL {data.tireWear.frontLeft:.3f} "
          f"pressure FL {data.tirePressure.frontLeft:.1f} kPa "
          f"temp FL {data.tireTemp.frontLeft.currentTemp.left:.1f} C")
    print(f"opponents         {data.numCars} cars, driverDataSize "
          f"{data.driverDataSize}, allDriversOffset {data.allDriversOffset}")
    for index, driver in enumerate(reader.drivers()[:5]):
        print(f"  [{index}] {text(driver.driverInfo.name):<20} "
              f"place {driver.place} laps {driver.completedLaps} "
              f"speed {driver.carSpeed * 3.6:6.1f} km/h pitlane {driver.inPitlane}")
    reader.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
