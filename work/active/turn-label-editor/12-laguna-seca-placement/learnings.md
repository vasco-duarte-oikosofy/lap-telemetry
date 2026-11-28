# Learnings — slice 12 (Laguna Seca placement)

1. **The editor was never the missing piece.** Laguna Seca was already in
   `turn-label-editor.html`'s dropdown (20 tracks, generated from every outline
   with baked turns) — what was missing was the *preset*, i.e. the driver's
   placement. "Add track X to the editor" and "ship a placement for X" are
   different asks; check `window.TURN_LABEL_DATA.tracks` before editing anything.

2. **`PLACEMENT_ARTIFACTS` is global to the run, not per track.** Pointing it at
   this slice's `artifacts/widget/` writes review images for *every* reviewed track
   (barcelona, cota, fuji, interlagos, sebring, laguna). Delete the ones that
   belong to other slices, or the slice folder accumulates other people's QA.

3. **The sibling test derives the review-image filename from a hand-written map,
   defaulting to `barcelona`.** A new track without an entry there silently saves
   its QA image under another circuit's name — which is exactly how a wrong image
   later gets reviewed as "the" evidence. Add the slug mapping in the same edit
   that adds the track.

4. **`turn-label-presets.json` is CRLF and hand-formatted.** Round-tripping it
   through `json.dump` reformats all 10 presets into a giant diff. Insert the new
   block textually and keep every other byte; `git diff --stat` must show
   insertions only.

5. **Placement JSON key order is not authoritative, the outline is.** The supplied
   file lists `t1, andretti, t3 … t11` and matches the outline's `turns[].id` order
   exactly; had it not, the export aligns offsets by outline order, so a mismatch
   would silently shift every label by one corner. Verify set *and* order first.

6. **Rotation 0° still has to be proven.** The widget test asserts the packaged
   orientation is adopted *and* that a user orientation overrides it, because
   `display_orientation: 0` is indistinguishable from "no packaged rotation" unless
   you test both directions of the precedence rule.
