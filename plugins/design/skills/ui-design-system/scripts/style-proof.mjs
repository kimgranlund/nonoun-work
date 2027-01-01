import './node-version.mjs';
// Integration exercise. Run with three trusted skill copies and an external Playwright project.
import assert from 'node:assert/strict';
import { readFileSync, realpathSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { audit } from './style-audit.mjs';
import { matched } from './probe.mjs';

const [contracts, frameworks, scratch] = process.argv.slice(2);
if (!contracts || (frameworks && !scratch))
  throw Error('Usage: node scripts/style-proof.mjs <agent-contracts> [<ui-frameworks> <playwright-project>]');
const { checkStyles, lookupStyles } = await import(pathToFileURL(resolve(contracts, 'scripts/styles.mjs')));
const read = (path) => readFileSync(path, 'utf8');
const root = fileURLToPath(new URL('../assets/styles/', import.meta.url));
const policy = JSON.parse(read(join(root, 'policy.json')));
const inventory = audit(root, 'entry.css', policy);
assert.deepEqual(inventory.findings, []);
const registry = JSON.parse(read(join(contracts, 'assets/styles/registry.json')));
const source = join(contracts, 'assets/styles/source.json');
checkStyles(registry, source);
const rows = lookupStyles(registry, source, { token: '--slider-hover-face' }).rows;
assert.deepEqual(rows.map((r) => r.context).sort(), ['guide.light.hover', 'product.light.hover']);
const input = JSON.parse(read(source));
for (const token of input.tokens) {
  assert(
    inventory.rules.some((rule) =>
      rule.declarations.some((d) => d.property === token.id && rule.file + ':' + d.line === token.source),
    ),
    'Missing source for ' + token.id,
  );
}
for (const row of registry.bindings) {
  const definition = input.declarations.find((d) => d.id === row.declaration);
  const found = inventory.rules.filter(
    (r) =>
      r.selector === row.selector &&
      r.declarations.some(
        (d) =>
          r.file + ':' + r.line === definition.source &&
          d.property === row.property &&
          d.value === row.value &&
          d.tokens.includes(row.token),
      ),
  );
  assert.equal(found.length, 1, 'Missing or ambiguous CSS for ' + row.declaration);
}
for (const [code, mutate] of [
  [
    'GUIDE_ONLY_SHIPPED',
    (r) => {
      r.bindings.find((b) => b.surface === 'guide').shipped = true;
    },
  ],
  [
    'STALE_REGISTRY',
    (r) => {
      r.revision += '-stale';
    },
  ],
]) {
  const changed = structuredClone(registry);
  mutate(changed);
  assert.throws(() => checkStyles(changed, source), { code });
}

console.log('PASS: the sample stylesheet matches the style registry, 2 rejected records');
if (!scratch) process.exit();

const { probeHost } = await import(pathToFileURL(resolve(frameworks, 'scripts/probe-hosts.mjs')));
const { chromium } = createRequire(join(realpathSync(scratch), 'package.json'))('playwright');
// Inline only this fixed fixture's two layer imports. The real build remains a separate audit target.
const css =
  read(join(root, 'entry.css')).split('@import')[0] +
  inventory.imports.map((i) => '@layer ' + i.layer + ' {\n' + read(join(root, i.target)) + '\n}').join('\n');
const markup = (host) => `<section aria-label="${host}" data-material="raised">
  <div class="panel" data-material="plain" style="width:160px">
    <div class="slider regular" role="slider" tabindex="0" aria-label="Level" aria-valuenow="50">
      <span class="thumb"></span>
    </div>
  </div>
</section>`;
const shape = { selector: '.thumb', state: 'hover', styles: { 'border-radius': '50%' } };
const narrow = { selector: '.slider', styles: { 'padding-left': '2px' }, within: '.panel' };
const focus = { selector: '.slider', state: 'focus-hover', styles: { 'outline-style': 'solid' } };
const browser = await chromium.launch();
try {
  const sides = {};
  for (const row of rows) {
    const { surface: host, property, token, computed } = row;
    assert(row.effective && row.consumer === 'slider.thumb');
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, colorScheme: 'light' });
    const html = markup(host);
    const hover = {
      selector: '.thumb',
      state: 'hover',
      styles: { [property]: computed },
      token: { owner: ':root', name: token, value: 'rgb(10, 17, 24)', property },
    };
    const run = (rules, checks) => probeHost(page, { css: rules, html, checks });
    if (host === 'guide') {
      for (const [reason, rules, check, code, key] of [
        ['unlayered override', css + '.thumb{background-color:gray}', hover, 'host-style', property],
        ['unbounded context', css.replace(' to ([data-material])', ''), shape, 'host-style', 'border-radius'],
        ['identical literal', css.replace('var(' + token + ')', computed), hover, 'host-token', property],
        ['viewport substitution', css.replace('@container', '@media'), narrow, 'host-style', 'padding-left'],
        ['hover hides focus', css + '.slider:hover{outline:none}', focus, 'host-style', 'outline-style'],
      ]) {
        const errors = await run(rules, [check]);
        assert(
          errors.some((e) => e.code === code && e.property === key),
          reason + ': ' + JSON.stringify(errors),
        );
        if (code === 'host-token') assert.equal(errors.length, 1);
      }
    }
    assert.deepEqual(await run(css, [shape, narrow, focus, hover]), []);
    sides[host] = {
      host,
      page,
      component: 'slider',
      part: 'thumb',
      fixture: 'midpoint',
      variant: row.variant,
      state: row.state,
      role: 'slider',
      name: 'Level',
      context: { selector: 'section', role: 'region', name: host },
      control: '.slider',
      partSelector: '.thumb',
      proof: { component: '.slider', fixture: '[aria-valuenow="50"]', variant: '.regular', state: ':hover' },
    };
  }
  const parity = () => matched(sides.guide, sides.product, ['background-color', 'border-radius']);
  assert.equal((await parity()).result, 'pass');
  await sides.guide.page.addStyleTag({ content: '.thumb {width:20px}' });
  await assert.rejects(parity, /width: guide 20, product 16/);
  console.log('PASS: slider.thumb in two simulated hosts, 8 rejected mutations. Chromium ' + browser.version());
} finally {
  await browser.close();
}
