// drift.mjs without a browser: the list, the comparison, accepted differences, the report, copies and refusals.
// What a page does is checked by scripts/drift-probe.mjs, with Playwright, in the browser suite.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, realpathSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { compare, exitCode, fill, fromPairs, judge, plan, report, themeOf, wayTo } from '../scripts/drift-core.mjs';
import { copies, extract } from '../scripts/drift-copies.mjs';

const command = fileURLToPath(new URL('../scripts/drift.mjs', import.meta.url));
function folder(t, files = {}) {
  const dir = mkdtempSync(join(tmpdir(), 'drift-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  for (const [name, text] of Object.entries(files)) {
    mkdirSync(join(dir, name, '..'), { recursive: true });
    writeFileSync(join(dir, name), typeof text === 'string' ? text : JSON.stringify(text));
  }
  return dir;
}
const button = (over = {}) => ({ name: 'Save', guide: { selector: '.a' }, product: { selector: '.b' }, ...over });
const list = (over = {}) => ({ guide: 'g.html', product: 'http://localhost:1/app/', controls: [button()], ...over });

test('a list becomes one run per state, theme and width', async (t) => {
  const dir = folder(t);
  const runs = await plan(list({ viewports: [1280, 600] }), dir);
  assert.equal(runs.length, 16);
  assert.deepEqual([...new Set(runs.map((r) => r.state))], ['rest', 'hover', 'focus', 'pressed']);
  assert.deepEqual([...new Set(runs.map((r) => r.theme))], ['light', 'dark']);
  assert.equal(runs[0].guide.url, pathToFileURL(join(dir, 'g.html')).href);
  assert.equal(runs[0].product.url, 'http://localhost:1/app/');
  assert.equal(runs[0].product.selector, '.b');
  const own = button({ states: ['rest'], themes: ['dark'], product: { at: 'settings', selector: '.b' } });
  const [only, ...rest] = await plan(list({ controls: [own] }), dir);
  assert.equal(rest.length, 0);
  assert.equal(only.theme, 'dark');
  assert.equal(only.viewport, 1280);
  assert.equal(only.product.url, 'http://localhost:1/app/settings');
});

test('a list that cannot be used is refused', async (t) => {
  const entry = { control: 'Save', state: 'rest', theme: 'dark', viewport: 1280, property: 'color', guide: 'a', product: 'b' };
  for (const [over, why] of [
    [{ controls: [] }, /names no control/],
    [{ controls: [button({ name: '' })] }, /has no "name"/],
    [{ controls: [button(), button()] }, /two controls are named "Save"/],
    [{ states: [] }, /"states" is no list/],
    [{ themes: 'dark' }, /"themes" is no list/],
    [{ accepted: [entry] }, /gives no reason/],
    [{ accepted: [{ ...entry, reason: ' ' }] }, /gives no reason/],
    [{ accepted: [{ ...entry, state: undefined, reason: 'meant' }] }, /gives no state/],
    [{ accepted: [{ ...entry, theme: undefined, reason: 'meant' }] }, /gives no theme/],
    [{ accepted: [{ ...entry, property: undefined, reason: 'meant' }] }, /gives no property/],
    [{ accepted: [{ ...entry, state: '', theme: '', reason: 'meant' }] }, /gives no state, theme: {"control":"Save"/],
    [{ from: { file: 'none.json', control: {} } }, /no file/],
    [{ from: { control: {} } }, /no file/],
  ])
    await assert.rejects(plan(list(over), folder(t)), why);
});

test('an accepted difference with every field is taken', async (t) => {
  const accepted = [{ control: 'Save', state: 'rest', theme: 'dark', viewport: 1280, property: 'color', guide: 'a', product: 'b', reason: 'meant' }];
  assert.equal((await plan(list({ accepted }), folder(t))).length, 8);
});

test('a side without an address, a selector or a way to its state is not opened, and the others are', async (t) => {
  const dir = folder(t);
  const bare = await plan({ controls: [button({ states: ['rest'], themes: ['light'] })] }, dir);
  assert.equal(bare[0].guide.notOpened, 'the list gives no address');
  const [run] = await plan(list({ controls: [button({ states: ['rest'], product: {} })] }), dir);
  assert.equal(run.product.notOpened, 'the list gives no selector');
  assert.equal(run.guide.notOpened, undefined);
  const unproven = button({ states: ['open'], guide: { selector: '.a', states: { open: { do: [{ click: '#more' }] } } } });
  assert.equal((await plan(list({ controls: [unproven] }), dir))[0].guide.notOpened, '"open" has steps and no "shows", so nothing proves that it opened');
  const runs = await plan(list({ states: ['rest', 'loading'], themes: ['light', 'sepia'] }), dir);
  assert.deepEqual(
    runs.map((r) => r.guide.notOpened),
    [undefined, 'no way to open "loading": say it under "states"', 'no way to set the theme "sepia": say it under "themes"', 'no way to open "loading": say it under "states"'],
  );
});

test('a side can say how it opens a state and sets a theme', () => {
  const side = {
    states: { default: 'rest', open: { do: [{ click: '#more' }], shows: '#menu' }, hover: { selector: '#hover' }, busy: { do: [] } },
    themes: { dark: { set: { 'data-theme': 'dark' } }, night: { colorScheme: 'dark' } },
  };
  assert.deepEqual(wayTo(side, 'pressed'), { act: 'pressed' });
  assert.deepEqual(wayTo(side, 'default'), { act: 'rest' });
  assert.deepEqual(wayTo(side, 'hover'), { selector: '#hover' });
  assert.equal(wayTo(side, 'open').shows, '#menu');
  assert.throws(() => wayTo(side, 'busy'), /steps and no "shows"/);
  assert.deepEqual(themeOf(side, 'light'), { colorScheme: 'light', set: {} });
  assert.deepEqual(themeOf(side, 'dark'), { colorScheme: 'dark', set: { 'data-theme': 'dark' } });
  assert.deepEqual(themeOf(side, 'night'), { colorScheme: 'dark', set: {} });
});

test('a control adds its states and themes to those that all controls share', async (t) => {
  const shared = { at: 'g.html', do: [{ press: 'Enter' }], shows: 'main', states: { open: { selector: '#open' } }, themes: { night: { colorScheme: 'dark' } } };
  const own = { selector: '.a', states: { busy: { selector: '#busy' } }, themes: { sepia: { set: { class: 'sepia' } } } };
  const runs = await plan(
    { guide: shared, product: shared, controls: [{ name: 'Save', states: ['open', 'busy'], themes: ['night', 'sepia'], guide: own, product: own }] },
    folder(t),
  );
  assert.deepEqual(
    runs.map(({ guide }) => [guide.selector, guide.theme.colorScheme, guide.theme.set.class]),
    [
      ['#open', 'dark', undefined],
      ['#busy', 'dark', undefined],
      ['#open', 'light', 'sepia'],
      ['#busy', 'light', 'sepia'],
    ],
  );
  assert.deepEqual([runs[0].guide.before.do, runs[0].guide.before.shows], [[{ press: 'Enter' }], 'main']);
  assert.deepEqual(runs[0].guide.way, { selector: '#open' });
});

test('an existing list is read through a template of one control', async (t) => {
  const control = { name: '{title}', states: '{modes}', guide: { at: 'parts/{id}.html', selector: '#{id}' }, product: { at: '/', selector: '{app.css}' } };
  const items = [{ id: 'chip', title: 'Chip', modes: ['rest'], app: { css: '.chip' } }, { id: 'tag', title: 'Tag', modes: ['rest'] }];
  const dir = folder(t, {
    'parts.json': { design: { parts: items, empty: null, word: 'chip' } },
    'whole.json': items,
    'parts.mjs': `export const parts = ${JSON.stringify({ chip: { title: 'Chip', modes: ['rest'], app: { css: '.chip' } } })}`,
  });
  const from = { file: 'parts.json', items: 'design.parts', control };
  const runs = await plan({ product: 'http://localhost:1/', themes: ['light'], from }, dir);
  assert.deepEqual(runs.map((r) => r.control), ['Chip', 'Tag']);
  assert.equal(runs[0].guide.url, pathToFileURL(join(dir, 'parts/chip.html')).href);
  assert.equal(runs[0].guide.selector, '#chip');
  assert.equal(runs[0].product.selector, '.chip');
  assert.equal(runs[1].product.notOpened, 'the list gives no selector');
  const keyed = { file: 'parts.mjs', items: 'parts', control: { ...control, guide: { at: '{key}.html', selector: 'b' } } };
  const [one] = await plan({ product: 'http://localhost:1/', from: keyed }, dir);
  assert.equal(one.guide.url, pathToFileURL(join(dir, 'chip.html')).href);
  for (const items of ['design.none', 'design.empty', 'design.word'])
    await assert.rejects(plan({ from: { ...from, items } }, dir), new RegExp(`no list at "${items}"`));
  const whole = await plan({ product: 'http://localhost:1/', from: { file: 'whole.json', control } }, dir);
  assert.equal(whole[0].control, 'Chip');
  assert.deepEqual(fill({ a: null, b: true }, {}), { a: null, b: true });
  assert.equal(fill('{a}-{b}', { a: 1 }), undefined);
  assert.deepEqual(fill(['{a}', 2], { a: 1 }), [1, 2]);
});

test('up to five pairs make a list', () => {
  const pair = 'guide.html .btn.primary => http://localhost:1/ main [data-x="a b"]';
  assert.deepEqual(fromPairs([pair], { states: ['rest'] }), {
    states: ['rest'],
    controls: [
      {
        name: 'pair 1 (.btn.primary)',
        guide: { at: 'guide.html', selector: '.btn.primary' },
        product: { at: 'http://localhost:1/', selector: 'main [data-x="a b"]' },
      },
    ],
  });
  assert.deepEqual(fromPairs([pair, pair, pair, pair, pair]).controls.map((c) => c.name.slice(0, 6)), ['pair 1', 'pair 2', 'pair 3', 'pair 4', 'pair 5']);
  assert.throws(() => fromPairs([pair, pair, pair, pair, pair, pair]), /6 pairs: five at most/);
  assert.throws(() => fromPairs(['guide.html .btn']), /write '<guide address>/);
});

const reading = (styles = {}, over = {}) => ({
  width: 160,
  height: 40,
  styles: { color: 'rgb(1, 1, 1)', '::before': 'none', ...styles },
  pixels: {},
  content: { text: 'Save', 'role and name': 'button "Save"' },
  inside: 0,
  ...over,
});

test('every value that differs is named with both values', () => {
  assert.deepEqual(compare(reading(), reading()), []);
  assert.deepEqual(compare(reading(), reading({ color: 'rgb(2, 2, 2)' }, { width: 120.123 })), [
    { property: 'width', guide: '160px', product: '120.12px' },
    { property: 'color', guide: 'rgb(1, 1, 1)', product: 'rgb(2, 2, 2)' },
  ]);
  assert.deepEqual(compare(reading(), reading({}, { content: { text: 'Send', 'role and name': 'link "Save"' } })), [
    { property: 'text', guide: 'Save', product: 'Send' },
    { property: 'role and name', guide: 'button "Save"', product: 'link "Save"' },
  ]);
  const dot = reading({ '::before': '""', '::before color': 'red' });
  assert.deepEqual(compare(dot, reading()), [{ property: '::before', guide: '""', product: 'none' }]);
});

test('one colour in two notations is no difference; two colours in one notation are', () => {
  const at = (color, pixel) => reading({ color }, { pixels: { color: pixel } });
  assert.deepEqual(compare(at('rgb(255, 0, 0)', '255,0,0,255'), at('oklch(0.628 0.2577 29.23)', '255,0,0,255')), []);
  assert.deepEqual(compare(at('oklab(0.628 0.2249 0.1258)', '255,0,0,255'), at('oklch(0.628 0.2577 29.23)', '255,0,0,255')), []);
  assert.equal(compare(at('rgb(255, 0, 0)', '255,0,0,255'), at('oklch(0.6 0.2 29)', '200,0,0,255')).length, 1);
  assert.equal(compare(at('oklch(0.628 0.2577 29.23)', '255,0,0,255'), at('oklch(0.628 0.2578 29.23)', '255,0,0,255')).length, 1);
});

const run = (state, theme, guide, product, over = {}) => ({ control: 'Save', state, theme, viewport: 1280, guide, product, ...over });
const blue = reading({ color: 'blue' });
const red = reading({ color: 'red' });
const entry = { control: 'Save', state: 'hover', theme: 'light', viewport: 1280, property: 'color', guide: 'blue', product: 'red', reason: 'agreed' };

test('an accepted difference stays visible and covers one property in one state', () => {
  const runs = [run('rest', 'light', reading(), reading()), run('hover', 'light', blue, red)];
  const result = judge(runs, [entry]);
  assert.deepEqual([result.differences.length, result.accepted.length, exitCode(result)], [0, 1, 0]);
  const { reason, ...plain } = entry;
  assert.deepEqual(judge([run('hover', 'light', blue, red, { notOpened: '' })]).differences, [plain]);
  assert(report(runs, result).includes('accepted    Save, hover, light, 1280 px: color: guide blue, product red (agreed)'));
  for (const other of [
    run('pressed', 'light', blue, red),
    run('hover', 'dark', blue, red),
    run('hover', 'light', blue, red, { viewport: 600 }),
    run('hover', 'light', blue, red, { control: 'Send' }),
    run('hover', 'light', blue, reading({ color: 'red' }, { height: 44 })),
  ]) {
    const more = judge([...runs, other], [entry]);
    assert.deepEqual([more.differences.length, exitCode(more)], [1, 1]);
    assert.equal(report([...runs, other], more).filter((line) => /^DIFFERS +\w+, \w+, \w+, \d+ px: [\w-]+: guide .+, product .+$/.test(line)).length, 1);
  }
});

test('an accepted difference that no longer applies is reported', () => {
  const equal = [run('hover', 'light', blue, blue)];
  const gone = judge(equal, [entry]);
  assert.deepEqual([gone.differences.length, gone.noLongerApplies.length, exitCode(gone)], [0, 1, 1]);
  assert(report(equal, gone).some((line) => /^OUTDATED +Save, hover, light, 1280 px: color: .*no longer applies$/.test(line)));
  const moved = judge([run('hover', 'light', blue, reading({ color: 'green' }))], [entry]);
  assert.deepEqual([moved.differences.length, moved.noLongerApplies.length], [1, 1]);
  const other = judge([run('hover', 'light', reading({ color: 'green' }), red)], [entry]);
  assert.deepEqual([other.differences.length, other.noLongerApplies.length], [1, 1]);
  // Another state that did not open says nothing about this one.
  const beside = judge([...equal, run('focus', 'light', undefined, undefined, { notOpened: 'gone' })], [entry]);
  assert.deepEqual([beside.noLongerApplies.length, beside.notJudged.length], [1, 0]);
});

test('a state that did not open is said, fails, and leaves its accepted difference unjudged', () => {
  const closed = run('hover', 'light', undefined, undefined, { notOpened: 'product: HTTP 404' });
  const runs = [run('rest', 'light', blue, blue), closed];
  const result = judge(runs, [entry]);
  assert.deepEqual([result.notOpened.length, result.noLongerApplies.length, result.notJudged.length, exitCode(result)], [1, 0, 1, 1]);
  const lines = report(runs, result);
  assert(lines.includes('not opened  Save, hover, light, 1280 px: product: HTTP 404'));
  assert(lines.includes('accepted    Save, hover, light, 1280 px: color: guide blue, product red (agreed); not judged, the state did not open'));
  // One side opened: its reading is not part of the result.
  assert.deepEqual(judge([{ ...closed, guide: blue }]).notOpened, [{ control: 'Save', state: 'hover', theme: 'light', viewport: 1280, notOpened: 'product: HTTP 404' }]);
});

test('a pair that never opened is one line, unless its reasons differ', () => {
  const closed = (state, why) => run(state, 'light', undefined, undefined, { notOpened: why });
  const lines = (runs) => report(runs, judge(runs)).filter((line) => line.startsWith('not opened'));
  assert.deepEqual(lines([closed('rest', 'gone'), closed('hover', 'gone')]), ['not opened  Save, every state: gone']);
  assert.equal(lines([closed('rest', 'gone'), closed('hover', 'covered')]).length, 2);
  assert.equal(lines([run('rest', 'light', blue, blue), closed('hover', 'gone'), closed('focus', 'gone')]).length, 2);
  assert.deepEqual(lines([closed('rest', 'gone')]), ['not opened  Save, every state: gone']);
  assert.deepEqual(lines([closed('rest', 'gone'), { ...closed('rest', 'covered'), control: 'Send' }]), ['not opened  Save, every state: gone', 'not opened  Send, every state: covered']);
});

test('states and themes that look the same are noted and do not fail', () => {
  const runs = [run('hover', 'dark', blue, blue), run('pressed', 'dark', blue, blue), run('hover', 'light', red, blue)];
  const { notes } = judge(runs);
  assert(report(runs, judge(runs)).includes(`note        ${notes[0]}`));
  assert.deepEqual(notes, [
    'Save, dark, 1280 px: hover and pressed look the same (guide and product)',
    'Save, hover, 1280 px: dark and light look the same; was the theme switched? (product)',
  ]);
  assert.equal(exitCode(judge(runs.slice(0, 2))), 0);
  // Once per control is enough for the themes.
  const twice = [run('rest', 'light', blue, red), run('rest', 'dark', blue, blue), run('hover', 'light', red, red), run('hover', 'dark', red, blue)];
  assert.deepEqual(judge(twice).notes.filter((note) => note.includes('theme')), ['Save, rest, 1280 px: light and dark look the same; was the theme switched? (guide)']);
});

test('only the same control at the same width can look the same in two states or themes', () => {
  const notes = (...runs) => judge(runs).notes;
  const rest = run('rest', 'light', blue, blue);
  assert.equal(notes(rest, run('hover', 'light', blue, blue)).length, 1);
  assert.equal(notes(rest, run('rest', 'dark', blue, blue)).length, 1);
  for (const [state, theme] of [['hover', 'light'], ['rest', 'dark']]) {
    assert.deepEqual(notes(rest, run(state, theme, blue, blue, { control: 'Send' })), []);
    assert.deepEqual(notes(rest, run(state, theme, blue, blue, { viewport: 600 })), []);
    for (const size of [{ width: 161 }, { height: 41 }]) {
      const other = reading({ color: 'blue' }, size);
      assert.deepEqual(notes(rest, run(state, theme, other, other)), []);
    }
  }
  // Each control has a first state of its own.
  const send = { control: 'Send' };
  assert.equal(notes(rest, run('hover', 'light', red, red, send), run('hover', 'dark', red, red, send)).length, 1);
});

test('the report ends with what was looked at, and with the counts', () => {
  const closed = run('focus', 'dark', undefined, undefined, { notOpened: 'gone', viewport: 600 });
  const runs = [run('rest', 'light', blue, blue), run('hover', 'light', blue, red), closed];
  const accepted = [entry, { ...entry, state: 'focus', theme: 'dark', viewport: 600 }, { ...entry, state: 'rest' }];
  const end = (copied) => report(runs, judge(runs, accepted), copied).slice(-7);
  assert.deepEqual(end(), [
    '',
    'Looked at: Save',
    '  in rest, hover, focus; light, dark; 1280, 600 px wide',
    'Not looked at: controls, states, themes and widths that the list does not name; what a control does',
    '  copies in the guide: the list names no source files under "copies"',
    '',
    '0 different, 2 accepted, 1 accepted but outdated, 1 not opened',
  ]);
  assert.deepEqual(end({ found: [], leftOut: [], files: { guide: 1, product: 2, skipped: 3 } }).slice(-3), [
    '  copies outside 1 guide and 2 product files; 3 files of other kinds',
    '',
    '0 different, 2 accepted, 1 accepted but outdated, 1 not opened, 0 copies (a copy does not change the exit code)',
  ]);
  const inProduct = [run('rest', 'light', blue, { ...blue, inside: 1 })];
  assert(report(inProduct, judge(inProduct)).includes('  the elements inside Save: 0 in the guide, 1 in the product'));
});

test('the report says what was not looked at', () => {
  const runs = [run('rest', 'light', reading({}, { inside: 2 }), reading())];
  const lines = report(runs, judge(runs));
  assert(lines.some((line) => line.startsWith('Not looked at: controls, states, themes and widths that the list does not name')));
  assert(lines.includes('  the elements inside Save: 2 in the guide, 0 in the product'));
  assert(lines.some((line) => line.includes('the list names no source files under "copies"')));
});

const refuse = (why) => {
  throw Error(why);
};
test('copies: texts, values and formulas that stand in both', (t) => {
  const dir = folder(t, {
    'guide/index.html':
      '<style>.a { --gap: 8px; color: #1D4ED8; width: calc(100% - (2 * 8px)) }</style>\n<p class="one two three">Keep your draft\n safe</p><b>Save draft</b>\n<!-- #abcdef --><path d="M0 0 L9 9 Z">',
    'guide/size.js': 'const h = Math.round(size * 1.4) + "px";\nconst cls = <i className="one two three" title="Opens the whole list">; "#1d4ed8"',
    'guide/logo.png': 'x',
    'guide/LICENSE': '#1d4ed8',
    'app/logo.png': 'x',
    'app/a.css': ':root{--gap:8px}\n.b{color:#1d4ed8;width:calc( 100% - (2*8px) );margin:9px}\n/* #abcdef */',
    'app/b.tsx': '<p>Keep your draft safe</p>; <b>Save draft</b>; <i className="one two three">; Math.round( size * 1.4 ); label("Opens the whole list"); "#1d4ed8"; "M0 0 L9 9 Z"',
  });
  const result = copies({ guide: ['guide'], product: ['app'] }, dir, refuse);
  assert.deepEqual(
    result.found.map(({ kind, text, guide, product }) => [kind, text, guide, product]),
    [
      ['value', '--gap: 8px', 'guide/index.html:1', 'app/a.css:1'],
      ['value', '#1D4ED8', 'guide/index.html:1', 'app/a.css:2'],
      ['formula', 'calc(100% - (2 * 8px))', 'guide/index.html:1', 'app/a.css:2'],
      ['text', 'Keep your draft safe', 'guide/index.html:2', 'app/b.tsx:1'],
      ['formula', 'Math.round(size * 1.4)', 'guide/size.js:1', 'app/b.tsx:1'],
      ['text', 'Opens the whole list', 'guide/size.js:2', 'app/b.tsx:1'],
    ],
  );
  assert.deepEqual(result.files, { guide: 2, product: 2, skipped: 3 });
});

test('copies: a part of a copy is not listed again, and Markdown is read by line and cell', () => {
  const kinds = (source, extension) => extract(source, extension).map(({ kind, text }) => [kind, text]);
  assert.deepEqual(kinds('| Gap | One step between two things |\n# Save the draft first', '.md'), [
    ['text', 'One step between two things'],
    ['text', 'Save the draft first'],
  ]);
  assert.deepEqual(kinds('| Gap | One step between two things |', '.css'), []);
  assert.deepEqual(kinds('a { width: calc(1px + ', '.css'), []);
  assert.deepEqual(kinds('Save the draft\nOpens the whole list', '.md').map(([, text]) => text), ['Save the draft', 'Opens the whole list']);
  for (const mark of ['# ', '> ', '* ', '- ', '1. ', '> - '])
    assert.deepEqual(kinds(`${mark}Save the 2 drafts first`, '.md'), [['text', 'Save the 2 drafts first']]);
});

test('copies: every kind of file that is named is read', (t) => {
  const files = ['a.html', 'a.css', 'a.scss', 'a.less', 'a.js', 'a.mjs', 'a.jsx', 'a.ts', 'a.tsx', 'a.vue', 'a.svelte', 'a.astro', 'a.json', 'a.md', 'a.mdx'];
  const dir = folder(t, { 'p.css': 'a{color:#123456}', ...Object.fromEntries(files.map((name) => [name, '"#123456"'])) });
  for (const name of files) assert.equal(copies({ guide: [name], product: ['p.css'] }, dir, refuse).found.length, 1, name);
});

test('copies: every form of a formula, a colour and a quoted text', () => {
  const kinds = (source) => extract(source, '.js').map(({ kind, text }) => [kind, text]);
  for (const text of ['Math.max(a, 2)', 'calc(1px + 2px)', 'clamp(1px, 2vw, 3px)', 'min(1px, 2vw)', 'max(1px, 2vw)', 'color-mix(in oklab, red, blue)'])
    assert.deepEqual(kinds(` ${text};`), [['formula', text]]);
  for (const text of ['#abc', '#abcd', '#aabbcc', '#aabbccdd', 'rgb(1 2 3)', 'rgba(1, 2, 3, 0.5)', 'hsl(1 2% 3%)', 'hsla(1, 2%, 3%, 0.5)', 'hwb(1 2% 3%)', 'lab(1 2 3)', 'lch(1 2 3)', 'oklab(1 2 3)', 'oklch(1 2 3)', 'color(srgb 1 0 0)'])
    assert.deepEqual(kinds(` ${text};`), [['value', text]]);
  assert.deepEqual(kinds(' #abcde; #abc-d; recalc(1); xrgb(1 2 3)'), []);
  for (const text of ['#12345678', '#123']) assert.deepEqual(kinds(` ${text};`), [['value', text]]);
  assert.deepEqual(kinds(' $min(1); a-max(1); my-rgb(1 2 3); a max; (b)'), []);
  assert.deepEqual(kinds(' rgb(calc(1) 2 3); rgb(1 2 3) + b)'), [['formula', 'calc(1)'], ['value', 'rgb(1 2 3)']]);
  assert.deepEqual(kinds('--a-b : 1px; .button--main:hover { }'), [['value', '--a-b : 1px']]);
  for (const quote of ['"', "'", '`']) assert.deepEqual(kinds(`${quote}Opens the list${quote}`), [['text', 'Opens the list']]);
});

test('copies: what is a text', () => {
  const texts = (source) => extract(source, '.jsx').map(({ text }) => text);
  for (const end of ['.', ',', ':', ';', '!', '?', '…']) assert.deepEqual(texts(`"Opens the list${end}"`), [`Opens the list${end}`]);
  for (const text of ["We don't stop", 'We don’t stop', 'A well-known list', 'Ein scho\u0308ner Tag']) assert.deepEqual(texts(`"${text}"`), [text]);
  assert.deepEqual(texts('"1a 2b 3c"; "M0 0 L9"'), []);
  assert.deepEqual(texts("'It\\'s the first one'"), ["It\\'s the first one"]);
  assert.deepEqual(texts("a don't\none two three 'x'"), []);
  assert.deepEqual(texts('if (a > b) return <p>Opens the list</p>'), ['Opens the list']);
  assert.deepEqual(texts('a => { one two three < b'), []);
  assert.deepEqual(texts('a => b } one two three < b'), []);
  for (const name of ['class="', 'class ="', 'class= "', 'className={"', 'className={ "', 'className= {"']) assert.deepEqual(texts(`<i ${name}one two three"`), [], name);
  assert.deepEqual(texts('<i class="a" title="Opens the list"'), ['Opens the list']);
});

test('copies: a comment is not read, and the lines after it keep their numbers', () => {
  for (const [open, close] of [['/*', '*/'], ['<!--', '-->']])
    assert.deepEqual(
      extract(`${open} #abcdef\n */ ${close}\n--x: ${open} a ${close} 1px; ${open} #abcdef ${close}`, '.css').map(({ text, line }) => [text, line]),
      [['--x: 1px', 3]],
    );
  assert.equal(extract('\n#123456', '.css')[0].line, 2);
});

test('copies: a text or a declaration covers what is in it', (t) => {
  const dir = folder(t, {
    'g.html': '<p>Use the accent #123456</p><i title="Not the other #654321"><i title="#abcdef is the text">',
    'G.MD': '- Fill the page #fedcba',
    'p.html': '<p>Use the accent #123456</p><i title="Not the other #654321"><i title="#abcdef is the text"><p>Fill the page #fedcba</p><b>USE THE ACCENT</b>',
    'h.html': '<p>Use the accent</p>',
  });
  assert.deepEqual(
    copies({ guide: ['g.html', 'G.MD', 'h.html'], product: ['p.html'] }, dir, refuse).found.map((c) => c.text),
    ['Use the accent #123456', 'Not the other #654321', '#abcdef is the text', 'Fill the page #fedcba'],
  );
});

test('copies: a declaration covers the colour in it', (t) => {
  const dir = folder(t, { 'g.css': 'a{--x: #123456}', 'p.css': 'b{--x:#123456;color:#123456}' });
  const { found } = copies({ guide: ['g.css'], product: ['p.css'] }, dir, refuse);
  assert.deepEqual(found.map((c) => c.text), ['--x: #123456']);
});

test('copies: a record is left out with its reason, by text or by file', (t) => {
  const dir = folder(t, { 'g/a.html': '<p>As it was then</p>', 'g/old.html': '<p>Another old text</p>', 'p.html': '<p>As it was then</p><p>Another old text</p>' });
  const sources = { guide: ['g'], product: ['p.html'] };
  assert.equal(copies(sources, dir, refuse).found.length, 2);
  const byText = copies({ ...sources, records: [{ text: 'As it was then', reason: 'history' }] }, dir, refuse);
  assert.deepEqual(byText.found.map((c) => c.text), ['Another old text']);
  assert.deepEqual(byText.leftOut, [{ text: 'As it was then', reason: 'history', count: 1 }]);
  const byFile = copies({ ...sources, records: [{ file: 'g/old.html', reason: 'release 1' }] }, dir, refuse);
  assert.deepEqual(byFile.found.map((c) => c.text), ['As it was then']);
  const runs = [run('rest', 'light', blue, blue)];
  const lines = report(runs, judge(runs), byFile);
  assert(lines.includes('left out    1 copies, a record: g/old.html (release 1)'));
  assert(lines.includes('COPY        text: As it was then (guide g/a.html:1, product p.html:1)'));
  for (const record of [{ text: 'As it was then' }, { text: 'As it was then', reason: ' ' }, { reason: 'history' }])
    assert.throws(() => copies({ ...sources, records: [record] }, dir, refuse), new RegExp(`a record needs .*${JSON.stringify(record)}`));
  assert(report(runs, judge(runs), byText).includes('left out    1 copies, a record: As it was then (history)'));
});

test('copies: a guide inside the product is not its own copy; nothing to read is refused', (t) => {
  const dir = folder(t, {
    'src/guide/a.html': '<p>Only the guide says</p>',
    'src/b.html': '<p>x</p>',
    'src/node_modules/c.html': '<p>Only the guide says</p>',
    'src/.cache/d.html': '<p>Only the guide says</p>',
    'src/logo.png': 'x',
  });
  assert.deepEqual(copies({ guide: ['src/guide'], product: ['src'] }, dir, refuse).found, []);
  assert.throws(() => copies({ guide: ['src/logo.png'], product: ['src'] }, dir, refuse), /no guide file to read/);
  assert.throws(() => copies({ guide: ['src/guide'], product: [] }, dir, refuse), /no product file to read/);
  assert.throws(() => copies({ product: ['src'] }, dir, refuse), /no guide file to read/);
  assert.throws(() => copies({ guide: ['none'], product: ['src'] }, dir, refuse), /no file or folder none/);
  assert.throws(() => copies({ guide: ['src/guide'], product: ['none'] }, dir, refuse), /no file or folder none/);
});

test('the command refuses wrong arguments with exit code 2, before it looks for a browser', (t) => {
  const from = { file: 'parts.json', control: { name: '{title}', guide: { selector: '.a' }, product: { selector: '.b' } } };
  const dir = folder(t, {
    'ok.json': list(),
    'broken.json': '{',
    'copies.json': list({ copies: { guide: ['none'], product: ['ok.json'] } }),
    // Its files are looked for beside the list.
    'design/list.json': list({ from }),
    'design/parts.json': [{ title: 'Chip' }],
  });
  const pair = 'g.html .a => p.html .b';
  for (const [args, why] of [
    [[], /give one list, or pairs/],
    [['ok.json', 'ok.json'], /give one list, or pairs/],
    [['ok.json', '--pair', pair], /give one list, or pairs/],
    [['ok.json', '--states', 'rest'], /--states goes with --pair/],
    [['ok.json', '--timeout', 'soon'], /is no number of milliseconds/],
    [['ok.json', '--timeout', '0'], /is no number of milliseconds/],
    [['ok.json', '--timeout', '1'], /no Playwright in /],
    [['ok.json', '--nonsense'], /nonsense/],
    [['ok.json', '--engine', 'opera'], /no engine "opera"/],
    [['broken.json'], /the list: /],
    [['none.json'], /the list: /],
    [['copies.json'], /no file or folder none/],
    [['design/list.json'], /no Playwright in /],
    [Array(6).fill(['--pair', pair]).flat(), /five at most/],
    [['ok.json'], new RegExp(`no Playwright in ${realpathSync(dir)}: run this in the project`)],
    [['--pair', pair], /no Playwright in /],
  ]) {
    const r = spawnSync(process.execPath, [command, ...args], { cwd: dir, encoding: 'utf8', env: { ...process.env, NODE_PATH: '' } });
    assert.equal(r.status, 2, args.join(' ') + r.stderr);
    assert.match(r.stderr, why);
    assert.match(r.stderr, /^usage: node drift\.mjs .+\n +\[--playwright .+\n +with --pair also .+\n$/m);
  }
  // Something that breaks is no difference either.
  writeFileSync(join(dir, 'crash.mjs'), "throw Error('the project broke')");
  writeFileSync(join(dir, 'crash.json'), JSON.stringify(list({ from: { file: 'crash.mjs', control: {} } })));
  const r = spawnSync(process.execPath, [command, 'crash.json'], { cwd: dir, encoding: 'utf8' });
  assert.equal(r.status, 2);
  assert.match(r.stderr, /the project broke\n +at .*crash\.mjs/);
  assert.doesNotMatch(r.stderr, /usage/);
});

test('Playwright comes from the project, and a browser that does not start is exit code 2', (t) => {
  const broken = "exports.chromium = exports.firefox = exports.webkit = { launch: async () => { throw Error('nothing installed here') } }";
  for (const id of ['playwright', 'playwright-core', '@playwright/test']) {
    const dir = folder(t, { 'ok.json': list(), [`tool/node_modules/${id}/index.js`]: broken });
    for (const [cwd, args] of [
      [dir, ['ok.json', '--playwright', 'tool']],
      [join(dir, 'tool'), ['../ok.json']],
    ]) {
      const r = spawnSync(process.execPath, [command, ...args], { cwd, encoding: 'utf8' });
      assert.equal(r.status, 2, r.stderr);
      assert.match(r.stderr, /^chromium does not start: nothing installed here/);
    }
    for (const engine of ['chromium', 'firefox', 'webkit']) {
      const r = spawnSync(process.execPath, [command, 'ok.json', '--playwright', 'tool', '--engine', engine], { cwd: dir, encoding: 'utf8' });
      assert.match(r.stderr, new RegExp(`^${engine} does not start: nothing installed here`));
    }
  }
});
