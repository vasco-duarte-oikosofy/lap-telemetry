#!/usr/bin/env python3
"""
Export the fastest complete lap of ONE (track, vehicle) combo as a
reference-lap parquet file.

Usage:
    python export_fastest_reference_laps.py <session.parquet | dir> [...]

Scope is explicit and SINGLE-combo (bug 22): all targets must resolve to the
same track and vehicle, otherwise the run aborts before writing anything.
Bulk export of all tracks is intentionally impossible — one run changes at
most one reference lap, and a mandatory post-export audit verifies that on
disk. An existing reference for the same (track, vehicle) is only replaced
when the new lap is faster by more than 1 ms; the superseded file is deleted
so duplicates never accumulate.

See dev/scripts/EXTRACT_AND_STORE_REFERENCE_LAP.md for the full workflow.

Output: product/data/reference-laps/<track-slug>_<vehicle-slug>_time_<mm>.<ss>.<xxx>.parquet
"""

import argparse
import json
import sys
import re
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).parents[2] / "product" / "python"))
from lap_telemetry.parquet_utils import authoritative_duration, build_segments

OUTPUT_DIR = Path("product/data/reference-laps")

# Historical floor: any "lap" shorter than this is a lag/bogus sample. Short
# circuits (Silverstone National is ~51 s in LMP3) sit below it, so the floor is
# an explicit CLI override (--min-lap-time-s) rather than a hard wall.
MIN_LAP_TIME_S = 60.0
MIN_LAP_POINTS = 100

TIME_SUFFIX_RE = re.compile(r"_time_(\d+)\.(\d+)\.(\d+)\.parquet$")
PART_SUFFIX_RE = re.compile(r"\.part(\d+)$")


