import './node-version.mjs';
import assert from 'node:assert/strict';
import { readFileSync, symlinkSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { fitSeeds, isMain, lab, mix } from './fit-seeds.mjs';

export function seedCases(system) {
  const report = fitSeeds(system);
  assert.deepEqual(report, fitSeeds(system));
  assert.equal(report.table.length, 12);
  assert.equal(report.table[8].share, 1);
  assert(report.table.slice(0,8).every(row => row.share > 0 && row.share < 1));
  for (const {example,fitted} of report.examples) assert(fitted.rms < example.rms);
  const trial = fitSeeds(system, {yellow:[.97,.13,100], indigo:[.6,.004,270]});
  assert.deepEqual(trial.table, report.table);
  for (const mode of ['light','dark']) {
    const {families,unmeasured} = report.modes[mode];
    assert.deepEqual(unmeasured, []);
    assert.equal(Object.keys(families).length, system.families.accents.length);
    for (const row of Object.values(families)) {
      assert(row.largest >= row.median && row.median >= 0);
      assert.equal(row.chroma.length, 8);
      assert(Array.isArray(row.outOfOrder) && Array.isArray(row.missed));
    }
    assert.match(trial.modes[mode].families.yellow.reasons.join(), /very light/);
    assert.match(trial.modes[mode].families.indigo.reasons.join(), /near-gray/);
  }
  assert(report.modes.light.families.yellow.outOfOrder.includes(9));
  assert(report.modes.light.families.indigo.missed.some(pair =>
    pair.fg === 'primary-on-solid-muted' && pair.bg === 'primary-solid' && pair.lc < pair.threshold));
  const forced = structuredClone(system);
  forced.modes.light.contrast.pairs.push({fg:'primary-fg',bg:'bg',pass:true,threshold:108,intent:'probe'});
  const loss = fitSeeds(forced).modes.light.families.indigo.missed.find(row => row.intent === 'probe');
  assert(loss && loss.lc < loss.threshold);
  return report;
}

export async function browserMix(page, system, table) {
  const tests = [];
  for (const id of ['light','dark']) for (const family of system.families.accents) {
    for (const row of table) tests.push({
      seed:system.modes.light.ramps[family][8].oklch,
      neutral:system.modes[id].ramps.gray[row.neutral-1].oklch,
      share:row.share
    });
  }
  // Beyond sRGB: neither the inputs nor the result may be clipped before comparing.
  for (const row of table) tests.push({seed:[.7,.32,145],neutral:[.55,.23,275],share:row.share});
  const actual = await page.evaluate(pairs => {
    const el = document.body.appendChild(document.createElement('i'));
    return pairs.map(({seed,neutral,share}) => {
      const css = 'color-mix(in oklab, oklch(' + seed.join(' ') + ') ' + (100*share) + '%, oklch(' + neutral.join(' ') + '))';
      if (!CSS.supports('color',css)) throw Error(css);
      el.style.color = css;
      const value = getComputedStyle(el).color;
      if (!value.startsWith('oklab(')) throw Error(value);
      return value.slice(6,-1).split(/\s+/).map(Number);
    });
  }, tests);
  const errors = tests.map(({seed,neutral,share},i) =>
    Math.hypot(...mix(lab(seed),lab(neutral),share).map((v,k) => v-actual[i][k])));
  const max = Math.max(...errors);
  assert(max < .00001, 'browser OKLab distance ' + max);
  console.log(tests.length + ' pairs, maximum OKLab distance ' + max);
}

export function linkedSeedCases(tmp, source) {
  const link = join(tmp, 'linked colors');
  symlinkSync(fileURLToPath(new URL('../', import.meta.url)), link, 'dir');
  for (const command of ['fit-seeds.mjs','seed-cases.mjs']) {
    const path = join(link, 'scripts', command);
    const result = spawnSync(process.execPath, [path, source], {encoding:'utf8'});
    assert.equal(result.status, 0, result.stderr);
    if (command === 'fit-seeds.mjs') {
      assert.deepEqual(JSON.parse(result.stdout), fitSeeds(JSON.parse(readFileSync(source,'utf8'))));
      const empty = spawnSync(process.execPath, [path], {encoding:'utf8'});
      assert.equal(empty.status, 2);
      assert.match(empty.stderr, /^usage: node fit-seeds\.mjs [^\n]+\n$/);
    } else assert.equal(result.stdout, 'ok: seed fit\n');
  }
}

if (isMain(import.meta.url)) {
  if (!process.argv[2]) {
    console.error('usage: node seed-cases.mjs system.json [playwright-project]');
    process.exit(2);
  }
  const system = JSON.parse(readFileSync(process.argv[2],'utf8'));
  const report = seedCases(system);
  if (process.argv[3]) {
    const {chromium} = createRequire(join(resolve(process.argv[3]),'check.js'))('playwright');
    const browser = await chromium.launch();
    try { await browserMix(await browser.newPage(), system, report.table); }
    finally { await browser.close(); }
  }
  console.log('ok: seed fit');
}
