# Learnings — COTA placement

- A track needs baked turns before it can carry a placement: COTA had none until
  slice 58, and the editor only lists tracks whose outline has a `turns` block,
  so the driver could not have produced this file before the bake.
- The placement's label ids include `t16-18` — proof it was made after the
  re-bake and the id fix. Always diff the input ids against the current outline;
  a placement made against older ids would land on shifted anchors.
- Small vertical overlaps matter: T13 (93.2, −3.2 m) looks fine in the preview,
  but at 400 px its box clips T5 Esses by 8 × 2 px and the planner substitutes
  its own spot. The preview does not model the widget's collision fallback, only
  its geometry — check offset fidelity at both sizes, not just the picture.
