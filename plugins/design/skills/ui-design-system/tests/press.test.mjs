// press.mjs without a browser: the keys, what counts as a reaction, the verdict, the report and refusals.
// What a page does is checked by scripts/press-probe.mjs, with Playwright, in the browser suite.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { attempts, exitCode, moved, reaction, report, shape, verdict } from '../scripts/press-core.mjs';

const command = fileURLToPath(new URL('../scripts/press.mjs', import.meta.url));
const quiet = { places: [], requests: [] };
const reading = (over = {}) => ({ places: { 0: '<html>\n', '0/1': '<p id="x">\nold' }, scrolled: {}, url: 'u', bare: false, focus: '0/1', focused: '<p>', near: false, tree: 't', ...over });
const what = (over, { noise = quiet, attempt = 'click' } = {}) => reaction(reading(), reading(over), noise, attempt);

test('each kind of control gets its own keys', () => {
  const keys = (kind) => attempts({ kind }, 'keyboard').join(' ');
  for (const [kind, wanted] of [
    ['a', 'Enter'],
    ['link', 'Enter'],
    ['checkbox', 'Space'],
    ['switch', 'Space'],
    ['radio', 'Space ArrowDown'],
    ['range', 'ArrowRight ArrowLeft'],
    ['slider', 'ArrowRight ArrowLeft'],
    ['spinbutton', 'ArrowUp ArrowDown'],
    ['combobox', 'ArrowDown Enter Space'],
    ['picker', 'ArrowDown'],
    ['text', '1 Delete'],
    ['button', 'Enter Space'],
    ['tab', 'Enter Space'],
  ])
    assert.equal(keys(kind), wanted, kind);
  assert.deepEqual(attempts({ kind: 'button' }, 'pointer'), ['click']);
  assert.deepEqual(attempts({ kind: 'range' }, 'pointer'), ['drag right', 'drag left']);
  assert.deepEqual(attempts({ kind: 'slider' }, 'pointer'), ['drag right', 'drag left']);
});

test('a reaction is a change of the page, the address, the focus, the accessibility tree or the scroll position', () => {
  assert.equal(what({}), undefined);
  assert.equal(what({ places: { 0: '<html>\n', '0/1': '<p id="x">\nnew' } }), 'the page changed at <p id="x">');
  assert.equal(what({ places: { 0: '<html>\n' } }), 'the page changed at <p id="x">');
  assert.equal(what({ places: { ...reading().places, '0/2': '<hr>\n' } }), 'the page changed at <hr>');
  assert.equal(what({ places: { ...reading().places, '0/2': `<${'x'.repeat(200)}>` } }).length, 'the page changed at '.length + 90);
  assert.equal(what({ url: 'v' }), 'the address changed to v');
  assert.equal(what({ focus: '0/2' }), 'the focus moved to <p>');
  assert.equal(what({ focus: '0/2', near: true }), undefined);
  assert.equal(what({ tree: 's' }), 'the accessibility tree changed');
  assert.equal(what({ scrolled: { 0: '9 0' } }), 'the page scrolled');
  assert.equal(what({ scrolled: { 0: '9 0' } }, { attempt: 'Enter' }), 'the page scrolled');
  assert.equal(what({ scrolled: { 0: '9 0' } }, { attempt: 'Space' }), undefined);
  assert.equal(what({ scrolled: { 0: '9 0' }, bare: true }), undefined);
});

test('what changes without a press is no reaction', () => {
  assert.equal(what({ places: { 0: '<html>\n', '0/1': '<p id="x">\nnew' } }, { noise: { places: ['0/1'] } }), undefined);
  assert.equal(what({ tree: 's' }, { noise: { places: [], tree: true, shape: true } }), undefined);
  const clock = (text) => `- button "a: ${text}" [expanded]\n- paragraph: at ${text}\n- text: "${text}"`;
  assert.equal(shape(clock('1')), '- button [expanded]\n- paragraph\n- text');
  const tree = (after, noise) => reaction(reading({ tree: clock('1') }), reading({ tree: after }), { places: [], ...noise }, 'click');
  assert.equal(tree(clock('2'), { tree: true }), undefined);
  assert.equal(tree(clock('2') + '\n- text: more', { tree: true }), 'the accessibility tree changed');
  assert.equal(tree(clock('2') + '\n- text: more', { tree: true, shape: true }), undefined);
  assert.deepEqual(moved({ a: 1, b: 1 }, { a: 2, c: 1 }, ['b']), ['a', 'c']);
});

