# Bug 39 — learnings

## The previous fix covered half a contract

`558bec7b` (bug 31) made the four CSV **loaders** total: an unreadable file
returns defaults. It read as "corrupt user file ≠ dead module thread", but the
invariant that matters is *the module thread never ends because of a user file*
— and the **writers** were still able to end it. Same files, same modules, same
consequence, opposite direction. When closing a "never raise out of a module"
class of bug, enumerate the module's file I/O, not just the function named in
the traceback.

## 0-byte and NUL-filled are the same event, different timing

Nov 26 produced NUL-filled files (size preserved, contents zeroed). Nov 29
produced 0-byte files (truncated at `open`, buffer never flushed). Both are
"unclean write", and the difference is only whether the flush failed before or
after the payload was handed to the OS. So "the files aren't NUL this time"
is not evidence that it is a different bug.

## The filesystem failing is visible from outside TinyPedal

The decisive evidence was not in the repo: at `17:57:28` LMU wrote a **0-byte**
Result XML and three 0-byte controller JSONs, 2 s after TinyPedal's 0-byte
`.consumption`/`.fuel`. Two independent processes failing to write small files
in the same instant means the filesystem refused writes (disk was at 92 %, a
353 MB replay landed in the same minute) — not a bug in either program. Check
the *sim's* artefact timestamps before blaming our own code.

## "The widget is not updating" can be a dead producer, not a dead widget

`lap_time_history.timerEvent` refreshes the history block only when
`minfo.history.consumptionDataVersion` changes; the current-lap row reads
`minfo` directly. So a dead `module_stint` thread looks like a half-alive widget.
The live test that separates the two cases: at a session reset *every* module
saves at once, so compare file mtimes — `module_sectors` wrote its `.sector` at
19:59:58 while `module_stint`/`module_fuel` wrote nothing. Same event, two dead
threads.

## Code cannot revive a thread

The overlay had been up since 14:21; the modules died at 17:57. Nothing on disk
changes that: the process has to be restarted. Always state this explicitly —
"fixed in code" and "fixed in the running app" are different facts, and the user
was still seeing the broken behaviour while looking at a green test suite.

## Test design: a blanket `except` must not pass

The regression test asserts both directions — four writers return normally on
an unwritable folder, *and* all four still write real content to a writable one.
Without the positive control, `except Exception: pass` would pass the test and
silently stop saving history forever.
