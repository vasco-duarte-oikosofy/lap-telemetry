#!/usr/bin/env python3
"""Run one whole coaching debrief, non-interactively, for a car/track combo.

Four steps, all of them existing code: resolve the recording and its curated
inputs (session_select.resolve), the deterministic report
(`debrief --report-only`), the conversation (answers on stdin), then a re-run
while a coach reply is degenerate.

That last step exists because a cloud reasoning model intermittently leaks its
working or truncates mid-sentence: `validate_reply` flags it as warnings in the
transcript, and the driver should not have to read it. A retry is cheap; a
hand-edited transcript is not. The conversation is replayed from the
accumulated `--answer` values, so every call is stateless: pass all answers, in
order.

Exit codes:
    0  CLEAN       — artifacts written, no broken reply
    2  ASK         — nothing matched, or several combos matched
    4  NO_INPUTS   — reference lap and/or coaching model missing
    5  DEGENERATE  — every attempt came back broken (artifacts still written)
    1  CLI failure — the debrief itself refused to run (see its own message)

Usage lives in the /coach-debrief SKILL.md: one call per driving turn, with the
answers accumulated.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

import session_select  # noqa: E402

CLEAN, CLI_FAILURE, DEGENERATE = 0, 1, 5
END_COMMANDS = ("/plan", "/quit")
# What makes a reply unreadable rather than merely imperfect: the validator
# flags many things, but only a broken reply is worth another model call.
# Grounding and length warnings are reported, never retried — a rounded lap
# time is a false positive, and 170 words of good coaching is not an outage.
BLOCKING = ("looks truncated", "degenerate output")


def repl_input(answers: list[str]) -> str:
    """What the REPL reads: the driver's answers in order, then a plan and exit."""
    return "\n".join([*answers, *END_COMMANDS]) + "\n"


def coach_turns(transcript: Path) -> list[dict]:
    """The coach's spoken replies; empty when no transcript was written.

    `/plan` also records a coach entry, but that is a command the driver typed:
    a plan block ending without a question is not a degenerate reply.
    """
    try:
        payload = json.loads(transcript.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    turns: list[dict] = []
    after_command = False
    for entry in payload.get("transcript", []):
        role = entry.get("role")
        if role == "driver":
            after_command = str(entry.get("text", "")).startswith("/")
        elif role == "coach" and not after_command:
            turns.append(entry)
    return turns


def reply_warnings(transcript: Path) -> list[str]:
    """Everything the validator disliked, one line per reply."""
    lines = []
    for entry in coach_turns(transcript):
        for warning in entry.get("warnings") or []:
            lines.append(warning)
    return lines


def blocking(warnings: list[str]) -> list[str]:
    """The warnings that mean the reply is broken, not just imperfect."""
    return [w for w in warnings if any(marker in w for marker in BLOCKING)]


def _cli_env(root: Path) -> dict:
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"          # em dashes and accented corner names
    extra = str(root / "product/python")
    if extra not in env.get("PYTHONPATH", ""):
        env["PYTHONPATH"] = f"{extra}{os.pathsep}{env.get('PYTHONPATH', '')}".rstrip(os.pathsep)
    return env


def _debrief(parquet: Path, env: dict, *, stdin: str | None = None,
             extra: list[str] | None = None) -> subprocess.CompletedProcess:
    command = [sys.executable, "-m", "lap_telemetry", "debrief", str(parquet),
               *(extra or [])]
    return subprocess.run(command, input=stdin, capture_output=True,
                          text=True, encoding="utf-8", env=env)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--track", help="circuit name or slug (any spelling)")
    parser.add_argument("--car", help="vehicle name, livery, brand or catalog slug")
    parser.add_argument("--within", type=session_select.parse_within, default=None,
                        help="only sessions started this recently, e.g. 90m, 2h, 1d")
    parser.add_argument("--session", type=Path, nargs="+", default=None,
                        help="explicit session file(s); skips discovery")
    parser.add_argument("--sessions-dir", type=Path, default=Path("sessions"))
    parser.add_argument("--answer", action="append", default=[],
                        help="the driver's reply, in order; repeat for later turns")
    parser.add_argument("--attempts", type=int, default=3,
                        help="conversation attempts before giving up on a clean reply")
    parser.add_argument("--no-llm", action="store_true",
                        help="deterministic template answers, no model call")
    parser.add_argument("--report-only", action="store_true",
                        help="write the report and stop; no conversation")
    parser.add_argument("--json", action="store_true", help="print the run as JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        selection = session_select.resolve(track=args.track, car=args.car,
                                         within=args.within, session_paths=args.session,
                                         sessions_dir=args.sessions_dir)
    except session_select.AskUser as exc:
        print(f"ASK: {exc}", file=sys.stderr)
        return session_select.ASK
    if selection.missing:
        print(f"NO_INPUTS: {selection.track_slug} / {selection.vehicle_slug} is "
              f"missing {', '.join(selection.missing)}. Create them with "
              f"docs/HOW_TO_CREATE_A_COACHING_MODEL.md (or /skill:update-coach).",
              file=sys.stderr)
        return session_select.NO_INPUTS

    from lap_telemetry.session_conversation import repl_filenames
    root = session_select.lookup.repo_root()
    env = _cli_env(root)
    session_dir = selection.parquet.parent
    plan_name, transcript_name = repl_filenames(selection.stem)
    report = session_dir / f"{selection.stem}_debrief.md"
    transcript, plan = session_dir / transcript_name, session_dir / plan_name

    written = _debrief(selection.parquet, env, extra=["--report-only"])
    if written.returncode != 0:
        print(written.stderr.strip() or written.stdout.strip(), file=sys.stderr)
        return CLI_FAILURE

    warnings: list[str] = []
    if not args.report_only:
        attempts = 1 if args.no_llm else max(1, args.attempts)
        for _attempt in range(attempts):
            run = _debrief(selection.parquet, env, stdin=repl_input(args.answer),
                           extra=["--no-llm"] if args.no_llm else [])
            if run.returncode != 0:
                print(run.stderr.strip() or run.stdout.strip(), file=sys.stderr)
                return CLI_FAILURE
            warnings = reply_warnings(transcript)
            if not blocking(warnings):
                break

    turns = coach_turns(transcript) if not args.report_only else []
    if args.json:
        print(json.dumps({
            "selection": selection.to_dict(),
            "report": str(report),
            "transcript": None if args.report_only else str(transcript),
            "plan": None if args.report_only else str(plan),
            "warnings": warnings,
            "blocking": blocking(warnings),
            "coach": [t["text"] for t in turns],
        }, indent=2, ensure_ascii=False))
    else:
        print(f"Session: {selection.parquet}")
        print(f"Report:  {report}")
        if not args.report_only:
            print(f"Plan:    {plan}")
        for entry in turns:
            print(f"\nCoach: {entry['text']}")
        if plan.is_file() and not args.report_only:
            print("\n" + plan.read_text(encoding="utf-8"))
    if blocking(warnings):
        print("\nWARNING: the coach's reply was broken on every attempt "
              f"({'; '.join(sorted(set(blocking(warnings))))}). The transcript on "
              f"disk is that reply — rerun, or use --no-llm for the template voice.",
              file=sys.stderr)
        return DEGENERATE
    return CLEAN


if __name__ == "__main__":
    sys.exit(main())
