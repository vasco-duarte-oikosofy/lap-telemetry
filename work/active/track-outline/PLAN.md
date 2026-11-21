# Mission: Track Outline — All LMU Tracks

**Spec:** [`docs/TRACK_OUTLINE_COVERAGE.md`](../../docs/TRACK_OUTLINE_COVERAGE.md) and [`docs/specs/MULTI_TRACK_TUMFTM_OUTLINE_PIPELINE.md`](../../docs/specs/MULTI_TRACK_TUMFTM_OUTLINE_PIPELINE.md)

**Goal:** Every LMU track that has session data must have an outline JSON in `product/data/track-outlines/` and a corresponding ES module wired into the manifest. Tracks with TUMFTM data get real outlines (varying widths, apex-ready). Tracks without TUMFTM data get clean trajectory outlines (constant-width shells around the driving line).

**Feature tests (current slice):** `bash scripts/test-summary.sh --feature track-outline --pw`

**Data source policy:** TUMFTM when available, otherwise `source: clean trajectory`. No bacinger/f1-circuits data — their centerlines are in WGS84 lon/lat and lack width data, making them no better than trajectory outlines after alignment.

---

## Vertical slices

Each track is **two slices**: (1) ingest + generate the outline data + ES module, (2) visual QA — load the outline in the app and verify it renders correctly at the right scale and position on the map.

Tracks are ordered by data quality: TUMFTM first (real widths), then trajectory-only.

