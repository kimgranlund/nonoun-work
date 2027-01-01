import './node-version.mjs';
// Optional browser check. Run with a scratch Playwright project or import probeHost in a fixture.
import assert from 'node:assert/strict';
import { existsSync, readFileSync, realpathSync } from 'node:fs';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const geometry = [
  'width', 'height', 'font-size',
  ...['top', 'right', 'bottom', 'left'].flatMap(side => ['padding-' + side, 'border-' + side + '-width']),
  ...['top-left', 'top-right', 'bottom-left', 'bottom-right'].map(corner => 'border-' + corner + '-radius'),
];

const keys = ['selector', 'state', 'match', 'within', 'styles', 'allow', 'token', 'code'];

// Supply trusted, self-contained markup and CSS, in production order. Each observation starts fresh.
export async function probeHost(page, { css, html, checks }) {
  assert(typeof css === 'string' && html && Array.isArray(checks) && checks.length, 'Missing host fixture');
  const findings = [];
  for (const check of checks) {
    const { selector, state = 'rest', match, within, styles = {}, allow = [], token } = check;
    const unknown = Object.keys(check).filter(key => !keys.includes(key));
    assert(!unknown.length, 'Unknown check option ' + unknown);
    assert(['rest', 'hover', 'focus', 'focus-hover', 'disabled-hover'].includes(state), 'Unknown state');
    assert(Object.keys(styles).length || match || within || token, 'Empty host check');
    assert(allow.every(key => match && geometry.includes(key)), 'Unknown geometry exception');
    await page.mouse.move(-1, -1);
    await page.setContent(`<!doctype html><style>${css}</style><body>${html}</body>`);
    await page.evaluate(() => document.fonts.ready.then(() => true));
    const target = page.locator(selector);
    assert.equal(await target.count(), 1, 'Expected one host target ' + selector);
    if (state.startsWith('focus')) await page.keyboard.press('Tab');
    if (state.endsWith('hover')) await target.hover({ timeout: 3000 });

    const result = await target.evaluate((el, { check, state, geometry }) => {
      const { selector, match, within, styles = {}, allow = [], token } = check;
      const results = [];
      function compare(code, property, expected, actual) {
        if (expected !== actual) results.push({ code, selector, state, property, expected, actual });
      }
      function peer(key) {
        const all = document.querySelectorAll(key);
        if (all.length !== 1 || all[0] === el) throw Error('Expected one distinct element ' + key);
        return all[0];
      }
      const style = getComputedStyle(el);
      const box = el.getBoundingClientRect();
      const read = key => style.getPropertyValue(key);
      compare('host-state', 'rendered', true, box.width > 0 && box.height > 0 && el.checkVisibility({ visibilityProperty: true, opacityProperty: true }));
      compare('host-state', ':hover', state.endsWith('hover'), el.matches(':hover'));
      compare('host-state', ':focus-visible', state.startsWith('focus'), el.matches(':focus-visible'));
      const disabled = el.matches(':disabled,[disabled],[aria-disabled="true"]');
      if (state !== 'rest') compare('host-state', 'disabled', state === 'disabled-hover', disabled);
      for (const [key, expected] of Object.entries(styles)) {
        compare(check.code ?? 'host-style', key, expected, read(key));
      }
      if (match) {
        const other = peer(match);
        const reference = other.getBoundingClientRect();
        const refStyle = getComputedStyle(other);
        for (const key of geometry) {
          if (allow.includes(key)) continue;
          if (key === 'width' || key === 'height') {
            // Equal grid tracks can differ by a fraction of a pixel.
            if (Math.abs(reference[key] - box[key]) > 0.5) compare('host-geometry', key, reference[key], box[key]);
          }
          else compare('host-geometry', key, refStyle.getPropertyValue(key), read(key));
        }
      }
      if (within) {
        const panel = peer(within);
        if (!panel.contains(el)) throw Error('Wrong container ' + within);
        const left = panel.getBoundingClientRect().left + panel.clientLeft;
        compare('host-overflow', 'panel scroll excess', 0, Math.max(0, panel.scrollWidth - panel.clientWidth));
        compare('host-overflow', 'content scroll excess', 0, Math.max(0, el.scrollWidth - el.clientWidth));
        const excess = Math.max(0, left - box.left, box.right - left - panel.clientWidth);
        if (excess > 0.5) compare('host-overflow', 'outside panel (px)', 0, excess);
      }
      if (token) {
        const { owner, name, value, property } = token;
        const source = el.closest(owner);
        if (!source || !name.startsWith('--') || !value || !property) throw Error('Invalid token or owner');
        const saved = source.getAttribute('style');
        const before = read(property);
        if (before === value) throw Error('Choose a distinct computed sentinel');
        try {
          source.style.setProperty(name, value);
          compare('host-token', property, value, read(property));
        } finally {
          if (saved === null) source.removeAttribute('style');
          else source.setAttribute('style', saved);
        }
        compare('host-token', property, before, read(property));
      }
      return results;
    }, { check, state, geometry });
    findings.push(...result);
  }
  return findings;
}

