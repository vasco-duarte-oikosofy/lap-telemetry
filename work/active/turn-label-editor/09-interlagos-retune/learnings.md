# Learnings — Interlagos re-tune

- A re-tune is the same slice shape as a first placement: the only difference is
  that the contract test's `SHIPPED` entry must point at the **new** artifact.
  Leaving it on the old slice makes the pinned preset and the pinned input
  disagree, and the test correctly fails.
- `display_orientation` in the file is the rotation. This re-tune asked for the
  same 0° as slice 07, so the packaged payload changed only `label_offset_m` —
  worth diffing before exporting to be sure a "rotation change" is not silently
  equal to the shipped one.
- 15 labels at 400 px still need two one-step stretches (t9, t14) after the
  re-tune; the driver's offsets are preserved, the planner only slides a label
  along its own direction when it would overlap.