test('the verdict', () => {
  const plain = {};
  const off = { says: 'disabled' };
  for (const [control, tried, wanted] of [
    [plain, {}, ['nothing changed', undefined]],
    [plain, { why: 'it does not take the focus' }, ['nothing changed', 'it does not take the focus']],
    [plain, { reacted: 'x' }, ['reacted', 'x']],
    [plain, { failed: 'x' }, ['not tried', 'x']],
    [plain, { why: 'out of sight' }, ['no verdict', 'out of sight until it has the focus']],
    [off, { looksSame: true }, ['refuses', 'disabled, and it looks the same without that']],
    [off, { looksSame: false }, ['no verdict', 'disabled, and it shows']],
    [off, { looksSame: true, reacted: 'x' }, ['reacted', 'x']],
    [{ chosen: 'aria-current' }, {}, ['no verdict', 'aria-current: it is chosen already']],
    [{ marked: true }, {}, ['illustration only', 'marked in the page']],
    [{ marked: true, ...off }, { looksSame: true }, ['illustration only', 'marked in the page']],
    [{ marked: true }, { reacted: 'x' }, ['reacted', 'x; it is marked as an illustration']],
    [{ marked: true }, { failed: 'x' }, ['not tried', 'x']],
    [off, { failed: 'x', reacted: 'y' }, ['reacted', 'y']],
  ])
    assert.deepEqual(verdict(control, tried), wanted);
});

test('the exit code', () => {
  const code = (label) => exitCode([{ results: [{ class: 'reacted' }, { class: label }] }]);
  for (const label of ['nothing changed', 'refuses', 'not tried']) assert.equal(code(label), 1, label);
  for (const label of ['no verdict', 'illustration only', 'reacted']) assert.equal(code(label), 0, label);
});

test('the report says what happened, what a reaction does not prove, and what was not looked at', () => {
  const result = (control, how, label, why) => ({ control, how, class: label, why });
  const lines = report(
    [
      {
        address: 'a.html',
        hidden: 2,
        frames: 1,
        noise: ['<p id="clock">', 'GET http://x/'],
        tree: 'the tree was not compared',
        results: [
          result('1. a', 'pointer', 'reacted', 'x'),
          result('1. a', 'keyboard', 'reacted', 'Enter: x'),
          result('2. b', 'pointer', 'nothing changed'),
          result('2. b', 'keyboard', 'nothing changed'),
        ],
      },
      { address: 'b.html', hidden: 1, results: [{ control: 'the page', class: 'not tried', why: 'HTTP 404' }] },
    ],
    { width: 600 },
  );
  assert.deepEqual(lines, [
    'a.html',
    '  nothing changed   2. b, pointer and keyboard',
    '  reacted           1. a, pointer: x',
    '  reacted           1. a, keyboard: Enter: x',
    'b.html',
    '  not tried         the page, every input: HTTP 404',
    '',
    'By control and input: 2 nothing changed, 0 refuses, 1 not tried, 0 no verdict, 0 illustration only, 2 reacted',
    'A reaction is no proof of the right reaction. Look at what each control did.',
    'Not looked at: 3 hidden controls, 1 frames, what appears only after a press, other themes and any width but 600 px,',
    '  other keys, touch, and controls without a native element, a role, an onclick or a hand cursor',
    '  a.html: 2 things that change without a press, such as <p id="clock">',
    '  a.html: the tree was not compared',
  ]);
});

test('the command refuses wrong arguments with exit code 2', (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'press-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const side = { selector: '.a' };
  const list = (over) => JSON.stringify({ guide: 'g.html', product: 'p.html', controls: [{ name: 'A', guide: side, product: side }], ...over });
  mkdirSync(join(dir, 'design'));
  writeFileSync(join(dir, 'design/ok.json'), list());
  writeFileSync(join(dir, 'broken.json'), '{');
  writeFileSync(join(dir, 'lost.json'), list({ guide: undefined }));
  for (const [args, why] of [
    [[], /^give an address or a list/],
    [['a.html', '--nonsense'], /nonsense/],
    [['a.html', '--width', 'wide'], /^--width "wide" is no number above 0/],
    [['a.html', '--wait', '0'], /^--wait "0" is no number above 0/],
    [['a.html', '--timeout', 'x'], /^--timeout "x" is no number above 0/],
    [['a.html', '--engine', 'opera'], /^no engine "opera"/],
    [['broken.json'], /^the list: /],
    [['none.json'], /^the list: ENOENT/],
    [['lost.json'], /^the list: A: guide: the list gives no address/],
    [['design/ok.json'], /^no Playwright in /],
    [['a.html'], /^no Playwright in /],
    [['a.html', '--engine', 'firefox'], /^no Playwright in /],
    [['a.html', '--engine', 'webkit'], /^no Playwright in /],
  ]) {
    const r = spawnSync(process.execPath, [command, ...args], { cwd: dir, encoding: 'utf8', env: { ...process.env, NODE_PATH: '' } });
    assert.equal(r.status, 2, args.join(' ') + r.stderr);
    assert.match(r.stderr, why);
    assert.match(r.stderr, /^usage: node press\.mjs .+\n +\[--width .+\n$/m);
  }
});

test('a crash is shown whole, with exit code 2', (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'press-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  mkdirSync(join(dir, 'node_modules/playwright'), { recursive: true });
  // A browser that can do nothing.
  writeFileSync(join(dir, 'node_modules/playwright/index.js'), 'exports.chromium = { launch: async () => ({}) };');
  const r = spawnSync(process.execPath, [command, 'a.html'], { cwd: dir, encoding: 'utf8' });
  assert.equal(r.status, 2);
  assert.match(r.stderr, /^TypeError: .+\n +at /);
  assert.doesNotMatch(r.stderr, /usage/);
});
