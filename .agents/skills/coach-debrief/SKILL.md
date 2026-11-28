---
name: coach-debrief
description: Run the whole-session coaching debrief for a car and track — deterministic report, coach conversation, and a next-stint plan with numbers — from a combo like "F296 at Paul Ricard" or "Ginetta, Silverstone, just now". Use when the driver asks for a debrief, a session review, "how was my stint", or names a recording by car/track/when and wants coaching out of it.
---

# /coach-debrief — one session, coached end to end

Turns "debrief the F296 at Paul Ricard" into: the deterministic report, the
coach's spoken opening, a back-and-forth about one thing at a time, and
`sessions/<stem>_plan.md` with two or three measurable targets for the next
stint.

Run every command from the repo root.

## What you are told

Only this, in any order:

- a **car** (`F296`, `296`, `Ginetta`, `Vista AF Corse #21`, `ferrari-296-gt3`)
- a **track** (`Paul Ricard`, `Barcelona`, `paul-ricard---elms`)
- optionally **when** — `just now`, `1h ago`, `yesterday` → `--within 30m` /
  `2h` / `1d`. Never do date arithmetic yourself.

Never ask for a file path, a lap number or a segment. The resolver finds it.

## Step 1 — resolve the recording (never skip this)

```bash
python .agents/skills/coach-debrief/scripts/find_session.py \
    --track "<track or omit>" --car "<car or omit>" [--within <window>]
```

Newest match wins, `.partN` shards are one recording, and both curated inputs
are checked before anything runs. **The exit code is the decision:**

| Exit | Meaning | What you do |
|---:|---|---|
| `0` | READY | Continue to step 2 |
| `2` | ASK — nothing matched, or the window spanned several combos | Ask the user. Never guess a combo |
| `4` | NO_INPUTS — no reference lap and/or no coaching model for that combo | **Stop.** Point at `docs/HOW_TO_CREATE_A_COACHING_MODEL.md` or `/skill:update-coach` |

Say which recording you are about to debrief — its type and start time (the
`Started:` line) — because practice, quali and race on the same combo all match
"F296 / Paul Ricard". If the user meant a different one, re-run step 1 with
`--json` to see every candidate, then pass that recording to step 2 with
`--session sessions/session_<stamp>_....parquet`.

## Step 2 — run the debrief

```bash
python .agents/skills/coach-debrief/scripts/run_debrief.py \
    --track "<track>" --car "<car>" [--within <window>] \
    [--session sessions/session_<stamp>_....parquet]
```

One command does four things: writes the deterministic report
(`<stem>_debrief.md`), runs the conversation, writes the transcript
(`<stem>_debrief.json`), and writes the plan (`<stem>_plan.md`). It retries a
reply that the validator calls broken (leaked reasoning, truncated mid-sentence)
up to `--attempts` times — that is a cloud-model habit, not something to fix in
code from here.

- `--report-only` — just the report, no model, no conversation.
- `--no-llm` — the deterministic template voice; always works, no network.
- Exit `5` — every attempt came back broken. Report that plainly and offer
  `--no-llm` (or a model change in `coach_config.toml`, for the user to decide).
  **Never** hand-edit the transcript, and never change coach code to get a nicer
  reply.

## Step 3 — report, then coach

Relay the result in this order:

1. the headline numbers — best lap, gap to the reference, mean gap, spread;
2. the top priorities, each with its number and its cause, straight from the
   report (never softened, never re-derived);
3. the coach's opening turn **verbatim**;
4. the coach's question — and then **stop and wait**. One question at a time is
   the whole point; do not answer for the driver and do not ask your own.

## Step 4 — continue the conversation

When the driver answers, replay the conversation with the answers so far:

```bash
python .agents/skills/coach-debrief/scripts/run_debrief.py \
    --track "<track>" --car "<car>" \
    --answer "<their first reply>" --answer "<their latest reply>"
```

Every call is stateless: pass **all** answers in order, oldest first. Show the
coach's reply verbatim, and its next question if it asked one. Two or three
exchanges is a debrief; ten is an interrogation.

## Step 5 — close with the plan

Each run writes the plan, so it is already on disk — read it back to the driver
as the closing: the targets, the number to hit, what they are doing today. If
they want a different session before committing to it, offer `/laps` and
`/corner <name>` via the interactive REPL (`python -m lap_telemetry debrief
<sessions/...parquet>`) rather than inventing detail here.

## Hard rules

- **Numbers come from the report or the transcript.** Never infer a corner, a
  delta or a speed from memory of another session.
- **One (track, car) per run**, newest recording unless the user says otherwise.
- **No writes outside `sessions/`.** The report, transcript and plan are
  gitignored; nothing here touches `product/data/`, so there is nothing to
  commit and no build to run.
- **Missing curated inputs is a stop**, not a reason to run the update
  pipeline from inside a debrief — that is `/skill:update-coach`.
- If the recording has fewer than five eligible laps, the CLI refuses with the
  per-lap reasons. Report them; the fix is a longer stint, not a looser gate.

## Bundled scripts

- `scripts/find_session.py` — CLI: discovery → newest match → combo + curated
  inputs, verdict as an exit code (`0` ready, `2` ask, `4` no inputs).
- `scripts/session_select.py` — the selection logic behind that CLI: which
  recording, which (track, car), which curated files. No argparse, no writes.
- `scripts/run_debrief.py` — CLI: report + conversation + plan, with the
  degenerate-reply retry; `repl_input` and `blocking` are the two testable rules.
- Reuses `session_lookup.py` from the sibling `/update-coach` skill for
  discovery, so both skills agree on what a session is.
- Test: `dev/scripts/test_debrief_skill_session.py` (+ `.js` wrapper).
