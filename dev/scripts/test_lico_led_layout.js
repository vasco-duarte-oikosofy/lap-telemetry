#!/usr/bin/env node
'use strict';
// @parallel true

/**
 * The Lift and coast LED widget must keep lift and coast readable under the
 * telltales (mission `work/completed/tinypedal-lico-led`).
 *
 * Runs the sibling TinyPedal test `tests/test_lift_and_coast_led.py`, which
 * builds the real LED bar, grabs it and samples the painted colour of every LED:
 * the three middle LEDs may only ever show lift and coast, the outer LEDs carry
 * wheel lock / ABS / wheel slip / TC, and both are visible in the same frame.
 *
 * Skips cleanly when the sibling checkout or its Qt venv is absent, like
 * dev/scripts/test_shipped_turn_label_placements.js.
 */

const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..', '..');
const TINY = path.resolve(ROOT, '../tinypedal');
const TEST = path.join(TINY, 'tests/test_lift_and_coast_led.py');
const PYTHON = [path.join(TINY, '.venv/Scripts/python.exe'), path.join(TINY, '.venv/bin/python')]
  .find((candidate) => fs.existsSync(candidate));

let failed = false;

function ok(value, label) {
  console.log(`${value ? '[PASS]' : '[FAIL]'} ${label}`);
  if (!value) failed = true;
}

if (!PYTHON || !fs.existsSync(TEST)) {
  console.log('[SKIP] sibling TinyPedal checkout or its Qt venv is unavailable');
} else {
  const result = spawnSync(PYTHON, ['-X', 'utf8', TEST], {
    cwd: TINY, encoding: 'utf8', timeout: 180000, env: { ...process.env, PYTHONUTF8: '1' },
  });
  process.stdout.write(result.stdout || '');
  process.stderr.write(result.stderr || '');
  ok(result.status === 0, 'lift and coast LEDs survive the telltales');
}

if (failed) process.exitCode = 1;