| Slice | Track | Data source | Type | Status |
|---|---|---|---|---|
| `01-spa` | Circuit de Spa-Francorchamps | TUMFTM `Spa.csv` | Real | ✅ Done |
| `02-spa-endurance` | Spa Endurance Layout (62-car) | Same Spa outline (alias) | Real (alias) | ✅ Done |
| `03-bahrain-gp` | Bahrain International Circuit (GP) | TUMFTM `Sakhir.csv` | Real | ✅ Done |
| `04-barcelona` | Circuit de Barcelona-Catalunya | Trajectory | Clean trajectory | ✅ Done |
| `05-monza` | Monza (with chicanes) | TUMFTM `Monza.csv` | Real | ✅ Done |
| `06-interlagos` | Autódromo José Carlos Pace | TUMFTM `SaoPaulo.csv` | Real | ✅ Done |
| `07-cota-gp` | Circuit of the Americas (GP) | Trajectory (no TUMFTM CSV in repo) | Clean trajectory | ✅ Done earlier — `circuit-of-the-americas.json` (median of 2 laps) is wired in the manifest; PLAN row was stale |
| `08-imola` | Autodromo Enzo e Dino Ferrari | No TUMFTM | Clean trajectory | ✅ Done (trajectory) |
| `09-fuji` | Fuji International Speedway | No TUMFTM | Clean trajectory | ✅ Done |
| `10-bahrain-endurance` | Bahrain International Endurance Circuit | No TUMFTM | Clean trajectory | 🔲 Not started |
| `11-bahrain-outer` | Bahrain International Outer Circuit | No TUMFTM | Clean trajectory | ✅ Done (`cbead00`) |
| `12-bahrain-paddock` | Bahrain International Paddock Circuit | No TUMFTM | Clean trajectory | 🔲 Not started |
| `13-monza-curva-grande` | Monza Curva Grande Layout | No TUMFTM | Clean trajectory | ✅ Done (`b9d057a`; ref+model in `bf3b0ac`) |
| `14-cota-national` | COTA National | No TUMFTM | Clean trajectory | 🔲 Not started |
| `15-le-mans` | Circuit de la Sarthe | No TUMFTM | Clean trajectory | ✅ Done earlier — `circuit-de-la-sarthe.json` is wired; PLAN row was stale |
| `16-le-mans-no-chicanes` | Circuit de la Sarthe Mulsanne No Chicanes | No TUMFTM | Clean trajectory | 🔲 Not started |
| `17-algarve` | Algarve International Circuit (Portimão) | No TUMFTM | Clean trajectory | ✅ `3d42f09` — 500-pt centreline from the committed 1:40.706 P3 reference, ±5 m shell, `lap_length_m` 4633.1; cross-checked against the 1:46.279 LMP2 reference (p95 5.5 m); no turn anchors (models are un-curated) |
| `18-algarve-elms` | Algarve International Circuit ELMS | Verify alias of Algarve base | ? | 🔲 Not started |
| `19-lusail` | Lusail International Circuit | No TUMFTM | Clean trajectory | ✅ Done earlier — `lusail-international-circuit.json` is wired; PLAN row was stale |
| `20-lusail-short` | Lusail International Circuit Short | No TUMFTM | Clean trajectory | 🔲 Not started |
| `21-sebring` | Sebring International Raceway | No TUMFTM | Clean trajectory | ✅ Done earlier — `sebring-international-raceway.json` is wired; PLAN row was stale |
| `22-sebring-school` | Sebring School Circuit | No TUMFTM | Clean trajectory | 🔲 Not started |
| `23-paul-ricard` | Circuit Paul Ricard (ELMS) | No TUMFTM | Clean trajectory | 🔲 Not started |
| `24-paul-ricard-1a` | Paul Ricard 1A / Ginetta P3 | Latest race trajectory | New ref + official/flat corners + distinct layout | ✅ `3ef2ef9`; TinyPedal `e4b9ae06` (automated render + widget QA passed; user live confirmation pending) |
| `25-paul-ricard-1av2` | Paul Ricard 1av2 | No TUMFTM | Clean trajectory | 🔲 Not started |
| `26-paul-ricard-1av2-short` | Paul Ricard 1av2-short | No TUMFTM | Clean trajectory | 🔲 Not started |
| `27-paul-ricard-3a` | Paul Ricard 3a | No TUMFTM | Clean trajectory | 🔲 Not started |
| `28-silverstone-elms` | Silverstone (ELMS Pack 1) | TUMFTM `Silverstone.csv` | Real | 🔲 Not started |
| `29-silverstone-national` | Silverstone National | No TUMFTM | Clean trajectory | ✅ Done as a full combo onboarding — see slice 51 |
| `30-silverstone-international` | Silverstone International | No TUMFTM | Clean trajectory | ✅ Done (`264cf14`) |
| `31-silverstone-gp-wec` | Silverstone GP (WEC) | No TUMFTM (verify vs base) | ? | 🔲 Not started |
| `32-fuji-classic` | Fuji Classic Layout (No Chicane) | No TUMFTM | Clean trajectory | 🔲 Not started |
| `33-imola-elms` | Imola ELMS | Verify alias of Imola base | ? | 🔲 Not started |
| `34-daytona` | Daytona International Speedway Road Course | No TUMFTM | Clean trajectory + coaching + ref | ✅ Done (this slice) |
| `35-laguna-seca` | WeatherTech Raceway Laguna Seca | No TUMFTM | Clean trajectory + coaching + ref | ✅ Done (this slice) |
| `36-road-atlanta` | Michelin Raceway Road Atlanta | No TUMFTM | Clean trajectory + coaching + ref | ✅ Done (`0494e0c`; ref+model refreshed to race 1:16.304 in `56932a6`, then to P3 race 1:15.815 in `8de8c23`) |
| `37-monza-curva-grande-f296` | Monza Curva Grande / Ferrari 296 GT3 (new car, existing track) | No TUMFTM | Ref 1:39.398 + model seeded from the curated Ginetta model (names + flat markers preserved) | ✅ Done (this slice) |
| `38-long-beach-f499p` | Grand Prix of Long Beach / Ferrari 499P | No TUMFTM | Reference 1:15.889 + 11 official turns + trajectory outline; full flat T3/T7 geometry retained | ✅ `90c6e6e` (automated file:// render verified; live by-eye approval pending) |
| `39-long-beach-tinypedal-turns` | Long Beach / TinyPedal turn labels | Existing curated turns | Track-only export, same-axis normalization, all 11 labels painted at 400/600px and 0/90° | ✅ `406aec9`; TinyPedal `2d8d5a65` (automated Qt QA passed; user live confirmation pending) |
| `40-long-beach-f499p-reference-refresh` | Long Beach / Ferrari 499P latest practice | Recovered canonical recording, lap 7 | Ref 1:15.889 → 1:14.871; seven corners refreshed, full flat/manual zones retained; map anchors synced | ✅ `a3a0f64`; TinyPedal `2e45c0eb` |
| `41-interlagos-p3-reference-refresh` | Interlagos / Ginetta P3 race | Unfinalized race recording, frozen closed shards, lap 10 | Ref 1:30.354 → 1:30.062; 5 corners refreshed, 10 preserved on signal evidence; outline anchors re-baked | ✅ `fe29da7`; encoding fix `3050f77` |
| `42-road-atlanta-p3-reference-refresh` | Road Atlanta / P3 (DKR LMP3) race | Unfinalized race recording, frozen closed shards, lap 17 | Ref 1:16.304 → 1:15.815; 7 corners refreshed (≤35 m), 6 preserved (5 flat + compound Turn 3); outline anchors re-baked, curated map labels kept | ✅ `8de8c23` |
| `43-imola-f296` | Imola / Ferrari 296 GT3 (new car, existing track) | Today's practice, lap 5 | Ref 1:46.173 + model seeded from the curated Ginetta model (11 official names kept); 8 corners refreshed (≤26 m), 3 compound second halves preserved; outline already current, unchanged | ✅ `24eb9a6` |
| `44-imola-f296-faster` | Imola / Ferrari 296 GT3 faster practice | Second practice same day, lap 6 | Ref 1:46.173 → 1:45.534; 7 corners refreshed (≤14 m apex), Tamburello preserved (exit boundary is throttle modulation, 74 m spread across laps), 3 compound second halves kept; outline byte-identical | ✅ `78c0ede` |
| `45-fuji-tinypedal-turns` | Fuji Speedway (base) / TinyPedal labels | Existing curated model, no baked turns | 11 official turns baked into the legacy-named `fuji-speedway_outline.json` (+`lap_length_m` from the model); `Fuji Speedway.turns.json` shipped to TinyPedal, `--check` clean; baker now resolves `<slug>_outline.json` | ✅ `78c0ede` |
| `46-fuji-p3-quali-reference` | Fuji / Ginetta P3 quali + race check | 14:18 quali lap 2 (1:36.544) | **No change**: 20 ms faster but same 9 events, 2 manual corners (13th, Netz), bug 29 would corrupt Netz (+136 m), 100R apex spans 135 m across clean laps; reference stays 1:36.564 | ✅ `78c0ede` |
| `47-bug29-nearest-first-matching` | Bug 29 / greedy corner matching | Fuji Netz/Netz Hairpin (third occurrence) | `match_corners()` now claims globally nearest-first (ties keep the earlier corner); +2 regression tests (27/31 -> 31/31); 8 corrected ownerships across 5 real laps (Fuji, Interlagos, Long Beach), no data change | ✅ `776519f`; live-validated `7ffa144` |
| `48-fuji-p3-quali-refresh` | Fuji / Ginetta P3 quali lap (bug 29 live validation) | 14:18 quali lap 2, 1:36.544 | Ref 1:36.564 → 1:36.544; 9 corners refreshed, **Netz kept 3284/3310/3310 while Netz Hairpin took its own event** (old matcher moved Netz +129 m); outline + TinyPedal labels re-derived | ✅ `7ffa144` |
| `49-imola-f296-quali-race` | Imola / Ferrari 296 GT3, 2026-11-09 quali + race | Race lap 14, 1:45.099 (quali best 1:45.186) | Ref 1:45.534 → 1:45.099; 7 corners refreshed (≤20 m), Tamburello preserved (exit 704–780 m across 21 laps) + 3 compound second halves kept; outline byte-identical | ✅ `78c0ede` |
| `50-paul-ricard-elms` | Paul Ricard - ELMS / Ferrari 296 GT3 (new layout + new car) | 2026-11-10 practice, lap 8 | Ref 2:07.601 + new 16-zone coaching model (official names, Chicane Nord pair, two flat bends) + trajectory outline + TinyPedal labels; the recorded ELMS map started 165 m past the timing line and was re-started with the new alignment guard | ✅ `868dac4`+`f5780d7` |
| `51-silverstone-national-p3` | Silverstone National Circuit / Ginetta P3 (new combo, full treatment) | 2026-11-11 practice: 17:22 → 17:32 → 18:54 stints | Ref 0:50.859 → 0:50.446 → **0:50.392** (practice lap 16 of the 18:54 stint) + 6-zone coaching model (official National names, Maggots/Becketts flick, two flat bends) + trajectory outline + TinyPedal labels; each refresh ran the guarded updater with Copse/Maggots/Woodcote preserved | ✅ In this slice |
| `52-silverstone-national-f296` | Silverstone National Circuit / Ferrari 296 GT3 (new car, existing track) | 2026-11-14 quali lap 8, 0:54.295 (race best 0:54.696) | New reference 0:54.295 + 6-zone model seeded from the curated P3 model; Copse/Becketts/Brooklands/Luffield refreshed from this car's lap, Maggots + Woodcote (flat) preserved; outline deliberately **not** re-baked (baker still selects the P3 model) | ✅ `edc3930`+`9c19ee2`+`0915a70` |
| `53-silverstone-national-f296-debrief` | Silverstone National / Ferrari 296 GT3 — coach debrief, quali + race | 2026-11-14 quali (9 clean) and frozen race (31 clean) | Acceptance run of the slice-52 assets: both sessions resolve by (track, car); same three corners own the gap (race: Becketts 0.223 / Luffield 0.243 / Brooklands 0.199 s per lap; quali: Copse 0.216 / Luffield 0.216 / Becketts 0.184) and the two flat bends rank last in both. Two findings deferred: quali envelope < best lap clamps `time_available_s` to 0, and Copse's 4 m exit window backs its quali #1 on 3 laps | ✅ `98aefe9` |
| `54-paul-ricard-elms-f296-race` | Paul Ricard - ELMS / Ferrari 296 GT3 race, 2026-11-14 | Race lap 10, 2:06.440 (14 complete laps) | Ref 2:07.601 → **2:06.440**; 6 corners refreshed (Verrerie 1/2, Sainte-Baume, Chicane Nord 1/2, Signes), 10 preserved — three merged events (Hôtel+Camp, Beausset, Lac+Pont) were flagged by the 40 m guard and kept whole, both flat bends re-verified WOT, Bendor kept on label-legibility review; outline re-baked (6 anchors), static module + bundle rebuilt, TinyPedal labels re-exported | ✅ `e213c76` |
| [`55-silverstone-national-f296-quali-refresh`](55-silverstone-national-f296-quali-refresh/prompt.md) | Silverstone National / Ferrari 296 GT3, latest qualifying | 2026-11-15 09:52 qualifying, lap 10 | Ref 0:54.295 → **0:54.106**; four braked corners refreshed within 26 m, all six official names/IDs/sides and complete Maggots/Woodcote flat zones preserved; P3-backed map unchanged | ✅ `d0a5a8e` |
| [`56-barcelona-p3-race-refresh`](56-barcelona-p3-race-refresh/prompt.md) | Circuit de Barcelona / Ginetta P3 latest race | 2026-11-15 12:44 race, closed shards | Fastest valid complete lap scan and guarded reference/model refresh, retaining curated corner metadata — race lap 16 at 1:36.319 beat the 1:36.456 reference and refreshed only Renault, but slice 57's faster qualifying lap (1:36.040) superseded it before commit, so no net data change: this slice closes on its frozen-shard evidence, control-by-control geometry review and validator/CLI proof | ✅ (data landed in `672a12c`, slice closed in the docs commit)
| [`57-barcelona-p3-quali-refresh`](57-barcelona-p3-quali-refresh/prompt.md) | Circuit de Barcelona / Ginetta P3 qualifying | 2026-11-15 18:32 qualifying, lap 4 | Ref 1:36.319 on disk → **1:36.040**; incomplete 1:31.518 lap rejected; Renault refreshed, 11 reviewed zones and all curation preserved; validation now source/changed-reference only | ✅ `672a12c` |

**Feature tests (slice 38):** `bash scripts/test-summary.sh --feature long-beach-f499p`

**Feature tests (Paul Ricard 1A):** `bash scripts/test-summary.sh --feature track-outline`

**Feature tests (Silverstone National / Ginetta P3):** `bash scripts/test-summary.sh --feature track-outline`

**Completed:** Spa (base + endurance), Bahrain GP, Barcelona, Monza, Imola, Fuji International Speedway, Bahrain Outer, Daytona, Laguna Seca, Road Atlanta, Monza Curva Grande, Silverstone International, Silverstone National, Long Beach, Paul Ricard 1A, Paul Ricard ELMS, Algarve. Also confirmed already wired (stale rows corrected): COTA GP, Le Mans, Lusail, Sebring.
**In progress:** None. Prior live visual confirmations remain pending.
**Remaining:** rows with no dedicated outline file at all — Bahrain Endurance (10), Bahrain Paddock (12), COTA National (14), Le Mans no-chicanes (16), Algarve ELMS (18, alias to verify — see `17-algarve/handoff.md`), Lusail Short (20), Sebring School (22), Paul Ricard base (23) and 1A-V2 (25). Rows 28 and 31 both point at `silverstone-grand-prix-circuit---elms`, row 32 at `fuji-speedway-classic`, row 33 at `autodromo-enzo-e-dino-ferrari` — verify the LMU track string from a real session before closing them. Every row above needs a session that is not on this workstation.

### Barcelona note

TUMFTM `Catalunya.csv` is the old F1 layout (pre-2007 chicane). LMU uses the MotoGP/chicane layout. Visual QA confirmed the mismatch — Barcelona uses a trajectory outline instead.

---

## Per-track slice template

### Slice N-a: Ingest pipeline for `<track-name>`

**Outcome.** `<slug>.json` exists in `product/data/track-outlines/`, and a generated ES module `static<Name>OutlineData.js` is imported and wired into `trackOutlineManifest.js`.

**Steps (TUMFTM tracks):**
1. Add the track entry to `TRACKS` in `dev/scripts/prepare_all_outlines.js`.
2. Run `node dev/scripts/prepare_all_outlines.js` to auto-align, or use `dev/scripts/auto_align_outline.js` manually.
3. Visual-check the output in `tools/manual_outline_align.html`. Adjust alignment if needed.
4. Run `node dev/scripts/generate_outline_module.js product/data/track-outlines/<slug>.json` to create the ES module.
5. Import the new module in `product/web/js/trackOutlineManifest.js` and add slug entries to the `OUTLINES` map.
6. **Run `npm run build`** — `dist/compare.html` is a pre-built bundle and will NOT show the new outline until rebuilt.
7. Run `bash scripts/test-summary.sh` — must pass.

**Steps (trajectory tracks):**
1. Generate a trajectory outline from session data (single fast lap or median of fastest laps).
2. Write the outline JSON with `source: "clean trajectory"` and constant-width boundaries.
3. Run `node dev/scripts/generate_outline_module.js` to create the ES module.
4. Import and wire into `trackOutlineManifest.js`.
5. **Run `npm run build`** — `dist/compare.html` will not reflect the change until rebuilt.
6. Run `bash scripts/test-summary.sh` — must pass.

### Slice N-b: Map render + scale QA for `<track-name>`

**Outcome.** Loading a session for the track in the browser renders the outline correctly on the map canvas — boundaries visible, correctly positioned, correct scale, no visual glitches.

**Steps:**
1. Launch `dist/compare.html` and load a session for the track.
2. Verify the outline appears behind the trajectory on the map canvas.
3. Check boundary alignment at known reference points (start/finish, major corners).
4. Verify the outline doesn't shift if the window is resized.
5. If TUMFTM-aligned, verify that left/right boundary widths vary (not constant).
6. If trajectory, verify the constant-width shell is visible but clearly synthetic.
7. Fix any rendering issues found.
8. Run `bash scripts/test-summary.sh` — must pass.
9. Run `npm run build` — must succeed.

---

## Track details

Canonical track list source: Le Mans Ultimate full track + layout catalogue.
Each layout needs its own outline unless it's a confirmed alias (same physical track, same coordinate system).

---

### ✅ Completed outlines

#### Spa-Francorchamps ✅ Done
- **Layouts:** Spa-Francorchamps (base), Spa Endurance Layout (62-car support)
- **TUMFTM CSV:** `Spa.csv` → real outline with varying widths
- **Endurance is an alias** — same coordinate system, same outline, different name
- **Manifest entries:** `circuit-de-spa-francorchamps`, `circuit-de-spa-francorchamps-endurance`, `spa-francorchamps`

#### Bahrain International Circuit ✅ Done (GP layout only)
- **Layout done:** Bahrain International Circuit (GP layout)
- **TUMFTM CSV:** `Sakhir.csv` → real outline with varying widths
- **Manifest entries:** `bahrain-international-circuit`, `bahrain`
- **Remaining layouts** (separate outlines needed):
  - Bahrain International Endurance Circuit 🔲
  - Bahrain International Outer Circuit ✅ (`cbead00`)
  - Bahrain International Paddock Circuit 🔲

#### Circuit de Barcelona-Catalunya ✅ Done (trajectory)
- **No TUMFTM data.** TUMFTM `Catalunya.csv` is the old F1 layout (no chicane), which doesn't match the LMU MotoGP/chicane layout. Source: clean trajectory.
- **Session data:** `circuit-de-barcelona` (multiple sessions exist)
- **Outline:** `circuit-de-barcelona.json` — median trajectory from 2 exported laps, 500-point centerline, ±5m constant-width boundaries.
- **Manifest entries:** `circuit-de-barcelona`, `barcelona-catalunya`, `catalunya`
- **ES module:** `staticCircuitBarcelonaOutlineData.js`

#### Autodromo Enzo e Dino Ferrari (Imola) ✅ Done (trajectory)
- **No TUMFTM data.** Source: clean trajectory
- **Session data:** `autodromo-enzo-e-dino-ferrari` (5 sessions exist)
- **Outline:** `autodromo-enzo-e-dino-ferrari.json` — median trajectory from 2 copies of lap 11 (101.42s), 500-point centerline, ±5m constant-width boundaries
- **Manifest entries:** `autodromo-enzo-e-dino-ferrari`, `imola`
- **ES module:** `staticAutodromoDinoFerrariOutlineData.js`
- **Remaining layout** (separate outline needed):
  - Imola ELMS 🔲 (may be alias of base — verify with session data)

#### Fuji International Speedway ✅ Done (trajectory)
- **No TUMFTM data.** Source: clean trajectory (constant-width shell around the driving line).
- **Session data:** `fuji-speedway` (1 session exists)
- **Outline:** `fuji-speedway_outline.json` — single-lap trajectory outline (lap 7), constant 3m each side.
- **Manifest entries:** `fuji-speedway`, `fuji`
- **Remaining layout** (separate outline needed):
  - Fuji Classic Layout (No Chicane) 🔲

---

### 🔲 Remaining LMU tracks and layouts

#### Monza ✅ Done
- **Layouts needing outlines:**
  - Monza (base, with chicanes) — TUMFTM `Monza.csv` aligned and visual QA complete ✅
  - Monza Curva Grande Layout — ✅ trajectory outline done (`b9d057a`; no TUMFTM separate CSV — different layout, verified to track the TUMFTM centreline within 5m except at the missing Rettifilo chicane)
- **TUMFTM CSV:** `Monza.csv` → 1159 points with varying widths (5.7–5.9m)
- **ICP alignment:** scale=0.9994 rot=−0.07° tx=−308 ty=−458 mean error 4.37 sim-units (no flips needed)
- **Alignment artifacts:** `product/data/track-outlines/alignment-artifacts/autodromo-nazionale-monza/`
- **Outline:** `autodromo-nazionale-monza.json` — TUMFTM real boundaries (was previously trajectory-only ±5m)
- **ES module:** `staticAutodromoNazionaleMonzaOutlineData.js` (163 KB)
- **Manifest entries:** `autodromo-nazionale-monza`, `monza`
- **Session data:** Using exported lap from reference-lap parquet
- **Visual QA:** Done — boundaries verified around the sim trajectory at main straight, chicanes, and Parabolica

#### Autódromo José Carlos Pace (Interlagos) ✅ Done
- **Layouts:** base only
- **TUMFTM CSV:** `SaoPaulo.csv` (862 points)
- **Session data:** `session_20260606T064918Z_autdromo-jos-carlos-pace_lmu_practice` (22 laps)
- **Reference lap:** lap 19, 1:31.770, `autdromo-jos-carlos-pace_dkr-engineering-4-elms25_time_01.31.770.parquet`
- **Outline:** `autodromo-jose-carlos-pace.json` — TUMFTM real boundaries, manually aligned
- **ES module:** `staticAutodromoJoseCarlosPaceOutlineData.js` (121 KB)
- **Manifest entries:** `autdromo-jos-carlos-pace` (slugify result from sim track name), `interlagos`
- **Note:** Recorder strips accented chars from "Autódromo José Carlos Pace" → slug `autdromo-jos-carlos-pace`

#### Circuit of the Americas 🔲
- **Layouts needing outlines:**
  - Circuit of the Americas (GP) — TUMFTM `Austin.csv` available
  - COTA National — ❌ no TUMFTM separate CSV (different layout)
- **Session data:** Not yet available (2024 Pack 2 DLC)
- **Manifest entries:** `circuit-of-the-americas`, `cota`, ?

#### Autodromo Internazionale Enzo e Dino Ferrari (Imola) ✅ Done (trajectory)
- See completed section above

#### Circuit de la Sarthe (Le Mans) 🔲
- **Layouts:** base + Mulsanne No Chicanes
- **No TUMFTM data.** Source: clean trajectory
- **Session data:** Not yet available
- **Manifest entries:** `circuit-de-la-sarthe`, ?

#### Algarve International Circuit (Portimão) 🔲
- **Layouts:** base + ELMS (may be same physical layout — verify)
- **No TUMFTM data.** Source: clean trajectory
- **Session data:** Not yet available
- **Manifest entries:** `algarve-international-circuit`, `portimao`, ?

#### Lusail International Circuit 🔲
- **Layouts:** base + Short
- **No TUMFTM data.** Source: clean trajectory
- **Session data:** Not yet available (2024 Pack 5 DLC)
- **Manifest entries:** `lusail-international-circuit`, ?

#### Sebring 🔲
- **Layouts:** base + School Circuit
- **No TUMFTM data.** Source: clean trajectory
- **Session data:** Not yet available
- **Manifest entries:** `sebring`, ?

#### Circuit Paul Ricard 🔲
- **Layouts:** base (ELMS) + 1a + 1av2 + 1av2-short + 3a
- **No TUMFTM data.** Source: clean trajectory
- **Session data:** Not yet available (ELMS Pack 2 DLC)
- **Manifest entries:** `circuit-paul-ricard`, ?

#### Silverstone 🔲
- **Layouts:** base (ELMS Pack 1) + National + International + GP (WEC)
- **TUMFTM CSV:** `Silverstone.csv` (likely GP layout only)
- **Session data:** Not yet available
- **Manifest entries:** `silverstone`, ?

---

### 📋 Layout alias rules

Some LMU "extra layouts" share the same physical track geometry and can reuse the same outline as an alias:

| Layout | Alias of | Reason |
|--------|----------|--------|
| Spa Endurance Layout (62-car support) | Spa-Francorchamps | Same track, same coords, verified |
| Autodromo Enzo e Dino Ferrari ELMS | Imola base | Likely same layout — **verify with session data** |
| Algarve ELMS | Algarve base | Likely same layout — **verify with session data** |

Other "extra layouts" are **genuinely different track configurations** and need separate outlines:

| Layout | Why different |
|--------|-------------|
| Bahrain Endurance / Outer / Paddock | Shorter/different loop configurations |
| Monza Curva Grande Layout | No chicane on main straight — different outline |
| COTA National | Shorter layout — different outline |
| Fuji Classic Layout (No Chicane) | No chicane — different outline |
| Le Mans Mulsanne No Chicanes | No chicanes on Mulsanne straight — different outline |
| Lusail Short | Shorter layout — different outline |
| Sebring School Circuit | Shorter layout — different outline |
| Silverstone National / International / GP (WEC) | Different configurations |
| Paul Ricard 1a / 1av2 / 1av2-short / 3a | Different configurations |

---

## Out of scope

- **Barcelona layout mismatch** — TUMFTM `Catalunya.csv` is the wrong layout. If correct-layout TUMFTM-quality data is found in the future, Barcelona can be upgraded from trajectory to real outline.
- **Width estimation for trajectory-only tracks** — no per-corner width heuristics; constant width is acceptable.
| [`58-cota-tinypedal-turns`](58-cota-tinypedal-turns/prompt.md) | Circuit of the Americas / Ginetta P3 | Turn names + first baked map, then a reference refresh | COTA model curated (Big Red / Esses / Bobby Pin / Carousel / The Andretti, correct sides, ids t15 + t16-18 fixed, official numbers added), first `turns` block baked and packaged into TinyPedal; bake now honours a curated `number` so labels read T11 Bobby Pin, not T8. Then the race lap refreshed the reference 2:03.733 → **2:02.437** with `--preserve-geometry t4 t6 t9` (the esses brake once), names kept, outline turns and payload re-anchored | ✅ `8f6537b` (bake `fb0f6e6`); release `7279ee9`; TinyPedal `ac98256e`, `3c20d9a1` |
- **OSM centerline extraction** — not used. Trajectory outlines from driving data are simpler and equally useful when TUMFTM is unavailable.
- **bacinger/f1-circuits** — explicitly excluded. WGS84 lon/lat requires coordinate transform, and no width data means it's no better than a trajectory outline.
- **Apex proximity analysis** for trajectory outlines — by definition not possible (constant offset).
- **Non-LMU tracks** — only tracks that appear in Le Mans Ultimate are in scope.
- **DLC tracks not yet released** — will be added as they become available.
