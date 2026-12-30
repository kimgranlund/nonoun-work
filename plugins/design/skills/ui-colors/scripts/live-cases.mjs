import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { fitSeeds } from './fit-seeds.mjs';
import { toneOfY } from './system/anchors.js';
import { apcaLc } from './system/contrast.js';

const read = file => readFileSync(file, 'utf8');
const names = css => new Set([...css.matchAll(/^\s*(--[\w-]+):/gm)].map(m => m[1]));

export function seededCase(tmp, checkGenerated) {
  const request = join(tmp, 'seeded.json'), out = join(tmp, 'live');
  writeFileSync(request, JSON.stringify({ seeded:true }));
  const output = execFileSync(process.execPath, [fileURLToPath(new URL('system.mjs', import.meta.url)), '--request', request, '--out', out], {encoding:'utf8',stdio:'pipe'});
  return checkSeeded(out, output, checkGenerated);
}

export function checkSeeded(out, output, checkGenerated) {
  const system = JSON.parse(read(join(out, 'system.json')));
  const css = read(join(out, 'system.css')), live = read(join(out, 'system.seeded.css'));
  const report = JSON.parse(read(join(out, 'seed-report.json')));
  assert.deepEqual(report, fitSeeds(system));
  assert.deepEqual(Object.keys(report.modes),Object.keys(system.modes));
  const edited = fitSeeds(system, {indigo:[.99,.001,270]});
  const expected = { light:3, dark:5, 'light-contrast':0, 'dark-contrast':0, dim:3 };
  for (const [id,count] of Object.entries(expected)) {
    const {lost,families} = report.modes[id];
    assert.equal(lost.srgb,count,id);
    const pairs = Object.values(families).flatMap(f => f.missed);
    for (const [gamut,n] of Object.entries(lost)) {
      const unique = new Set(pairs.filter(p => p.gamut === gamut).map(p => [p.fg,p.bg,p.intent].join('|')));
      assert.equal(unique.size,n,id + ' ' + gamut);
    }
    if (system.modes[id].contrastMode) {
      const {method,largest,median,unmeasured} = report.modes[id];
      assert.match(method,/OKLab offsets/);
      const trial = edited.modes[id];
      for (const gamut of ['srgb','display-p3']) {
        assert(trial.families.indigo.missed.some(p => p.fg === 'primary-fg' && p.bg === 'primary-subtle'
          && p.gamut === gamut && p.lc < p.threshold));
      }
      assert(largest <= .000001 && median <= largest);
      assert.deepEqual(unmeasured,[]);
      assert.equal(lost['display-p3'],0);
      assert(!output.includes('WARNING seeded ' + id + ' '));
    } else {
      assert(output.split('\n').includes('WARNING seeded ' + id + ' lost contrast pairs: sRGB ' + count + ', Display P3 ' + lost['display-p3']));
      assert(output.includes(id + ' srgb ' + pairs[0].fg + ' on ' + pairs[0].bg));
    }
  }
  assert.deepEqual(names(live), new Set([...names(css), ...system.families.accents.map(f => '--colors-' + f + '-seed')]));
  assert(live.includes('color-mix(in oklab,') && live.includes('oklch(from var('));
  if (checkGenerated) {
    assert.deepEqual(checkGenerated([['system.css',css],['system.seeded.css',live]]), []);
    for (const name of ['system.css','system.base.css','other.seeded.css']) {
      assert(checkGenerated([[name,css + '\n  --bad: color-mix(in oklab, red, blue);']]).length);
    }
  }
  return { system, live };
}

async function verify(page, {system, live}) {
  await page.setContent('<style>' + live + '</style><div></div>');
  const samples = await page.evaluate(families => {
    const root = document.documentElement, el = document.querySelector('div');
    const ctx = document.createElement('canvas').getContext('2d');
    function color(key) {
      el.style.color = 'var(--colors-' + key + ')';
      return getComputedStyle(el).color;
    }
    function pixel(key) {
      ctx.fillStyle = color(key);
      ctx.fillRect(0,0,1,1);
      return [...ctx.getImageData(0,0,1,1).data].slice(0,3);
    }
    const samples = [];
    for (const mode of ['light','dark','light contrast-more','dark contrast-more']) {
      root.className = mode;
      for (const family of families) {
        const steps = () => Array.from({length:12}, (_,i) => color(family + '-' + (i+1)));
        const before = steps();
        if (mode.includes('contrast-more') && !before.every(c => c.startsWith('oklab('))) {
          throw Error(mode + ' did not resolve relative OKLab colors for ' + family);
        }
        root.style.setProperty('--colors-' + family + '-seed','oklch(0.43 0.13 40)');
        const after = steps();
        for (let i=0;i<12;i++) if (before[i] === after[i]) throw Error(mode + ' ' + family + ' step ' + (i+1));
        root.style.removeProperty('--colors-' + family + '-seed');
      }
      if (mode.includes('contrast-more')) continue;
      for (const l of [.93,.58,.25]) {
        root.style.setProperty('--colors-indigo-seed','oklch(' + l + ' 0.04 255)');
        samples.push({mode,l,label:pixel('primary-on-solid'),solid:pixel('primary-solid')});
      }
      root.style.removeProperty('--colors-indigo-seed');
    }
    return samples;
  }, system.families.accents);
  function tone(rgb) {
    const [r,g,b] = rgb.map(x => x/255).map(x => x <= .04045 ? x/12.92 : ((x+.055)/1.055)**2.4);
    return toneOfY(.2126*r+.7152*g+.0722*b);
  }
  for (const {mode,l,label,solid} of samples) {
    const lc = apcaLc(tone(label),tone(solid));
    assert.deepEqual(label, Array(3).fill(l >= .65 ? 0 : 255));
    assert(lc >= system.modes[mode].apca.solid, mode + ' seed ' + l + ' Lc ' + lc);
    console.log(mode + ' seed ' + l + ' Lc ' + lc.toFixed(1));
  }
}

export async function browserSeeded(tmp, checkGenerated, project, engine) {
  const input = seededCase(tmp, checkGenerated);
  const pw = createRequire(join(resolve(project),'test.js'))('playwright');
  const browser = await pw[engine].launch();
  try { await verify(await browser.newPage(), input); }
  finally { await browser.close(); }
  console.log('ok: seeded stylesheet in ' + engine);
}
