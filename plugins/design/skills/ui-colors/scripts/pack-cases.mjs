import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const read = path => readFileSync(path, 'utf8');
const json = path => JSON.parse(read(path));

export function checkPacks(source, tmp, lcShown) {
  const run = (out, args, from = source) => execFileSync(process.execPath,
    [fileURLToPath(new URL('families.mjs', import.meta.url)), '--from', from, '--out', join(tmp, out), '--packs', ...args],
    { stdio: 'pipe' });
  run('packs', ['primary,gray', '--layer', 'packs']);
  const root = join(tmp, 'packs');
  const { packs, families } = json(join(root, 'manifest.json'));
  const system = json(join(source, 'system.json'));
  assert.equal(packs.length, families.length * (system.target === 'display-p3' ? 2 : 1));
  for (const pack of packs) {
    const file = join(root, pack.path);
    const text = read(file);
    assert.equal(Buffer.byteLength(text), pack.bytes);
    assert.equal(createHash('sha256').update(text).digest('hex'), pack.sha256);
    assert.deepEqual(pack.slots, ['primary', 'gray']);
    const family = json(join(root, pack.path.replace('/packs/', '/').replace(/\.css$/, '.json')));
    const contrast = lcShown({ target: family.gamut });
    for (const mode of ['light', 'dark']) {
      const lc = contrast(family.onSolid[mode].oklch, family.steps[9][mode].oklch);
      assert(lc >= system.modes[mode].apca.solid - 0.05, pack.path + ' ' + mode + ' Lc ' + lc);
    }
    assert.equal(pack.class, '.palette-' + family.family);
    assert(text.startsWith('@layer packs {\n' + pack.class + ' {'));
    assert.equal(text.match(/--colors-/g).length, 50);
    for (const [key, pair] of Object.entries({ ...family.steps, ...family.alpha, 'on-solid': family.onSolid })) {
      const a = pair.light.css, b = pair.dark.css;
      const value = a === b ? a : 'light-dark(' + a + ', ' + b + ')';
      for (const slot of pack.slots) assert(text.includes('  --colors-' + slot + '-' + key + ': ' + value + ';'));
    }
  }
  run('status-pack', ['danger']);
  const status = read(join(tmp, 'status-pack/colors/packs/indigo.css'));
  assert(status.includes('--colors-danger-9:') && !status.includes('@layer'));
  assert.throws(() => run('bad-slot', ['typo']), /Unknown slot.*Slots: .*primary/);
  assert.throws(() => run('bad-layer', ['primary', '--layer', 'x{}']), /Invalid CSS layer/);
  delete system.modes.dark.variables['--colors-indigo-a8'];
  const broken = join(tmp, 'incomplete');
  mkdirSync(broken);
  writeFileSync(join(broken, 'system.json'), JSON.stringify(system));
  assert.throws(() => run('partial-pack', ['primary'], broken), /indigo .*dark.*missing --colors-primary-a8/);
  return root;
}

export async function browserPacks(page, root) {
  const css = file => read(join(root, 'colors', file + '.css'));
  const indigo = css('packs/indigo'), tomato = css('packs/tomato');
  for (const scheme of ['light', 'dark']) {
    const defaults = '@layer defaults { :root { --colors-primary-9: lime; --colors-danger-9: black } }';
    const own = '@layer own { .custom { --colors-primary-9: gold } }';
    for (const order of ['defaults, packs, own', 'own, packs, defaults']) {
      await page.setContent(`<style>@layer ${order};
        ${defaults} ${indigo} ${tomato} ${own}
        html { color-scheme: ${scheme} }
        span { color: var(--colors-primary-9); background-color: var(--colors-danger-9) }
        </style>
        <section class="palette-indigo"><span></span></section>
        <section class="palette-tomato"><span></span></section>
        <span></span><span class="palette-indigo custom"></span>`);
      const samples = await page.evaluate(() => {
        const spans = [...document.querySelectorAll('span')];
        const colors = spans.map(el => getComputedStyle(el).color);
        const danger = spans.map(el => getComputedStyle(el).backgroundColor);
        document.documentElement.className = 'palette-indigo';
        return { colors, danger, global: getComputedStyle(spans[2]).color };
      });
      const expected = await page.evaluate(values => values.map(value => {
        const el = document.body.appendChild(document.createElement('div'));
        el.style.color = value;
        return getComputedStyle(el).color;
      }), ['indigo', 'tomato'].map(f => json(join(root, 'colors', f + '.json')).steps[9][scheme].css));
      const forward = order.startsWith('defaults');
      assert.deepEqual(samples.colors, [...expected, 'rgb(0, 255, 0)', forward ? 'rgb(255, 215, 0)' : expected[0]]);
      assert.equal(samples.global, forward ? expected[0] : 'rgb(0, 255, 0)');
      assert(samples.danger.every(c => c === 'rgb(0, 0, 0)'));
    }
  }
}
