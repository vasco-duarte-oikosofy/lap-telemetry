#!/usr/bin/env node
'use strict';

/**
 * Guard tests for the curated `turns` block in track outlines
 * (docs/specs/MAP_TURN_NAMES.md).
 *
 * 1. `withPreservedTurns` carries curated turns across outline regeneration.
 * 2. Every outline writer wires that helper — a writer that forgets it would
 *    silently delete every curated turn name (bug-24 discipline).
 * 3. Baked `turns` blocks are well-formed: unique positive numbers that
 *    increase along the lap (a track may keep its official numbering), finite
 *    anchors inside the outline bbox, unit normal/tangent vectors, names that
 *    are never the generator's placeholders.
 * 4. The static ES module carries the same turns as the source JSON.
 */

const fs = require('fs');
const path = require('path');
const os = require('os');
const assert = require('assert');

const ROOT = path.resolve(__dirname, '../..');
const OUTLINES_DIR = path.join(ROOT, 'product/data/track-outlines');
const MODELS_DIR = path.join(ROOT, 'product/data/track-coaching');
const { withPreservedTurns, readExistingTurns } = require('./lib/outlineTurns');

let pass = 0;
let fail = 0;
function check(name, fn) {
  try {
    fn();
    console.log(`  [PASS] ${name}`);
    pass += 1;
  } catch (err) {
    console.log(`  [FAIL] ${name} — ${err.message}`);
    fail += 1;
  }
}

// ── 1. preservation helper ───────────────────────────────────────────────────

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'outline-turns-'));
const fixture = path.join(tmpDir, 'track.json');
const curated = [
  { id: '1', number: 1, name: 'Abbey', short_name: 'Abbey', apex_s_m: 312, x: 1, y: 2,
    outward: [0, 1], tangent: [1, 0] },
];
fs.writeFileSync(fixture, JSON.stringify({ schema_version: 1, turns: curated }));

check('readExistingTurns returns the curated block', () => {
  const turns = readExistingTurns(fixture);
  assert(Array.isArray(turns));
  assert.strictEqual(turns.length, 1);
  assert.strictEqual(turns[0].name, 'Abbey');
});

check('withPreservedTurns restores turns a regeneration dropped', () => {
  const fresh = { schema_version: 1, centerline: [] };
  const merged = withPreservedTurns(fresh, fixture);
  assert.strictEqual(merged.turns.length, 1);
  assert.strictEqual(merged.turns[0].name, 'Abbey');
});

check('withPreservedTurns keeps freshly baked turns (does not clobber)', () => {
  const baked = [{ id: '9', number: 9, name: 'New', short_name: null, apex_s_m: 1, x: 0, y: 0,
                   outward: [0, 1], tangent: [1, 0] }];
  const merged = withPreservedTurns({ schema_version: 1, turns: baked }, fixture);
  assert.strictEqual(merged.turns.length, 1);
  assert.strictEqual(merged.turns[0].name, 'New');
});

check('withPreservedTurns tolerates a non-JSON existing file (sentinel/partial write)', () => {
  const sentinel = path.join(tmpDir, 'sentinel.json');
  fs.writeFileSync(sentinel, 'SENTINEL');
  const outline = { schema_version: 1 };
  assert.deepStrictEqual(withPreservedTurns(outline, sentinel), { schema_version: 1 });
});

check('withPreservedTurns is a no-op when nothing exists on disk', () => {
  const missing = path.join(tmpDir, 'nope.json');
  const outline = { schema_version: 1 };
  assert.deepStrictEqual(withPreservedTurns(outline, missing), { schema_version: 1 });
});

// ── 2. every outline writer wires the guard ──────────────────────────────────