def format_lap_time(seconds: float) -> str:
    minutes = int(seconds // 60)
    remaining = seconds - minutes * 60
    secs = int(remaining)
    millis = int(round((remaining - secs) * 1000))
    if millis == 1000:
        secs += 1
        millis = 0
    return f"{minutes:02d}.{secs:02d}.{millis:03d}"


def parse_lap_time_from_name(p: Path) -> float | None:
    m = TIME_SUFFIX_RE.search(p.name)
    if not m:
        return None
    mins, secs, millis = (int(g) for g in m.groups())
    return mins * 60 + secs + millis / 1000.0


def track_slug_from_path(p: Path) -> str:
    m = re.match(r"session_\d{8}T\d{6}Z_(.+?)_lmu(?:_\w+)?\.parquet", p.name)
    return m.group(1) if m else p.stem


def vehicle_slug(vehicle_name: str) -> str:
    s = vehicle_name.lower()
    s = re.sub(r"#", "", s)
    s = re.sub(r"[:/]", "-", s)
    s = re.sub(r"\s+", "-", s)
    s = re.sub(r"-+", "-", s)
    return s.strip("-")


def read_vehicle_name(session_parquet: Path) -> str:
    sidecar = session_parquet.with_suffix(".json")
    if sidecar.exists():
        return json.loads(sidecar.read_text(encoding="utf-8")).get("vehicle_name", "")
    return ""


def segment_covers_full_lap(table: pa.Table, seg_start: int, seg_end: int) -> bool:
    """True if the segment's lap_distance_m traces a complete lap.

    Rejects abandoned laps (driver ESC'd to garage mid-lap): those end at a
    negative garage distance while lap_time_s keeps ticking, so they can pass
    the wall-clock check. A real lap wraps to ~0 m at the line and ends at the
    segment's maximum distance (the line again). Note the first few frames of
    a segment can still carry the PREVIOUS lap's end distance — the lap
    counter increments before the ~5 Hz mLapDist anchor wraps — so the wrap
    is checked via the segment minimum, not the first frame.
    """
    if "lap_distance_m" not in table.schema.names:
        return True  # nothing to check against
    values = table.column("lap_distance_m").to_pylist()[seg_start:seg_end]
    numeric = [float(v) for v in values if isinstance(v, (int, float))]
    if len(numeric) < 2:
        return False
    last, low, peak = numeric[-1], min(numeric), max(numeric)
    if low < -50.0:            # garage/pit-lane teleport frames inside the lap
        return False
    if low > 100.0:            # never wrapped to the line
        return False
    if last < peak - 200.0:    # did not end at the line (distance rewound)
        return False
    return peak > 1000.0       # sanity: a lap is at least a kilometre


def segment_wall_clock_span(table: pa.Table, seg_start: int, seg_end: int) -> float | None:
    """Wall-clock span of a segment from session_time_s (None if unavailable)."""
    if "session_time_s" not in table.schema.names:
        return None
    values = table.column("session_time_s").to_pylist()[seg_start:seg_end]
    numeric = [float(v) for v in values if isinstance(v, (int, float))]
    if len(numeric) < 2:
        return None
    return numeric[-1] - numeric[0]


def find_complete_laps(
    table: pa.Table, min_lap_time_s: float = MIN_LAP_TIME_S
) -> list[tuple[int, float, int, int]]:
    """Return (lap_number, lap_time_s, seg_start, seg_end) for every complete lap.

    Uses authoritative_duration, which prefers the telemetry lap-start ET
difference between consecutive laps (the TinyPedal method) over the scorer's
mLastLapTime (which lags a lap on some tracks) and over max(lap_time_s)
(which undercounts the last partial sample).

    Bug 22 guards:
    - Each candidate is a contiguous SEGMENT, not a lap number — sessions
      recorded across sim restarts repeat lap numbers, and the same lap number
      can name two different laps.
    - The segment's wall-clock span must agree with the claimed lap time
      (rejects restart-truncated segments with bogus authoritative times).

    Filters out partial laps whose row count is below 95 % of the median.
    """
    if "lap_number" not in table.schema.names or "lap_time_s" not in table.schema.names:
        return []

    lap_numbers = table.column("lap_number").to_pylist()
    segments = build_segments(lap_numbers)

    candidates = []
    for i, (lap_num, seg_start, seg_end) in enumerate(segments):
        if lap_num is None or lap_num < 1:
            continue
        row_count = seg_end - seg_start
        if row_count < MIN_LAP_POINTS:
            continue
        next_seg = segments[i + 1] if i + 1 < len(segments) else None
        lap_time = authoritative_duration(
            table, seg_start, seg_end,
            next_seg[1] if next_seg else None,
            next_seg[2] if next_seg else None,
        )
        if lap_time <= min_lap_time_s:
            continue
        span = segment_wall_clock_span(table, seg_start, seg_end)
        if span is not None and abs(span - lap_time) > max(3.0, 0.05 * lap_time):
            continue
        if not segment_covers_full_lap(table, seg_start, seg_end):
            continue
        candidates.append((lap_num, lap_time, seg_start, seg_end))

    if not candidates:
        return []

    # Drop truncated laps: a shard gap keeps a plausible authoritative time but
    # ships far fewer samples. Normalise by rows-per-second, never by raw row
    # count — a genuinely FASTER lap legitimately has fewer rows (Barcelona
    # 2026-11-27: a clean 1:43.901 lap with 5179 rows lost to a 1:54 gravel lap
    # with 5685 rows because the row count was compared with the median).
    rates = sorted((end - start) / lap_time for _, lap_time, start, end in candidates)
    median_rate = rates[len(rates) // 2]

    return [
        c for c in candidates
        if (c[3] - c[2]) >= median_rate * c[1] * 0.95
    ]


def natural_key(path: Path) -> tuple[str, int]:
    """Sort key for recordings: shard numbers compare numerically.

    The recorder names shards ``.part0`` … ``.part53`` — unpadded — so a plain
    ``sorted()`` puts ``part10`` before ``part2``. Concatenating shards in that
    order interleaves the laps that straddle a shard boundary and fabricates lap
    times (the 2026-11-28 Laguna Seca practice "found" an 81.749 s lap where the
    real best complete lap was 83.889 s).
    """
    match = PART_SUFFIX_RE.search(path.stem)
    if match is None:
        return (path.stem, 0)
    return (PART_SUFFIX_RE.sub("", path.stem), int(match.group(1)))


def collect_session_files(targets: list[Path]) -> list[Path]:
    files: list[Path] = []
    for t in targets:
        if t.is_dir():
            files.extend(sorted(t.glob("session_*.parquet"), key=natural_key))
        elif t.is_file():
            files.append(t)
        else:
            print(f"  Skipping missing target: {t}")
    return files


def existing_refs(track_slug: str, vslug: str) -> list[tuple[Path, float]]:
    """Existing reference files for this (track, vehicle), with parsed times."""
    out = []
    for p in OUTPUT_DIR.glob(f"{track_slug}_{vslug}_time_*.parquet"):
        t = parse_lap_time_from_name(p)
        if t is not None:
            out.append((p, t))
    return out


def snapshot_output_dir() -> dict[str, tuple[int, float]]:
    """Name -> (size, mtime) for every reference parquet currently on disk."""
    return {
        p.name: (p.stat().st_size, p.stat().st_mtime)
        for p in OUTPUT_DIR.glob("*.parquet")
    }


def audit_single_lap_change(
    before: dict[str, tuple[int, float]],
    after: dict[str, tuple[int, float]],
    tslug: str,
    vslug: str,
) -> list[str]:
    """Mandatory post-export audit (bug 22): at most ONE reference lap may
    change per run — one new file for the target (track, vehicle), plus
    deletions of the references it superseded. Anything else is a violation."""
    prefix = f"{tslug}_{vslug}_time_"
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    modified = sorted(n for n in set(before) & set(after) if before[n] != after[n])

    violations = []
    if len(added) > 1:
        violations.append(f"more than one reference written: {added}")
    for name in added + removed + modified:
        if not name.startswith(prefix):
            violations.append(
                f"file outside target (track, vehicle) changed: {name} "
                f"(expected only {prefix}*)"
            )
    if modified:
        violations.append(
            f"existing reference overwritten in place: {modified} "
            "(references must only ever be added or superseded, never rewritten)"
        )
    return violations


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Export the fastest complete lap of ONE (track, vehicle) combo as a "
            "reference-lap parquet into product/data/reference-laps/. "
            "The targets must all belong to the same track and vehicle; the run "
            "aborts before writing anything if they don't. Bulk export of all "
            "tracks is intentionally impossible (bug 22): one run = at most one "
            "reference lap changed, verified by a mandatory post-export audit."
        ),
        epilog=(
            "examples:\n"
            "  # export from one session file (the normal case)\n"
            "  python dev/scripts/export_fastest_reference_laps.py \\\n"
            "      sessions/session_20260606T064918Z_autdromo-jos-carlos-pace_lmu_practice.parquet\n"
            "\n"
            "  # consider several sessions of the SAME track+vehicle at once\n"
            "  python dev/scripts/export_fastest_reference_laps.py \\\n"
            "      sessions/session_*_fuji-speedway_lmu*.parquet\n"
            "\n"
            "  # short circuit: lower the 60 s bogus-lap floor explicitly\n"
            "  python dev/scripts/export_fastest_reference_laps.py --min-lap-time-s 30 \\\n"
            "      sessions/session_20261111T172218Z_silverstone-national-circuit_lmu_practice.parquet\n"
            "\n"
            "An existing reference for the same (track, vehicle) is kept unless the\n"
            "new lap is faster by more than 1 ms; when replaced, the superseded file\n"
            "is deleted so at most one reference per (track, vehicle) exists."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "targets", nargs="+", type=Path, metavar="SESSION",
        help=(
            "session parquet file(s) and/or directories containing them; all "
            "must resolve to a single (track, vehicle) combo"
        ),
    )
    parser.add_argument(
        "--min-lap-time-s", type=float, default=MIN_LAP_TIME_S,
        help=(
            "reject laps at or below this many seconds (default 60). Lower it ONLY "
            "for a short circuit whose real laps are shorter, e.g. Silverstone "
            "National (~51 s in LMP3): `--min-lap-time-s 30`."
        ),
    )
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not (args.min_lap_time_s > 0):
        parser.error("--min-lap-time-s must be positive")
    return args


def main():
    args = parse_args()
    session_files = collect_session_files(args.targets)
    if not session_files:
        print("No session files found.")
        sys.exit(1)

    # Group sessions by (track slug, vehicle slug)
    groups: dict[tuple[str, str], list[Path]] = {}
    for p in session_files:
        tslug = track_slug_from_path(p)
        vname = read_vehicle_name(p)
        vslug = vehicle_slug(vname) if vname else "unknown"
        groups.setdefault((tslug, vslug), []).append(p)

    # Hard scope guard (bug 22): exactly one (track, vehicle) combo per run.
    # We NEVER export all reference laps at the same time.
    if len(groups) != 1:
        combos = "\n".join(
            f"  {t} / {v}  ({len(ps)} sessions)" for (t, v), ps in sorted(groups.items())
        )
        parser.error(
            f"targets span {len(groups)} (track, vehicle) combos — a run may "
            f"only export ONE reference lap. Re-run once per combo:\n{combos}"
        )

    (tslug, vslug), paths = next(iter(groups.items()))
    print(f"Track: {tslug}  Vehicle: {vslug}  ({len(paths)} sessions)")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    before = snapshot_output_dir()

    best_time: float | None = None
    best_lap_num: int | None = None
    best_seg: tuple[int, int] | None = None
    best_table: pa.Table | None = None
    best_session: Path | None = None

    for p in paths:
        table = pq.read_table(p)
        for lap_num, lap_time, seg_start, seg_end in find_complete_laps(
            table, args.min_lap_time_s
        ):
            if best_time is None or lap_time < best_time:
                best_time = lap_time
                best_lap_num = lap_num
                best_seg = (seg_start, seg_end)
                best_table = table
                best_session = p

    if best_table is None:
        print("  No complete laps found - nothing exported.")
        sys.exit(1)

    # Only replace an existing reference when strictly faster (bug 22).
    # Filename times are ms-resolution, so require a >1 ms improvement —
    # float jitter must not count as "faster".
    existing = existing_refs(tslug, vslug)
    existing_best = min((t for _, t in existing), default=None)
    if existing_best is not None and best_time > existing_best - 0.001:
        print(
            f"  Fastest found {best_time:.3f}s is not faster than existing "
            f"reference {existing_best:.3f}s - keeping existing."
        )
        print("\nAUDIT: 0 reference laps changed.")
        return

    time_str = format_lap_time(best_time)
    out_path = OUTPUT_DIR / f"{tslug}_{vslug}_time_{time_str}.parquet"

    # Slice the exact segment — never filter by lap_number, which merges
    # repeated lap numbers across sim restarts (bug 22 / bug 19 pattern)
    seg_start, seg_end = best_seg
    lap_table = best_table.slice(seg_start, seg_end - seg_start)
    # Record the exact authoritative duration in the file's schema metadata so
    # single-segment consumers (coach lap_comparator, summary on a ref file)
    # don't have to fall back to the ~0.1 s-short max(lap_time_s).
    meta = dict(lap_table.schema.metadata or {})
    meta[b"authoritative_lap_time_s"] = f"{best_time:.3f}".encode()
    lap_table = lap_table.replace_schema_metadata(meta)
    pq.write_table(lap_table, out_path)

    print(f"  Fastest: lap {best_lap_num} in {best_session.name} -> {best_time:.3f}s")
    print(f"  Exported {lap_table.num_rows} rows -> {out_path}")
    for old_path, old_time in existing:
        if old_path == out_path:
            continue  # never delete the file just written
        old_path.unlink()
        print(f"  Removed superseded reference ({old_time:.3f}s): {old_path.name}")

    # Mandatory audit: verify on disk that only this one reference changed
    after = snapshot_output_dir()
    violations = audit_single_lap_change(before, after, tslug, vslug)
    if violations:
        print("\nAUDIT FAILED - more than one reference lap changed:")
        for v in violations:
            print(f"  - {v}")
        print("Inspect product/data/reference-laps and recover via git before committing.")
        sys.exit(1)

    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    print(f"\nAUDIT: 1 reference lap changed (added: {added}, superseded: {removed}). OK.")


if __name__ == "__main__":
    main()
