# Learnings — COTA turn names and TinyPedal map

- "update the turn names and map" for a track with no baked turns is three
  separate guarded steps: curate the model, bake the outline, export the
  payload. The bake refuses a model whose names are all placeholders, so naming
  comes first — it is the gate for the map, not a cosmetic afterthought.
- The bake numbered corners 1..n by position, so a track that only brakes at
  some turns showed `T8` next to Turn 11. The `number` field fixes that without
  touching any other track, because models without it bake identically.
- A model's ids are not a numbering system: COTA carried ids t16/t17 for what
  the lap's own steering trace shows as Turn 15 and the Turn 16-18 carousel.
  Cross-check every apex against the steering sign before trusting ids.
- `bake_outline_turns.py --all --check` reports 16 stale outlines on a clean
  tree (models renamed after the last bake). That noise is pre-existing; judge a
  slice by the `--check` of the track it touched.
- COTA is anticlockwise and the model had every apex side set to `right`
  (auto-generated default). Sides are track geometry, not car data — a
  never-curated model should be treated as wrong until each side is verified.
- An open recording lies twice: its shards produced a 2:00.189 "fastest" that
  became 2:02.437 once merged, and the shards carry no vehicle metadata, so the
  updater refuses with `sessions span vehicles ['']`. Check the sidecar's
  `in_progress` before running the gate.
- Preserving geometry is not free: a refreshed neighbour's zone can grow over
  the preserved one (Turn 7's entry moved 173 m earlier, into Turn 6). Report the
  resulting overlaps explicitly — the exit detector hides the problem, but entry
  detection reads each corner's own `s_start_m`.
