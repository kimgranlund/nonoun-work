// Asserts ui-geometry identities on the panel's --ip-* lengths, with the derive() rows of the bundled calculator as the oracle.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { panelGeometry } from '../panel-geometry.js';
import { derive, PRESETS } from '../geometry-runtime/derive.js';

const near = (a, b, why) => assert.ok(Math.abs(a - b) < 1e-6, `${why}: ${a} != ${b}`);
const rowPx = (rows, stratum, symbol) => {
  const row = rows.find((r) => r.stratum === stratum && r.symbol === symbol);
  assert.ok(row, `derive() has no ${stratum} row ${symbol}`);
  return row.px;
};
const DENSITIES = ['compact', 'default', 'loose'];

test('controls: h = S + 2I, border deducted once, text at T = 2I, r(κ) as derived', () => {
  for (const n of [12, 14, 16, 18]) for (const density of DENSITIES) {
    const rows = derive({ n, density });
    const gc = rowPx(rows, 'controls', 'g_c');
    for (const border of [0, gc]) {
      const g = panelGeometry({ n, border, controlDensity: density });
      const v = (k) => parseFloat(g[`--ip-${k}`]);
      const at = `n ${n} ${density} b ${border}`;
      for (const value of Object.values(g)) assert.ok(Number.isFinite(parseFloat(value)), at);
      const I = v('padding') + border;
      near(I, rowPx(rows, 'controls', 'I'), `${at} I`);
      near(v('slot'), rowPx(rows, 'controls', 'S'), `${at} S`);
      near(v('height'), v('slot') + 2 * I, `${at} h = S + 2I`);
      near(v('height'), rowPx(rows, 'controls', 'h'), `${at} h`);
      near(border + v('padding') + v('edge-start'), rowPx(rows, 'controls', 'T'), `${at} text at T = 2I`);
      near(v('radius'), rowPx(rows, 'controls', `r  κ=${PRESETS.standard.softAnchor}`), `${at} r(κ_s)`);
      near(v('radius'), PRESETS.standard.soft * v('unit'), `${at} r(κ_s) = soft`);
      assert.ok(v('radius') <= v('height') / 2, `${at} r ≤ h/2`);
      near(v('choice-size'), rowPx(rows, 'controls', 'checkbox box'), `${at} checkbox a.md`);
      near(v('choice-radius'), rowPx(rows, 'controls', 'checkbox radius'), `${at} checkbox radius`);
      near(v('font'), n, `${at} F = n`);
      near(v('line'), rowPx(rows, 'unit', 'body-md line'), `${at} body-md line`);
    }
  }
});

test('containers: the panel is a card at d = 2I and R − d = min(r(κ_card), soft)', () => {
  for (const n of [14, 16]) for (const density of DENSITIES) for (const border of [0, 1]) {
    const rows = derive({ n, density });
    const g = panelGeometry({ n, border, cardDensity: density });
    const v = (k) => parseFloat(g[`--ip-${k}`]);
    const at = `n ${n} ${density} b ${border}`;
    const d = v('card-padding') + border, I = rowPx(rows, 'controls', 'I');
    near(d, 2 * I, `${at} d = 2I`);
    near(v('container-radius'), rowPx(rows, 'containers', `R panel (card at 2I)  κ=${PRESETS.standard.dials.kappa.card}`), `${at} R panel`);
    near(v('container-radius') - d, Math.min(rowPx(rows, 'containers', `R card-0  κ=${PRESETS.standard.dials.kappa.card}`), PRESETS.standard.soft * v('unit')), `${at} R − d`);
    near(v('card-gap'), d / 2, `${at} gap = d/2`);
  }
});

test('curvature: r(0) = 0, r(1) = h/2, monotonic in κ', () => {
  const r = (k) => parseFloat(panelGeometry({ controlCurvature: k })['--ip-radius']);
  const h = parseFloat(panelGeometry()['--ip-height']);
  near(r(0), 0, 'r(0)');
  near(r(1), h / 2, 'r(1)');
  for (let k = 0; k < 1; k += 0.125) assert.ok(r(k) <= r(k + 0.125), `r monotonic at κ ${k}`);
});

test('families are independent: card and collection density never change control geometry', () => {
  const controls = ['height', 'slot', 'padding', 'radius', 'font', 'line', 'edge-start'];
  const base = panelGeometry();
  for (const density of DENSITIES) {
    const g = panelGeometry({ cardDensity: density, collectionDensity: density });
    for (const k of controls) assert.equal(g[`--ip-${k}`], base[`--ip-${k}`], `${k} at ${density}`);
  }
  assert.throws(() => panelGeometry({ border: 3 }), RangeError);
  assert.throws(() => panelGeometry({ controlDensity: 'dense' }), RangeError);
  assert.throws(() => panelGeometry({ containerCurvature: 2 }), RangeError);
  assert.throws(() => panelGeometry({ n: 8 }), RangeError);
});

test('the bundled calculator and its adapter load in a browser', async () => {
  for (const file of ['../geometry-runtime/derive.js', '../panel-geometry.js']) {
    assert.doesNotMatch(await readFile(new URL(file, import.meta.url), 'utf8'), /from ['"]node:/, `${file} must load in a browser`);
  }
});

import { linkedInspection } from '../panel-geometry.js';
test('toolbar ratios stay scoped, reset resumes inheritance, and layout belongs to the row', () => {
  const theme = {heightSteps: 10, layoutFactor: 1.25};
  const edit = {sidePaddingUnits: 3};
  const row = (name, parent, overrides) => linkedInspection(parent, overrides).rows.find(r => r.symbol === name);
  assert.equal(row('partGap', theme, edit).px, 10);
  assert.equal(row('controlGap', theme, edit).px, 10);
  assert.equal(row('controlGap', {...theme, layoutFactor: 1}, edit).px, 8);
  assert.equal(row('textEnd', theme, edit).px, 15);
  assert.equal(row('textEnd', theme, edit).source, 'Toolbar');
  assert.equal(row('textEnd', theme).px, 10);
  assert.equal(row('textEnd', {...theme, sidePaddingUnits: 4}).px, 20);
  assert.deepEqual(linkedInspection(theme).edit.overrides, {});
  assert.throws(() => linkedInspection({}, {heightSteps: 10}), /Unsupported/);
});