const WRITERS = [
  'dev/scripts/prepare_all_outlines.js',
  'dev/scripts/auto_align_outline.js',
  'dev/scripts/compute_boundaries.js',
];
for (const rel of WRITERS) {
  check(`writer wires withPreservedTurns: ${rel}`, () => {
    const src = fs.readFileSync(path.join(ROOT, rel), 'utf8');
    assert(/require\(['"]\.\/lib\/outlineTurns['"]\)/.test(src), 'missing require of lib/outlineTurns');
    assert(/withPreservedTurns\(/.test(src), 'never calls withPreservedTurns');
    assert(!/JSON\.stringify\((?:outline|output), null, 2\)/.test(src),
      'still serialises an outline without withPreservedTurns');
  });
}

check('python outline writer preserves turns: dev/scripts/average_trajectory_outline.py', () => {
  const src = fs.readFileSync(path.join(ROOT, 'dev/scripts/average_trajectory_outline.py'), 'utf8');
  assert(/def preserve_turns\(/.test(src), 'helper missing');
  assert(/preserve_turns\(outline,\s*(str\()?output_path\)?\)/.test(src), 'helper never called');
});

// ── 3. baked turns are well-formed ───────────────────────────────────────────

// A name that is only the turn number (`Turn 5`, or Spa's `T5`) says nothing
// the map number does not already say, and would render `T5 T5`. Same rule as
// PLACEHOLDER_NAME in dev/scripts/bake_outline_turns.py.
const PLACEHOLDER = /^t(?:urn)?\s*\d+$/i;

function outlineFiles() {
  return fs.readdirSync(OUTLINES_DIR)
    .filter(f => f.endsWith('.json'))
    .map(f => path.join(OUTLINES_DIR, f))
    .filter(p => {
      try {
        return Boolean(JSON.parse(fs.readFileSync(p, 'utf8')).centerline);
      } catch {
        return false;
      }
    });
}

function validateTurns(outline, slug) {
  const turns = outline.turns;
  assert(Array.isArray(turns) && turns.length > 0, `${slug}: turns missing/empty`);
  const xs = outline.centerline.map(p => p.x);
  const ys = outline.centerline.map(p => p.y);
  const minX = Math.min(...xs), maxX = Math.max(...xs);
  const minY = Math.min(...ys), maxY = Math.max(...ys);
  const slackX = (maxX - minX) * 0.05, slackY = (maxY - minY) * 0.05;
  const seenNumbers = new Set();
  for (const t of turns) {
    assert(typeof t.id === 'string' && t.id.length, `${slug}: bad id`);
    assert(Number.isInteger(t.number) && t.number >= 1, `${slug}: bad number ${t.number}`);
    assert(t.name === null || (typeof t.name === 'string' && !PLACEHOLDER.test(t.name)),
      `${slug}: placeholder leaked into name for T${t.number}`);
    assert(t.short_name === null || typeof t.short_name === 'string',
      `${slug}: bad short_name for T${t.number}`);
    // A placeholder-named corner has no alias worth drawing: the model's
    // short_name is the spoken turn number (`Turn 5` -> `5`) and shipping it
    // would label the map `T3 5`. The number alone is the label.
    assert(!(t.name === null && /^\d+[A-Za-z]?$/.test(t.short_name || '')),
      `${slug}: T${t.number} has no name but the numeric alias '${t.short_name}'`);
    assert(Number.isFinite(t.apex_s_m) && t.apex_s_m > 0, `${slug}: bad apex_s_m`);
    assert(Number.isFinite(t.x) && Number.isFinite(t.y), `${slug}: non-finite anchor`);
    assert(t.x >= minX - slackX && t.x <= maxX + slackX, `${slug}: T${t.number} x outside bbox`);
    assert(t.y >= minY - slackY && t.y <= maxY + slackY, `${slug}: T${t.number} y outside bbox`);
    for (const key of ['outward', 'tangent']) {
      const v = t[key];
      assert(Array.isArray(v) && v.length === 2 && v.every(Number.isFinite),
        `${slug}: ${key} must be [x, y] numbers`);
      const len = Math.hypot(v[0], v[1]);
      assert(Math.abs(len - 1) < 0.02, `${slug}: ${key} not a unit vector (${len})`);
    }
    const dot = t.outward[0] * t.tangent[0] + t.outward[1] * t.tangent[1];
    assert(Math.abs(dot) < 0.05, `${slug}: outward/tangent not perpendicular (${dot})`);
  }
  // Map labels read `T<number>`. A track may keep its official numbering (COTA
  // brakes for 1, 4, 5, 6, 7, 8, 9, 11, ...), so numbers are positive (checked
  // above) and never go backwards along the lap -- not necessarily 1..n.
  //
  // One official turn may have two apexes (Sebring's Sunset Bend is T17a/T17b),
  // and the map must say `T17` at both. That repeat is allowed only inside a
  // contiguous run of sibling ids sharing one number base (`17a`, `17b`), so a
  // duplicated number can never mean two different corners.
  const base = (id) => (/^\d+/.exec(id) || [id])[0];
  const numbers = turns.map(t => t.number);
  numbers.forEach((n, i) => {
    if (i === 0) return;
    const previous = turns[i - 1];
    if (n === previous.number) {
      assert(base(turns[i].id) === base(previous.id) && turns[i].id !== previous.id,
        `${slug}: T${n} repeats but ${previous.id}/${turns[i].id} are not sibling apexes`);
      return;
    }
    assert(n > numbers[i - 1], `${slug}: numbers not increasing along the lap`);
    assert(!seenNumbers.has(n), `${slug}: duplicate number ${n}`);
    seenNumbers.add(n);
  });
  return turns;
}

const outlines = outlineFiles();
const withTurns = outlines.filter(p => {
  const o = JSON.parse(fs.readFileSync(p, 'utf8'));
  return Array.isArray(o.turns) && o.turns.length > 0;
});

check('at least one outline has a baked turns block', () => {
  assert(withTurns.length > 0, 'no outline carries `turns` yet — run dev/scripts/bake_outline_turns.py');
});

for (const p of withTurns) {
  check(`turns are valid: ${path.basename(p)}`, () => {
    validateTurns(JSON.parse(fs.readFileSync(p, 'utf8')), path.basename(p, '.json'));
  });
}

// ── 4. official names/geometry agree; baked map labels remain unchanged ─────

// Slice 13: speech aliases now spell 10+ and shorten names across all cars.
// Do not force a map rebake ("Ten A" is speech text, not a map turn number).
// Pin the existing display labels independently instead of equating the two.
const BAKED_SHORT_NAMES = {
  'autodromo-enzo-e-dino-ferrari': [null, 'Villeneuve 1', 'Villeneuve 2', null, null, 'Acque 1', 'Acque 2', 'Alta 1', 'Alta 2', null, null],
  'autodromo-jose-carlos-pace': ['Senna 1', 'Senna 2', 'Sol', 'Lago 1', 'Lago 2', null, null, null, null, 'Bico', null, null, null, 'Boxes', 'Arquib.'],
  'circuit-de-barcelona': [null, null, 'Renault', 'Repsol', null, null, 'Würth', null, 'Campsa', 'La Caixa', null, null, null, null],
  'circuit-de-la-sarthe': [null, 'Dunlop 1', 'Dunlop 2', 'Foret', null, null, null, 'Mulsanne', 'Indianapolis', null, null, 'Pont Entry', 'Pont Exit', null, null, null, null, null, null],
  'daytona-international-speedway-road-course': [null, null, 'Horseshoe', null, 'West Horseshoe', null, null, null, 'Bus Stop 1', 'Bus Stop 2', null, null],
  'fuji-speedway': ['First', null, 'One Hundred R', null, 'Dunlop', 'Eleven', 'Twelve', 'Thirteenth', null, 'Netz Hairpin', null],
  'fuji-speedway-classic': Array(9).fill(null),
  'michelin-raceway-road-atlanta': [null, null, null, 'Esses', null, null, null, null, null, null, null, null, null],
  'monza-curva-grande-circuit': [null, 'Roggia 1', 'Roggia 2', null, null, 'Serraglio', 'Ascari 1', 'Ascari 2', 'Ascari 3', 'Parabolica'],
  'paul-ricard---1a-v2-short': ['Verrerie 1', 'Verrerie 2', "l'Hotel 1", "l'Hotel 2", 'Camp', 'Ste-Beaume', null, null, null, 'Bendor', null, 'la Tour', 'Pont'],
  'paul-ricard---3a': [null, null, null, null, null, 'Bendor', null, 'la Tour', 'Pont'],
  'sebring-international-raceway': [null, 'Kristensen', null, null, 'Cunningham', 'Tower', 'Gendebien', 'Le Mans', 'Sunset', 'Sunset'],
  'silverstone-grand-prix-circuit---elms': Array(18).fill(null),
  'silverstone-international-circuit': Array(8).fill(null),
  'weathertech-raceway-laguna-seca': [null, null, null, null, null, null, null, 'Corkscrew', null, 'Rainey', null, null],
  // Spa's outline is spa-francorchamps.json, its curated model is
  // circuit-de-spa-francorchamps_<car>.json. The bake follows the outline's
  // accepted_sim_track_names alias, or it would pick the uncurated 69-corner
  // model of the outline's own slug and ship `T1..T69` without names.
  'spa-francorchamps': ['La Source', 'Eau Rouge', null, 'Les Combes', null, null, null,
    "Speaker's", 'Pouhon', 'Pif-Paf 1', 'Pif-Paf 2', null, null, 'Paul-Frère', null,
    'Bus Stop 1', 'Bus Stop 2'],
};

// Sebring names come from the track's own 2026 event map (17 turns, read from
// sebringraceway.com/track-maps). The model only brakes for ten of them, and
// the map keeps the official numbers (COTA-style: 1, 3, 5, 7, 10, 13, ...); the
// two Sunset Bend apexes both belong to official turn 17. The officially
// unnamed corners keep the `Turn N` placeholder and bake to a bare `T<number>`.
const SEBRING_OFFICIAL_NAMES = [null, 'Kristensen Corner', null, 'Hairpin',
  'Cunningham Corner', 'Tower Turn', 'Gendebien Bend', 'Le Mans Curve',
  'Sunset Bend', 'Sunset Bend'];
const SEBRING_OFFICIAL_NUMBERS = [1, 3, 5, 7, 10, 13, 15, 16, 17, 17];
check('sebring turn names follow the official track map', () => {
  const outline = JSON.parse(fs.readFileSync(
    path.join(OUTLINES_DIR, 'sebring-international-raceway.json'), 'utf8'));
  assert.strictEqual(outline.turns.length, SEBRING_OFFICIAL_NAMES.length,
    `expected ${SEBRING_OFFICIAL_NAMES.length} turns, found ${outline.turns.length}`);
  outline.turns.forEach((t, i) => {
    assert.strictEqual(t.name, SEBRING_OFFICIAL_NAMES[i], `T${t.number} name mismatch`);
    assert.strictEqual(t.number, SEBRING_OFFICIAL_NUMBERS[i], `turn ${i + 1} number mismatch`);
  });
});

// One entry per backfilled track (slice 04). The model named here is the one
// the bake selects (most curated names, then most corners, then filename).
const KNOWN = {
  'silverstone-international-circuit': 'silverstone-international-circuit_vista-af-corse-2026-21-lm.json',
  'monza-curva-grande-circuit': 'monza-curva-grande-circuit_dkr-engineering-4-elms25.json',
  'autodromo-enzo-e-dino-ferrari': 'autodromo-enzo-e-dino-ferrari_dkr-engineering-4-elms25.json',
  'autodromo-jose-carlos-pace': 'autodromo-jose-carlos-pace_dkr-engineering-4-elms25.json',
  'circuit-de-barcelona': 'circuit-de-barcelona_ferrari-af-corse-2026-50-lm.json',
  'circuit-de-la-sarthe': 'circuit-de-la-sarthe_dkr-engineering-4-elms25.json',
  'daytona-international-speedway-road-course': 'daytona-international-speedway-road-course_dkr-engineering-4-elms25.json',
  'fuji-speedway-classic': 'fuji-speedway-classic_vista-af-corsa-2026-54-wec.json',
  'fuji-speedway': 'fuji-speedway_dkr-engineering-4-elms25.json',
  'michelin-raceway-road-atlanta': 'michelin-raceway-road-atlanta_dkr-engineering-4-elms25.json',
  'paul-ricard---1a-v2-short': 'paul-ricard---1a-v2-short_ferrari-af-corse-2026-50-lm.json',
  'paul-ricard---3a': 'paul-ricard---3a_dkr-engineering-4-elms25.json',
  'sebring-international-raceway': 'sebring-international-raceway_logitech-g-challenge-9-lgc.json',
  'silverstone-grand-prix-circuit---elms': 'silverstone-grand-prix-circuit---elms_dkr-engineering-4-elms25.json',
  'weathertech-raceway-laguna-seca': 'weathertech-raceway-laguna-seca_dkr-engineering-4-elms25.json',
  'spa-francorchamps': 'circuit-de-spa-francorchamps_dkr-engineering-4-elms25.json',
};
// Legacy outlines whose file name does not match the manifest slug. Baking by
// slug must still find them, or their turns never get baked at all (that is
// exactly how the Fuji Speedway base map ended up without labels).
const LEGACY_OUTLINE_FILES = {
  'fuji-speedway': 'fuji-speedway_outline.json',
};
for (const [slug, modelFile] of Object.entries(KNOWN)) {
  check(`turns match the coaching model: ${slug}`, () => {
    const outlinePath = path.join(OUTLINES_DIR, LEGACY_OUTLINE_FILES[slug] || `${slug}.json`);
    const outline = JSON.parse(fs.readFileSync(outlinePath, 'utf8'));
    const model = JSON.parse(fs.readFileSync(path.join(MODELS_DIR, modelFile), 'utf8'));
    assert.strictEqual(outline.turns.length, model.corners.length,
      `turn count ${outline.turns.length} != model corners ${model.corners.length}`);
    outline.turns.forEach((t, i) => {
      const corner = model.corners[i];
      const expected = PLACEHOLDER.test(String(corner.name)) ? null : corner.name;
      assert.strictEqual(t.name, expected, `T${t.number} name mismatch`);
      assert.strictEqual(t.apex_s_m, Math.round(Number(corner.apex_s_m) * 10) / 10,
        `T${t.number} apex_s_m mismatch`);
      assert.strictEqual(t.short_name, BAKED_SHORT_NAMES[slug][i],
        `T${t.number} baked display label changed (speech aliases are independent)`);
    });
  });
}

// ── 5. generated ES module carries the turns ────────────────────────────────

check('static ES module for Silverstone International includes turns', () => {
  const modulePath = path.join(ROOT, 'product/web/js/staticSilverstoneInternationalCircuitOutlineData.js');
  const src = fs.readFileSync(modulePath, 'utf8');
  assert(src.includes('"turns"'), 'generated module has no turns — re-run register_outline.py / npm run build');
});

fs.rmSync(tmpDir, { recursive: true, force: true });

console.log(`\n${pass}/${pass + fail} assertions passed`);
if (fail > 0) {
  console.log('RESULT: FAIL');
  process.exit(1);
}
console.log('RESULT: PASS');