async function selfTest(page) {
  const kit = ['styles/reset', 'styles/tokens', 'components/button/button']
    .map(file => readFileSync(new URL('../kit/' + file + '.css', import.meta.url), 'utf8')).join('\n');
  const html = `
    <main>
      <section id="panel">
        <div class="row">
          <ui-button id="save" class="stretch" tabindex="0">Save preferences</ui-button>
          <ui-button id="off" disabled>Save preferences</ui-button>
        </div>
      </section>
      <section id="wide">
        <div class="row">
          <ui-button id="peer">Save preferences</ui-button>
          <ui-button id="large">Save preferences</ui-button>
        </div>
      </section>
      <div data-material="lit">
        <ui-button id="outer">Save preferences</ui-button>
        <div data-material="flat"><ui-button id="inner">Save preferences</ui-button></div>
      </div>
      <div data-material="flat">
        <div data-material="lit"><ui-button id="reverse">Save preferences</ui-button></div>
      </div>
    </main>
    <aside><ui-button class="stretch" id="outside">Save</ui-button></aside>`;
  const host = `
    @layer base { ui-button { padding: 0; background: transparent; } }
    @layer utilities { aside .stretch { width: 101px; padding-inline: 5px; } }
    main {
      --button-face: #123;
      --button-face-hover: #345;
      --button-face-disabled: #678;
      --colors-focus-ring: #abc;
    }
    #large { --button-height: 40px; }
    section { container-type: inline-size; }
    #panel { width: 210px; }
    #wide { width: 600px; }
    [data-material="lit"] { --button-ink: #fed; }
    [data-material="flat"] { --button-ink: #456; }
    .row { display: flex; gap: 8px; }
    @container (width < 240px) { .row { flex-direction: column; align-items: start; } }
    @scope ([data-material="lit"]) to ([data-material="flat"]) {
      ui-button { --button-face: #def; }
    }`;
  const face = 'background-color';
  const base = 'rgb(17, 34, 51)';
  const hover = 'rgb(51, 68, 85)';
  const lit = 'rgb(221, 238, 255)';
  const ring = { 'outline-style': 'solid', 'outline-color': 'rgb(170, 187, 204)', 'outline-width': '2px' };
  // The kit's own sizes at its default font size. A peer on the same page moves with a rule that hits every button.
  const size = { height: '32px', 'font-size': '14px', 'padding-left': '12px', 'padding-right': '12px', 'border-top-width': '0px', 'border-top-left-radius': '8px' };
  const save = { selector: '#save', match: '#peer', styles: { [face]: base }, within: '#panel' };
  const cases = {
    rest: { ...save, styles: { [face]: base, ...size }, token: { owner: 'main', name: '--button-face', value: 'rgb(9, 17, 23)', property: face } },
    hover: { ...save, state: 'hover', styles: { [face]: hover, 'outline-style': 'none' } },
    focus: { ...save, state: 'focus', styles: { [face]: base, ...ring } },
    both: { ...save, state: 'focus-hover', styles: { [face]: hover, ...ring } },
    off: { selector: '#off', state: 'disabled-hover', styles: { [face]: 'rgb(102, 119, 136)' }, match: '#peer' },
    large: { selector: '#large', match: '#peer', allow: ['height'], styles: { height: '40px' } },
    outer: { selector: '#outer', styles: { [face]: lit, color: 'rgb(255, 238, 221)' } },
    inner: { selector: '#inner', styles: { [face]: base, color: 'rgb(68, 85, 102)' }, code: 'host-leak' },
    reverse: { selector: '#reverse', styles: { [face]: lit, color: 'rgb(255, 238, 221)' } },
    outside: { selector: '#outside', styles: { width: '101px', 'padding-left': '5px' } },
    narrow: { selector: '#panel .row', styles: { 'flex-direction': 'column' }, within: '#panel' },
    wide: { selector: '#wide .row', styles: { 'flex-direction': 'row' }, within: '#wide' },
  };
  const checks = Object.values(cases);
  const run = (rules, checks) => probeHost(page, { css: kit + '\n' + rules, html, checks });
  assert.deepEqual(await run(host, checks), []);
  // One mutation at a time, with a specific witness. A different failure cannot stand in.
  const faults = [
    ['unlayered reset', host + 'ui-button { background: transparent }', cases.rest, 'host-style', face],
    ['padding reset on every button', host + 'ui-button { padding: 0 }', cases.rest, 'host-style', 'padding-left'],
    ['radius reset on every button', host + 'ui-button { border-radius: 0 }', cases.rest, 'host-style', 'border-top-left-radius'],
    ['border on every button', host + 'ui-button { border: 1px solid }', cases.rest, 'host-style', 'border-top-width'],
    ['font size on every button', host + 'ui-button { font-size: 20px }', cases.rest, 'host-style', 'font-size'],
    ['utility collision', host.replace('aside .stretch', '.stretch'), cases.rest, 'host-geometry', 'width'],
    ['utility below the recipe', host.replace('@layer utilities', '@layer base'), cases.outside, 'host-style', 'padding-left'],
    ['material leak', host.replace(' to ([data-material="flat"])', ''), cases.inner, 'host-leak', face],
    ['inherited ink', host.replace('--button-ink: #456;', ''), cases.inner, 'host-leak', 'color'],
    ['viewport query', host.replace('@container', '@media'), cases.narrow, 'host-style', 'flex-direction'],
    ['panel overflow', host + '.row { min-width: 300px }', cases.narrow, 'host-overflow', 'panel scroll excess'],
    ['hover ring', host + '#save:hover { outline: solid }', cases.hover, 'host-style', 'outline-style'],
    ['missing focus', host + '#save:focus-visible { outline: none }', cases.focus, 'host-style', 'outline-style'],
    ['hover hides focus', host + '#save:hover { outline: none }', cases.both, 'host-style', 'outline-style'],
    ['disabled hover', host + '#off:hover { background: #345 }', cases.off, 'host-style', face],
    ['extra variant padding', host + '#large { padding-left: 77px }', cases.large, 'host-geometry', 'padding-left'],
    ['extra variant font size', host + '#large { font-size: 20px }', cases.large, 'host-geometry', 'font-size'],
    ['extra variant border', host + '#large { border-left: 3px solid }', cases.large, 'host-geometry', 'border-left-width'],
    ['invisible control', host + '#save { opacity: 0 }', cases.rest, 'host-state', 'rendered'],
    ['enabled control in a disabled check', host, { ...save, state: 'disabled-hover' }, 'host-state', 'disabled'],
    ['clipped label', host + '#save { width: 40px; overflow: hidden }', cases.rest, 'host-overflow', 'content scroll excess'],
    ['outside the panel', host + '#save { position: relative; left: -30px }', cases.rest, 'host-overflow', 'outside panel (px)'],
    ['Tab misses target', host + '#save { visibility: hidden }', cases.focus, 'host-state', ':focus-visible'],
    ['equal literal', host + '#save { background: #123 }', cases.rest, 'host-token', face],
  ];
  for (const [label, rules, check, code, property] of faults) {
    const errors = await run(rules, [check]);
    assert(errors.some(item => item.code === code && item.property === property), label + ': ' + JSON.stringify(errors));
    if (label === 'viewport query') assert(errors.some(item => item.code === 'host-overflow'), 'Narrow panel still fit');
    if (label === 'equal literal') assert.deepEqual(errors.map(item => item.code), ['host-token']);
  }
  // A mistake in the check itself is refused. It must never read as a pass.
  const token = { owner: 'main', name: '--button-face', value: 'rgb(9, 17, 23)', property: face };
  const refused = [
    [{ selector: '#save', within: '#panel', style: { [face]: base } }, /Unknown check option style/],
    [{ ...save, state: 'pressed' }, /Unknown state/],
    [{ selector: '#save' }, /Empty host check/],
    [{ ...save, allow: ['margin'] }, /Unknown geometry exception/],
    [{ ...save, selector: 'ui-button' }, /Expected one host target/],
    [{ ...save, match: '#save' }, /Expected one distinct element/],
    [{ ...save, match: 'ui-button' }, /Expected one distinct element/],
    [{ ...save, within: '#wide' }, /Wrong container/],
    [{ ...save, token: { ...token, owner: '#wide' } }, /Invalid token or owner/],
    [{ ...save, token: { ...token, value: base } }, /Choose a distinct computed sentinel/],
  ];
  for (const [check, message] of refused) await assert.rejects(run(host, [check]), message);
  await assert.rejects(run(host, []), /Missing host fixture/);
  const thirds = '.grid { display: grid; grid-template-columns: repeat(3, 1fr); width: 1000px }';
  const grid = '<div class="grid"><ui-button id="a">A</ui-button><ui-button id="b">A</ui-button><ui-button id="c">A</ui-button></div>';
  for (const selector of ['#b', '#c'])
    assert.deepEqual(await probeHost(page, { css: kit + thirds, html: grid, checks: [{ selector, match: '#a' }] }), []);
  console.log(`ok: ${checks.length} host checks and ${faults.length} broken controls in Chromium, ${refused.length + 1} bad fixtures refused`);
}

const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } };
if (isMain()) {
  let browser;
  try {
    const scratch = process.argv[2] || process.env.PW;
    if (!scratch) throw Error('Usage: node scripts/probe-hosts.mjs <scratch>');
    const project = resolve(scratch);
    if (!existsSync(resolve(project, 'node_modules/playwright'))) throw Error('Missing scratch Playwright');
    const { chromium } = createRequire(resolve(project, 'package.json'))('playwright');
    browser = await chromium.launch();
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, reducedMotion: 'reduce' });
    await selfTest(page);
  } catch (error) {
    console.error(error);
    process.exitCode = browser ? 1 : 2;
  } finally {
    await browser?.close();
  }
}
