"""Curate the NEW Long Beach/LMP3 (DKR) coaching model from the generator's output.

Same circuit as `create_long_beach_f499p_assets.py`, different car: the track
outline and its 499P-baked map anchors already exist, so this script curates
ONLY `track-coaching/grand-prix-of-long-beach_dkr-engineering-4-elms25.json` and
never rewrites the outline.

Official turn numbering (T1..T11) comes from https://www.gplb.com/circuit-map,
as in the 499P curation. The detector reports eight brake/lift events for this
lap; the two flat left bends (T3, T7) are taken at full throttle here, and the
final left/right complex is one merged event. Geometry decisions:

- T1, T2, T4, T5, T6, T8, T9 keep the detector's own zones (this reference).
- T3/T7 zone boundaries are the reviewed 499P ones — the LMP3 steering/yaw trace
  shows the same constant-radius left bends (steer -0.12 / -0.09, throttle 1.0).
- T10 apex is where THIS lap is slowest in the long left (2742 m, 86.8 kph):
  the 499P's 2690 m apex does not fit an LMP3 trace with a later, deeper minimum.
- T11 is the slow right hairpin onto Shoreline Drive (apex 2824 m, 36.4 kph).
- `apex_side` comes from the steering sign at each apex in this reference
  (negative = left, calibrated at T1 as in the 499P curation).
"""
import argparse
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRACK = 'grand-prix-of-long-beach'
CAR = 'dkr-engineering-4-elms25'
MODEL = ROOT / f'product/data/track-coaching/{TRACK}_{CAR}.json'
# Official T1..T11: negative steering = left, positive = right.
SIDES = ['left', 'right', 'left', 'right', 'right', 'left',
         'left', 'right', 'right', 'left', 'right']
# Full flat-turn geometry, reviewed on this reference's steering trace; never
# snapped to a neighbouring brake event.
FLAT_ZONES = {3: (940.0, 950.0, 990.0), 7: (1680.0, 1725.0, 1760.0)}
T10 = (2617.0, 2742.0, 2770.0)
T11_START = 2770.0
# Detector event -> official corner number, in apex order.
EVENT_ORDER = [1, 2, 4, 5, 6, 8, 9]


def curate(detected):
    if detected['track_id'] != TRACK or detected['reference_lap']['car_id'] != CAR:
        raise ValueError('Wrong track/car generator input')
    events = detected['corners']
    if len(events) != 8:
        raise ValueError(f'Expected 8 detected events, got {len(events)}; review before curating')
    model = copy.deepcopy(detected)
    by_number = {n: copy.deepcopy(c) for n, c in zip(EVENT_ORDER, events[:7])}
    for number, (start, apex, end) in FLAT_ZONES.items():
        by_number[number] = dict(s_start_m=start, apex_s_m=apex, s_end_m=end,
                                 target_throttle_pct=100)
    # The last event spanned the long left T10 and the right-hand T11 hairpin.
    by_number[10] = dict(s_start_m=T10[0], apex_s_m=T10[1], s_end_m=T10[2])
    by_number[11] = copy.deepcopy(events[7])
    by_number[11]['s_start_m'] = T11_START
    model['corners'] = []
    for number in range(1, 12):
        corner = by_number[number]
        corner.update(id=f't{number}', name=f'Turn {number}',
                      short_name=str(number) if number < 10 else {10: 'Ten', 11: 'Eleven'}[number],
                      apex_side=SIDES[number - 1], apex_side_source='manual')
        model['corners'].append(corner)
    model['reference_lap']['path'] = model['reference_lap']['path'].replace('\\', '/')
    model['straight_zones'] = [
        dict(id='after-hairpin', s_start_m=2900.0, s_end_m=3180.0),
        dict(id='shoreline', s_start_m=0.0, s_end_m=450.0),
        dict(id='seaside', s_start_m=2000.0, s_end_m=2320.0),
    ]
    return model


def write_new(path, data):
    text = json.dumps(data, indent=2, ensure_ascii=False) + '\n'
    if 'product/data/track-outlines' in str(path):
        raise ValueError('This combo never rewrites the shared track outline')
    if path.exists():
        if json.loads(path.read_text(encoding='utf-8')) != data:
            raise ValueError(f'Refusing to overwrite curated data: {path}')
        return
    if len(text.splitlines()) > 437:
        raise ValueError(f'Line ceiling exceeded: {path}')
    path.write_text(text, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--detected', required=True, type=Path,
                        help='generator JSON for this combo (before curation)')
    args = parser.parse_args()
    model = curate(json.loads(args.detected.read_text(encoding='utf-8')))
    write_new(MODEL, model)
    print(f'Curated ONLY {TRACK}/{CAR}: 11 official turns, flat T3/T7 geometry intact')


if __name__ == '__main__':
    main()
