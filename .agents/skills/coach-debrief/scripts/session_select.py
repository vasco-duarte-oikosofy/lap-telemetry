"""Which recording does "F296 / Paul Ricard" mean, and can it be debriefed?

Discovery — shard grouping, sidecars, fuzzy track/car matching — already exists
for the `/update_coach` skill, so it is imported, not re-implemented: both
skills must agree on what a session is. What this module adds is the debrief's
own question: of the recordings that match, the **newest** one is the one the
driver just ran, and a debrief needs a curated reference lap and coaching model
for that exact (track, car).

Nothing here writes, drives the sim, or calls a model.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

_HERE = Path(__file__).resolve().parent
# session_lookup.py lives with the sibling /update_coach skill.
_LOOKUP_DIR = _HERE.parents[1] / "update-coach" / "scripts"
if not (_LOOKUP_DIR / "session_lookup.py").is_file():
    raise SystemExit(
        f"ERROR: {_LOOKUP_DIR / 'session_lookup.py'} is missing; the "
        f"/update-coach skill must sit next to /coach-debrief")
sys.path.insert(0, str(_LOOKUP_DIR))

import session_lookup as lookup  # noqa: E402

READY, ASK, NO_INPUTS = 0, 2, 4


class AskUser(Exception):
    """The description fits nothing, or fits more than one combo."""


@dataclass
class Selection:
    """One recording, its combo, and whether the debrief can run on it."""

    files: list[Path]
    stem: str
    started: datetime
    track_text: str
    vehicle_name: str
    session_type: str
    lap_count: int
    track_slug: str
    vehicle_slug: str
    catalog_slug: str | None
    reference: Path | None
    reference_s: float | None
    model: Path
    candidates: list[dict] = field(default_factory=list)

    @property
    def parquet(self) -> Path:
        """Any of the recording's files; the CLI groups the rest by stem."""
        return self.files[0]

    @property
    def missing(self) -> list[str]:
        gaps = []
        if self.reference is None:
            gaps.append("reference lap")
        if not self.model.is_file():
            gaps.append("coaching model")
        return gaps

    def to_dict(self) -> dict:
        return {
            "ready": not self.missing,
            "missing": self.missing,
            "session": str(self.parquet),
            "stem": self.stem,
            "started": self.started.isoformat(),
            "session_type": self.session_type,
            "lap_count": self.lap_count,
            "track_text": self.track_text,
            "vehicle_name": self.vehicle_name,
            "track": self.track_slug,
            "vehicle": self.vehicle_slug,
            "catalog_slug": self.catalog_slug,
            "reference": None if self.reference is None else str(self.reference),
            "reference_s": self.reference_s,
            "coaching_model": str(self.model),
            "candidates": [{"stem": c["stem"], "started": c["started"].isoformat()}
                           for c in self.candidates],
        }


def parse_within(text: str) -> timedelta:
    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([smhd])", text.strip().lower())
    if not match:
        raise ValueError(f"bad window {text!r}: use e.g. 90m, 2h, 1d")
    value, unit = float(match.group(1)), match.group(2)
    return timedelta(seconds=value * {"s": 1, "m": 60, "h": 3600, "d": 86400}[unit])


def discover(*, track: str | None = None, car: str | None = None,
             within: timedelta | None = None,
             session_paths: list[Path] | None = None,
             sessions_dir: Path = Path("sessions")) -> list[dict]:
    """Every recording matching the description, oldest first."""
    if session_paths:
        missing = [p for p in session_paths if not p.exists()]
        if missing:
            raise AskUser(f"session file(s) not found: {[p.name for p in missing]}")
        sessions = [lookup.explicit_recording(list(session_paths))]
    else:
        if not sessions_dir.is_dir():
            raise AskUser(f"no sessions directory at {sessions_dir}")
        sessions = [s for s in lookup.collect_sessions(sessions_dir)
                    if lookup.matches_query(s, track, car)]
    return sorted(lookup.within_window(sessions, within), key=lambda s: s["started"])


def resolve(*, track: str | None = None, car: str | None = None,
            within: timedelta | None = None,
            session_paths: list[Path] | None = None,
            sessions_dir: Path = Path("sessions"),
            refs_dir: Path | None = None) -> Selection:
    """The newest recording for one (track, car) combo, with its curated inputs."""
    if not (session_paths or track or car):
        raise AskUser("give --session, or --track and/or --car to find it")
    sessions = discover(track=track, car=car, within=within,
                        session_paths=session_paths, sessions_dir=sessions_dir)
    if not sessions:
        raise AskUser("nothing recorded matches that description — widen the "
                      "window (--within 2h / 1d) or check the track/car text")

    root = lookup.repo_root()
    guarded = lookup.load_guarded_export(root)
    combos = {(guarded.track_slug_from_path(Path(f"{s['stem']}.parquet")),
               guarded.vehicle_slug(s["vehicle_name"])) for s in sessions}
    if len(combos) > 1:
        listing = "; ".join(f"{s['started']:%Y-%m-%d %H:%M}Z {s['stem']}"
                            for s in sessions)
        raise AskUser(f"that window spans {len(combos)} combos ({sorted(combos)}): "
                      f"{listing}. Ask which one, then narrow with --track/--car.")
    track_slug, vehicle_slug = combos.pop()
    if not vehicle_slug:
        raise AskUser("no vehicle_name in the session sidecar; cannot tell the car")

    newest = sessions[-1]
    sidecar = lookup.read_sidecar(newest["files"][0].parent / f"{newest['stem']}.json")
    reference = lookup.current_reference(
        refs_dir or root / "product/data/reference-laps",
        track_slug, vehicle_slug, guarded)
    return Selection(
        files=newest["files"],
        stem=newest["stem"],
        started=newest["started"],
        track_text=newest["track_text"],
        vehicle_name=newest["vehicle_name"],
        session_type=str(sidecar.get("session_type_label") or "?"),
        lap_count=int(sidecar.get("lap_count") or 0),
        track_slug=track_slug,
        vehicle_slug=vehicle_slug,
        catalog_slug=lookup.canonical_car_slug(newest["vehicle_name"]),
        reference=None if reference is None else reference[0],
        reference_s=None if reference is None else round(reference[1], 3),
        model=root / f"product/data/track-coaching/{track_slug}_{vehicle_slug}.json",
        candidates=sessions,
    )
