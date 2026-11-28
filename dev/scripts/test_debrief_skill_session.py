"""`/coach-debrief` skill: pick the recording, then refuse to guess.

The skill is driven by a car and a track and nothing else, so the two ways it
can quietly go wrong are worth pinning:

1. **It debriefs the wrong session.** "F296 / Paul Ricard" matched 15
   recordings in practice, quali and race. Newest wins, `--within` is real, and
   `.partN` shards of one recording stay one session.
2. **It debriefs a combo with no curated inputs.** No reference lap and no
   coaching model means no debrief — the exit code must say so (4), not the
   traceback of whatever ran next.

Also pins the two rules `run_debrief.py` depends on: what the REPL is fed, and
which validator warnings are worth another model call.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / '.agents/skills/coach-debrief/scripts'
FIND = SKILL / 'find_session.py'
RUN = SKILL / 'run_debrief.py'
SHIPPED_TRACK = 'paul-ricard---elms'
SHIPPED_CAR = 'Vista AF Corse 2026 #21:LM'   # the combo product/data ships
passed = failed = 0


def ok(value, label):
    global passed, failed
    passed += bool(value)
    failed += not bool(value)
    print(f'[{"PASS" if value else "FAIL"}] {label}')


def env() -> dict:
    import os
    return {**os.environ, 'PYTHONUTF8': '1',
            'PYTHONPATH': f'{ROOT / "product/python"}'}


def session(directory: Path, stamp: str, slug: str, *, track: str, car: str,
            session_type: str = 'practice', shards: int = 1) -> list[Path]:
    """A recording on disk: empty parquet shard(s) plus the sidecar the skill reads."""
    stem = f'session_{stamp}_{slug}_lmu_{session_type}'
    started = datetime.strptime(stamp, '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
    files = []
    for part in range(shards):
        suffix = f'.part{part}' if shards > 1 else ''
        path = directory / f'{stem}{suffix}.parquet'
        path.write_bytes(b'')
        files.append(path)
    (directory / f'{stem}.json').write_text(json.dumps({
        'started_utc': started.strftime('%Y-%m-%dT%H:%M:%SZ'),
        'track': track,
        'vehicle_name': car,
        'session_type_label': session_type,
        'lap_count': 12,
    }), encoding='utf-8')
    return files


def run(script: Path, *args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(script), *args],
                          capture_output=True, text=True, encoding='utf-8', env=env())


def selection(script_output: str) -> dict:
    return json.loads(script_output)


# ── 1. discovery picks the newest recording, order-independent ───────────────
with tempfile.TemporaryDirectory() as tmp:
    sessions = Path(tmp) / 'sessions'
    sessions.mkdir()
    session(sessions, '20261101T090000Z', 'paul-ricard---elms', track='Paul Ricard - ELMS',
            car=SHIPPED_CAR, session_type='practice')
    session(sessions, '20261102T090000Z', 'paul-ricard---elms', track='Paul Ricard - ELMS',
            car=SHIPPED_CAR, session_type='quali')
    session(sessions, '20261103T090000Z', 'paul-ricard---elms', track='Paul Ricard - ELMS',
            car=SHIPPED_CAR, session_type='race')
    session(sessions, '20261104T090000Z', 'circuit-de-barcelona', track='Circuit de Barcelona',
            car=SHIPPED_CAR, session_type='practice')

    result = run(FIND, '--sessions-dir', str(sessions), '--car', '296',
                 '--track', 'Paul Ricard', '--json')
    ok(result.returncode == 0, 'shipped combo resolves READY (reference + model on disk)')
    chosen = selection(result.stdout)
    ok(chosen['stem'].endswith('_lmu_race'), 'the newest recording wins, not the first match')
    ok(chosen['session_type'] == 'race' and chosen['lap_count'] == 12,
       'session type and lap count come from the sidecar')
    ok(len(chosen['candidates']) == 3,
       'the other track is filtered out; practice/quali/race all reported')

    swapped = run(FIND, '--sessions-dir', str(sessions), '--track', '296',
                  '--car', 'Paul Ricard', '--json')
    ok(swapped.returncode == 2 and 'ASK' in swapped.stderr,
       'car and track swapped is not silently treated as two queries')

    # car text alone still resolves the same car through the catalog slug
    by_car = run(FIND, '--sessions-dir', str(sessions), '--car', 'Ferrari', '--json')
    ok(by_car.returncode == 2 and 'combos' in by_car.stderr,
       'a query matching two tracks is an ASK, never a guess')

# ── 2. the age window is real ───────────────────────────────────────────────
with tempfile.TemporaryDirectory() as tmp:
    sessions = Path(tmp) / 'sessions'
    sessions.mkdir()
    old = session(sessions, '20200101T090000Z', 'paul-ricard---elms',
                  track='Paul Ricard - ELMS', car=SHIPPED_CAR, session_type='race')
    fresh = session(sessions, '20261128T090000Z', 'paul-ricard---elms',
                    track='Paul Ricard - ELMS', car=SHIPPED_CAR, session_type='practice')
    result = run(FIND, '--sessions-dir', str(sessions), '--track', 'Paul Ricard',
                 '--car', '296', '--within', '1d', '--json')
    ok(result.returncode == 0 and selection(result.stdout)['stem'].endswith('_practice'),
       '--within 1d drops the stale race instead of picking it')

    explicit = run(FIND, '--session', str(old[0]), '--json')
    ok(explicit.returncode == 0 and selection(explicit.stdout)['stem'].endswith('_race'),
       'an explicitly named session skips discovery entirely')
    ok(len(fresh) == 1, 'one shard, one file')

# ── 3. shards of one recording are one session ──────────────────────────────
with tempfile.TemporaryDirectory() as tmp:
    sessions = Path(tmp) / 'sessions'
    sessions.mkdir()
    session(sessions, '20261105T090000Z', 'paul-ricard---elms', track='Paul Ricard - ELMS',
            car=SHIPPED_CAR, session_type='race', shards=3)
    result = run(FIND, '--sessions-dir', str(sessions), '--track', 'Paul Ricard',
                 '--car', '296', '--json')
    ok(result.returncode == 0, 'three shards of one recording are one ready combo')
    ok(len(selection(result.stdout)['candidates']) == 1,
       'three .partN files collapse to one candidate')
    ok(selection(result.stdout)['session'].endswith('.part0.parquet'),
       'the shard handed to the CLI is part of the recording')

# ── 4. no curated inputs is a stop with an actionable code ──────────────────
with tempfile.TemporaryDirectory() as tmp:
    sessions = Path(tmp) / 'sessions'
    sessions.mkdir()
    empty_refs = Path(tmp) / 'refs'
    empty_refs.mkdir()
    session(sessions, '20261106T090000Z', 'nowhere---gp', track='Nowhere GP',
            car='Vista AF Corse 2026 #21:LM', session_type='race')
    result = run(FIND, '--sessions-dir', str(sessions), '--refs-dir', str(empty_refs),
                 '--track', 'Nowhere', '--json')
    ok(result.returncode == 4, 'a combo with no reference lap exits 4 (NO_INPUTS)')
    ok('reference lap' in result.stderr and 'coaching model' in result.stderr,
       'NO_INPUTS names both missing inputs, not just the first')
    ok(selection(result.stdout)['ready'] is False,
       'the JSON says not-ready instead of pretending')

    # and the debrief runner refuses the same combo before touching a model
    refused = run(RUN, '--sessions-dir', str(sessions), '--track', 'Nowhere', '--no-llm')
    ok(refused.returncode == 4, 'run_debrief.py refuses a combo with no curated inputs')

# ── 5. the session that is not there ───────────────────────────────────────
with tempfile.TemporaryDirectory() as tmp:
    sessions = Path(tmp) / 'sessions'
    sessions.mkdir()
    result = run(FIND, '--sessions-dir', str(sessions), '--car', 'Ginetta')
    ok(result.returncode == 2, 'nothing recorded is an ASK (2), not an empty success')
    ok('ASK' in result.stderr, 'an empty library says what to widen')

# ── 6. the REPL is fed answers, then a plan, then exit ─────────────────────
sys.path.insert(0, str(SKILL))
import run_debrief  # noqa: E402

ok(run_debrief.repl_input([]) == '/plan\n/quit\n',
   'no answers still writes the plan')
ok(run_debrief.repl_input(['it steps out', 'from the apex'])
   == 'it steps out\nfrom the apex\n/plan\n/quit\n',
   'answers replay in order before the closing commands')

# ── 7. only a broken reply earns another model call ────────────────────────
ok(run_debrief.blocking(['reply looks truncated (no sentence ending)']) != [],
   'a truncated reply is retried')
ok(run_debrief.blocking(['reply contains word-by-word annotation (degenerate output)']) != [],
   'leaked reasoning is retried')
ok(run_debrief.blocking(['reply is 170 words (limit 160)']) == [],
   'too long is reported, not retried')
ok(run_debrief.blocking(['numbers not in the facts: 06.4']) == [],
   'a rounded lap time is a validator false positive, not a retry')
ok(run_debrief.blocking([]) == [], 'a clean reply is left alone')

print(f'\n{passed} passed, {failed} failed')
sys.exit(1 if failed else 0)
