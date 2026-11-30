# Slice 02 — handoff

## What is on disk (tinypedal, branch `raceroom`, commit `2d2557ed`)

| File | Job | Lines |
|---|---|---|
| `adapter/r3e_connector.py` | `SimR3E(Connector)`: start/stop/reader/setup | 95 |
| `adapter/r3e_sync.py` | `FrameSync`: one frame per refresh (no new thread), `resets()` counter, `active`/`paused` | 175 |
| `adapter/r3e_reader.py` | `DataAdapter` + `State`, `Engine`, `Inputs` | 256 |
| `adapter/r3e_reader_lap.py` | `Lap`, `Session` (+ `SESSION_TYPE` map) | 251 |
| `adapter/r3e_reader_switch.py` | `Switch`, `Timing` | 174 |
| `adapter/r3e_reader_vehicle.py` | `Vehicle` (opponents) | 277 |
| `adapter/r3e_reader_tyre.py` | `Tyre`, `Wheel`, `Brake`, `ElectricMotor` | 250 |
| `tests/test_r3e_reader.py` | 90 assertions over a synthetic frame | 423 |

Upstream edits (declared, marked `# FORK(raceroom)`): `adapter/__init__.py`,
`constant.py`, `setting/default_api.py`, `api_control.py`.

## Real vs placeholder

- **Real**: State, Engine, Inputs, Lap, Session, Switch, Timing, Vehicle,
  `Brake.bias_front` / `Brake.temperature`, `ElectricMotor.battery_charge` /
  `torque`, `Wheel.offroad` / `third_spring_deflection`.
- **Zeros on purpose (slice 04)**: every other `Tyre`/`Wheel` channel.
- **Zeros permanently (R3E publishes nothing)**: weather, track/air temperature,
  wetness, grip, wind, time of day, brake wear, brake pressure, setup, downforce
  split, carcass temperature, wheel rotation, toe, suspension force, safety car,
  lift-and-coast, `damage_severity` map.

## Settings the user will see

```
api_name: "RaceRoom Racing Experience"      alias "R3E"      block "api_r3e"
{
  "access_mode": 0,
  "character_encoding": "UTF-8",
  "enable_active_state_override": false,
  "active_state": true,
  "enable_player_index_override": false,
  "player_index": -1,
  "enable_auto_detect": true            <- slice 03 reads this
}
```

## Behaviour worth knowing before the live run

- `active()` is ReHUD's rule: menus / ESC pause / no session / replay / not the
  player's controls → not active. Garage counts as active.
- `resets()` increments on session change, backwards lap count, or a backwards
  jump to the pits; **not** on crossing the line.
- `last_laptime()` is `lapTimePreviousSelf`; `current_laptime()` is
  `lapTimeCurrentSelf`. A delta widget that looks one lap stale is reading the
  right field, not a bug.
- `combo_name()` is `"<track> - <player car model>"` because R3E has no class
  string. `class_name()` is `""`, so `enable_auto_load_preset` (which keys on
  class) will not fire for RaceRoom yet.
- `virtual_energy()` is a fraction; `max_virtual_energy()` returns MJ.

## Known gap, not a bug

`Vehicle.class_name()` is empty, so the track-map file name will come from
`track_name()` only. Slice 05 decides whether `layoutName` belongs in that slug;
until then two layouts of one track share a map key.
