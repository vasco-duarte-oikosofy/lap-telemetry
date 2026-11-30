# Learnings — Fuji Speedway placement

- The preset key is the **outline file stem**, `fuji-speedway_outline`, not the
  track slug `fuji-speedway`: the exporter looks a preset up by
  `outline["_path"].stem`. The editor's export writes that same key into
  `track`, so the two agree. Fuji Speedway Classic is a different outline and
  must not share it.
- The editor's TinyPedal preview draws a supplied placement verbatim, without
  checking the widget square. A placement whose label pokes off the edge looks
  fine in the preview and is silently replaced by the widget's own rule. Check
  `label centre ± offset` against `area_size` before declaring a placement
  shipped — that is what caught Fuji's `13th Corner` and `Panasonic`.
- Reading `label_offset_m` fidelity needs the sim→widget Y flip (`-dy`), or the
  stretch ratio comes out negative and looks like a broken placement.
- The widget's text degrades by size ("T11 Panasonic" at 600 px, "T11" at
  400 px), so a placement's fit must be checked at every shipped size, not just
  the one it was drawn at.
