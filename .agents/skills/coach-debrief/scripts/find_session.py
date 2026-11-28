#!/usr/bin/env python3
"""Resolve "the session I just ran" to the ONE recording a debrief can analyse.

The `/coach-debrief` skill is told a car and/or a track — sometimes "just now" —
and nothing else. Discovery, shard grouping and sidecars live in
`session_select.py`; this file is the command line and its verdict.

Nothing here writes, drives the sim, or calls a model.

Exit codes (the verdict is the exit code):
    0  READY      — one recording, and both curated inputs exist
    2  ASK        — nothing matched, or the window caught several combos
    4  NO_INPUTS  — one recording, but its reference lap and/or coaching model
                    is missing; create them first
                    (docs/HOW_TO_CREATE_A_COACHING_MODEL.md, or /skill:update-coach)

Usage:
    python find_session.py --car 296 --track "Paul Ricard"
    python find_session.py --car Ginetta --within 2h --json
    python find_session.py --session sessions/session_20261128T160923Z_*_race.parquet
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from session_select import ASK, NO_INPUTS, READY, AskUser  # noqa: E402
from session_select import parse_within, resolve  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sessions-dir", type=Path, default=Path("sessions"))
    parser.add_argument("--track", help="circuit name or slug (any spelling)")
    parser.add_argument("--car", help="vehicle name, livery, brand or catalog slug")
    parser.add_argument("--within", type=parse_within, default=None,
                        help="only sessions started this recently, e.g. 90m, 2h, 1d")
    parser.add_argument("--session", type=Path, nargs="+", default=None,
                        help="explicit session file(s); skips discovery")
    parser.add_argument("--refs-dir", type=Path, default=None,
                        help="reference-lap directory (default: product/data/reference-laps)")
    parser.add_argument("--json", action="store_true", help="print the selection as JSON")
    return parser


def report(selection) -> None:
    """The human summary: what was chosen, and what the debrief will use."""
    for candidate in selection.candidates:
        print(f"  candidate {candidate['started']:%Y-%m-%d %H:%M:%SZ}  "
              f"{candidate['stem']}")
    reference = ("none on disk" if selection.reference is None else
                 f"{selection.reference.name} @ {selection.reference_s:.3f}s")
    print(f"\nSession:  {selection.parquet}")
    print(f"Started:  {selection.started:%Y-%m-%d %H:%M:%SZ}  "
          f"({selection.session_type}, {selection.lap_count} laps)")
    print(f"Combo:    {selection.track_slug} / {selection.vehicle_slug}"
          f"  (catalog: {selection.catalog_slug or 'MISSING'})")
    print(f"Reference: {reference}")
    print(f"Model:    {selection.model.name} "
          f"({'exists' if selection.model.is_file() else 'MISSING'})")
    print("VERDICT: " + ("READY — debrief this recording" if not selection.missing
                         else f"NO_INPUTS — missing {', '.join(selection.missing)}"))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        selection = resolve(track=args.track, car=args.car, within=args.within,
                            session_paths=args.session, sessions_dir=args.sessions_dir,
                            refs_dir=args.refs_dir)
    except AskUser as exc:
        print(f"ASK: {exc}", file=sys.stderr)
        return ASK

    if args.json:
        print(json.dumps(selection.to_dict(), indent=2))
    else:
        report(selection)
    if not selection.missing:
        return READY
    print(f"NO_INPUTS: {selection.track_slug} / {selection.vehicle_slug} is "
          f"missing {', '.join(selection.missing)}. Create them with "
          f"docs/HOW_TO_CREATE_A_COACHING_MODEL.md (or /skill:update-coach), "
          f"then run the debrief.", file=sys.stderr)
    return NO_INPUTS


if __name__ == "__main__":
    sys.exit(main())
