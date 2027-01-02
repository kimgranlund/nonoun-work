import './node-version.mjs';
// Runs drift.mjs in a real browser on the offline fixture assets/drift, then on copies with one thing changed.
//   node scripts/drift-probe.mjs <project-with-playwright> [chromium|webkit|firefox]
// Each case names every line it must give, so a copy that is red for another reason fails here.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const [project, engine = 'chromium', ...extra] = process.argv.slice(2);
assert(
  project && !extra.length && ['chromium', 'webkit', 'firefox'].includes(engine),
  'Usage: node scripts/drift-probe.mjs <project-with-playwright> [chromium|webkit|firefox]',
);
const command = fileURLToPath(new URL('./drift.mjs', import.meta.url));
const fixture = fileURLToPath(new URL('../assets/drift', import.meta.url));
const common = ['--playwright', resolve(project), '--engine', engine, '--timeout', '3000'];
const scratch = mkdtempSync(join(tmpdir(), 'drift-probe-'));

function run(folder, args) {
  return new Promise((done) => {
    const child = spawn(process.execPath, [command, ...args, ...common], { cwd: folder, timeout: 120000 });
    // Playwright may write diagnostics before the report, including in JSON mode.
    let output = '', diagnostics = '';
    child.stdout.on('data', data => (output += data));
    child.stderr.on('data', data => (diagnostics += data));
    child.on('close', (code) => done({ code, output, diagnostics }));
  });
}
// The verdict lines, without the copies.
const verdicts = (output) => output.split('\n').filter((line) => /^(DIFFERS|accepted|OUTDATED|not opened|note) /.test(line));
const at = (label, control, states, themes, viewports, rest) =>
  themes.flatMap((theme) =>
    viewports.flatMap((viewport) =>
      states.flatMap((state) =>
        [rest].flat().map((text) => `${label.padEnd(11)} ${control}, ${state}, ${theme}, ${viewport} px: ${text}`),
      ),
    ),
  );
const both = [1280, 600];
const themes = ['light', 'dark'];
const script = (code) => ['product.html', '</script>', `const save = document.querySelector('.app-save')\n${code}\n</script>`];
const css = (rule) => ['product.css', '.bar { display: block }', `.bar { display: block }\n${rule}`];
const inList = (edit) => ['drift.json', edit];
// The button alone, in light mode at one width: enough where a case is about something else.
const small = (states) => inList((list) => {
  delete list.from;
  Object.assign(list, { states, themes: ['light'], viewports: [1280] });
});
const one = (label, states, rest) => at(label, 'Save button', states, ['light'], [1280], rest);
const chosen = (steps) => inList((list) => {
  Object.assign(list, { controls: [], themes: ['light'], viewports: [1280] });
  list.from.control.product.states.chosen.do = steps;
});
const pressedInDark = ['product.css', '--accent-pressed: rgb(219 234 254)', '--accent-pressed: rgb(147 197 253)'];
const pressed = (viewport) => ({
  control: 'Save button',
  state: 'pressed',
  theme: 'dark',
  viewport,
  property: 'background-color',
  guide: 'rgb(219, 234, 254)',
  product: 'rgb(147, 197, 253)',
  reason: 'agreed on Monday',
});
const pressedLine = 'background-color: guide rgb(219, 234, 254), product rgb(147, 197, 253)';
const alike = (hosts) =>
  both.map((viewport) => `note        Save button, dark, ${viewport} px: hover and pressed look the same (${hosts})`);
const text = 'rgb(31, 41, 55)';
const accent = 'rgb(29, 78, 216)';

// [what is changed, [file, from, to] or [file, edit of the JSON] ..., the verdict lines, the exit code]
const cases = [
  ['nothing', [], [], 0],
  // The three faults that projects reported.
  [
    'the guide paints the accent, the product the text color, under one name',
    [['product.css', '--accent: color(srgb 0.113725 0.305882 0.847059)', '--accent: var(--text)']],
    both.flatMap((viewport) => [
      ...at('DIFFERS', 'Save button', ['rest'], ['light'], [viewport], `background-color: guide ${accent}, product ${text}`),
      ...at('DIFFERS', 'Save button', ['focus'], ['light'], [viewport], [
        `background-color: guide ${accent}, product ${text}`,
        `outline-color: guide ${accent}, product ${text}`,
      ]),
    ]),
    1,
  ],
  [
    'hover and pressed look the same in dark mode',
    [pressedInDark],
    [...at('DIFFERS', 'Save button', ['pressed'], ['dark'], both, pressedLine), ...alike('product')],
    1,
  ],
  [
    'hover and pressed look the same in the guide as well',
    [pressedInDark, ['guide.html', '--accent-pressed: #dbeafe', '--accent-pressed: #93c5fd']],
    alike('guide and product'),
    0,
  ],
  [
    'the parent squeezes the control below a breakpoint',
    [css('@media (max-width: 640px) { .bar { display: flex; align-items: start; width: 100px } .app-save { min-width: 0; white-space: nowrap } .app-chip { flex: none } }')],
    (lines) => {
      assert.equal(lines.length, 8);
      for (const line of lines)
        assert.match(line, /^DIFFERS +Save button, (rest|hover|focus|pressed), (light|dark), 600 px: width: guide 160px, product [\d.]+px$/);
    },
    1,
  ],
  // Accepted differences.
  [
    'one wrong exception',
    [inList((list) => (list.accepted = [pressed(1280)]))],
    [`OUTDATED    Save button, pressed, dark, 1280 px: ${pressedLine} (agreed on Monday): this accepted difference no longer applies`],
    1,
  ],
  [
    'a difference accepted at one width',
    [pressedInDark, inList((list) => (list.accepted = [pressed(1280)]))],
    [
      ...at('DIFFERS', 'Save button', ['pressed'], ['dark'], [600], pressedLine),
      ...at('accepted', 'Save button', ['pressed'], ['dark'], [1280], `${pressedLine} (agreed on Monday)`),
      ...alike('product'),
    ],
    1,
  ],
  [
    'a difference accepted at both widths',
    [pressedInDark, inList((list) => (list.accepted = [pressed(1280), pressed(600)]))],
    [...at('accepted', 'Save button', ['pressed'], ['dark'], both, `${pressedLine} (agreed on Monday)`), ...alike('product')],
    0,
  ],
  // States and pairs that do not open.
  [
    'one state does not open',
    [['product.html', "chip.classList.toggle('is-chosen')", 'null']],
    at('not opened', 'Chip', ['chosen'], themes, both, 'product: ".app-chip.is-chosen" finds 0 elements'),
    1,
  ],
  [
    'a control that is not there',
    [['product.html', 'class="app-save"', 'class="other"'], small(['rest', 'hover'])],
    ['not opened  Save button, every state: product: ".app-save" finds 0 elements'],
    1,
  ],
  [
    'a list that gives no selector for the product',
    [small(['rest', 'hover']), inList((list) => delete list.controls[0].product.selector)],
    ['not opened  Save button, every state: product: the list gives no selector'],
    1,
  ],
  [
    'two controls for one selector',
    [['product.html', '</header>', '<button class="app-save">Save draft</button></header>'], small(['rest', 'hover'])],
    ['not opened  Save button, every state: product: ".app-save" finds 2 elements'],
    1,
  ],
  [
    'a hidden control',
    [css('.app-save { visibility: hidden }'), small(['rest', 'hover'])],
    ['not opened  Save button, every state: product: ".app-save" is not visible'],
    1,
  ],
  ...[
    ['down', '0 300px'],
    ['to the left', '-300px 0'],
  ].map(([way, by]) => [
    `the control moves away from the pointer, ${way}`,
    [css('.bar { margin-left: 400px }'), script(`save.onpointerenter = () => (save.style.translate = '${by}')`), small(['rest', 'hover', 'pressed'])],
    one('not opened', ['hover', 'pressed'], 'product: the control moves away from the pointer'),
    1,
  ]),
  ...['60px 0', '-60px 0'].map((by) => [
    `the control moves by ${by} and stays under the pointer`,
    [css('.bar { margin-left: 300px }'), script(`save.onpointerenter = () => (save.style.translate = '${by}')`), small(['rest', 'hover', 'pressed'])],
    [],
    0,
  ]),
  [
    'a control below the first screen',
    [css('.bar { margin-top: 3000px }'), small(['rest', 'hover'])],
    [],
    0,
  ],
  [
    'the control loses the pointer',
    [script("save.onpointerenter = () => setTimeout(() => { const next = save.cloneNode(true); next.style.pointerEvents = 'none'; save.replaceWith(next) }, 25)"), small(['rest', 'hover'])],
    ['not opened  Save button, hover, light, 1280 px: product: the control did not take this state'],
    1,
  ],
  [
    'the control gives focus away',
    [script('save.onfocus = () => save.blur()'), small(['rest', 'focus'])],
    one('not opened', ['focus'], 'product: the control did not take this state'),
    1,
  ],
  [
    'the control is drawn again when it is pressed',
    [script('save.onmousedown = () => save.replaceWith(save.cloneNode(true))'), small(['rest', 'pressed'])],
    one('not opened', ['pressed'], 'product: the control did not take this state'),
    1,
  ],
  [
    'the control takes focus back at rest',
    [script('save.onblur = () => save.focus()\nsave.focus()'), small(['rest'])],
    ['not opened  Save button, every state: product: the control did not take this state'],
    1,
  ],
  [
    'the product draws its controls after it has loaded',
    [script("const main = document.querySelector('main')\nmain.remove()\nsetTimeout(() => document.body.append(main), 400)"), small(['rest'])],
    [],
    0,
  ],
  ['the control has focus when the page opens', [script('save.focus()'), small(['hover', 'pressed'])], [], 0],
  [
    'the page takes the theme back',
    [script("new MutationObserver(() => document.documentElement.removeAttribute('data-theme')).observe(document.documentElement, { attributes: true })")],
    ['Save button', 'Chip'].flatMap((control) =>
      at('not opened', control, control === 'Chip' ? ['default', 'chosen'] : ['rest', 'hover', 'focus', 'pressed'], ['dark'], both,
        'product: the page did not keep data-theme="dark" on its root element'),
    ),
    1,
  ],
  [
    'a theme that is a class beside another class',
    [
      ['product.html', '<html lang="en">', '<html lang="en" class="app">'],
      ['product.css', ':root[data-theme=dark]', ':root.app.dark'],
      inList((list) => (list.product.themes.dark.set = { class: 'dark' })),
    ],
    [],
    0,
  ],
  [
    'the page takes the class of the theme back',
    [
      ['product.css', ':root[data-theme=dark]', ':root.dark'],
      script("new MutationObserver(() => { if (document.documentElement.classList.contains('dark')) document.documentElement.classList.remove('dark') }).observe(document.documentElement, { attributes: true })"),
      inList((list) => {
        list.product.themes.dark.set = { class: 'dark' };
        list.controls[0].states = ['rest'];
        list.from.control.states = ['default'];
      }),
    ],
    [
      ...at('not opened', 'Save button', ['rest'], ['dark'], both, 'product: the page did not keep class="dark" on its root element'),
      ...at('not opened', 'Chip', ['default'], ['dark'], both, 'product: the page did not keep class="dark" on its root element'),
    ],
    1,
  ],
  [
    'the control never comes to rest',
    [script("setInterval(() => (save.style.opacity = Math.random()), 5)"), small(['rest'])],
    ['not opened  Save button, every state: product: it still changes after 3000 ms'],
    1,
  ],
  [
    'the page is stuck in a script',
    [
      script('save.onpointerdown = () => { for (;;); }'),
      small(['rest', 'pressed']),
    ],
    ['not opened  Save button, pressed, light, 1280 px: product: the page gave no answer in 30000 ms'],
    1,
  ],
  // What is read.
  [
    'a script paints the pressed state a moment later',
    [script("save.onpointerdown = () => setTimeout(() => (save.style.opacity = '0.5'), 25)"), small(['rest', 'pressed'])],
    one('DIFFERS', ['pressed'], 'opacity: guide 1, product 0.5'),
    1,
  ],
  ['an endless animation of something else', [css('.app-save { animation: idle 9s infinite } @keyframes idle { to { --idle: 1 } }'), small(['rest'])], [], 0],
  [
    'another label',
    [['product.html', 'class="app-save">Save draft', 'class="app-save">Send draft'], small(['rest'])],
    one('DIFFERS', ['rest'], [
      'text: guide Save draft, product Send draft',
      'role and name: guide button "Save draft", product button "Send draft"',
    ]),
    1,
  ],
  [
    'a mark in front of the label',
    [css('.app-save::before { content: "+"; position: absolute }'), small(['rest'])],
    (lines) => {
      const marks = lines.filter((line) => line.includes(' px: ::before'));
      assert.equal(marks.length, 1);
      for (const line of marks) assert.match(line, /::before: guide none, product "\+"$/);
    },
    1,
  ],
  [
    'a mark behind the label',
    [css('.app-save::after { content: "+"; position: absolute }'), small(['rest'])],
    (lines) => {
      const marks = lines.filter((line) => line.includes(' px: ::after'));
      assert.equal(marks.length, 1);
      for (const line of marks) assert.match(line, /::after: guide none, product "\+"$/);
    },
    1,
  ],
  [
    'a mark of another size',
    [
      ['guide.html', '.chip {', '.save::before { content: ""; display: inline-block; width: 4px; height: 4px; background: #1d4ed8 }\n.chip {'],
      css('.app-save::before { content: ""; display: inline-block; width: 8px; height: 6px; background: var(--accent); opacity: .5 }'),
      small(['rest']),
    ],
    one('DIFFERS', ['rest'], [
      '::before opacity: guide 1, product 0.5',
      '::before width: guide 4px, product 8px',
      '::before height: guide 4px, product 6px',
    ]),
    1,
  ],
  [
    'every property differs',
    [
      css(`.bar .app-save { color: red; background: blue linear-gradient(red, blue); border: 3px dashed red; border-radius: 1px;
  outline: 1px dotted red; outline-offset: 5px; box-shadow: 0 0 1px red; text-shadow: 0 0 1px red; opacity: .9; filter: blur(1px);
  backdrop-filter: blur(1px); fill: red; stroke: red; text-decoration-line: underline; padding: 1px; width: 170px; height: 50px;
  font: italic 700 20px/30px monospace; letter-spacing: 1px; text-transform: uppercase }`),
      small(['rest']),
    ],
    (lines) =>
      assert.deepEqual(
        lines.map((line) => line.match(/ px: ([^:]+): guide /)[1]).filter((name) => name !== 'role and name').sort(),
        [
          ...['backdrop-filter', 'background-color', 'background-image', 'border-color', 'border-radius', 'border-style'],
          ...['border-width', 'box-shadow', 'color', 'fill', 'filter', 'font-family', 'font-size', 'font-style'],
          ...['font-weight', 'height', 'letter-spacing', 'line-height', 'opacity', 'outline-color', 'outline-offset'],
          ...['outline-style', 'outline-width', 'padding', 'stroke', 'text', 'text-decoration-line', 'text-shadow'],
          ...['text-transform', 'width'],
        ],
      ),
    1,
  ],
  [
    'the label breaks into three lines',
    [
      ['guide.html', 'class="save">Save draft', 'class="save">Save the draft'],
      ['product.html', 'class="app-save">Save draft', 'class="app-save">Save<br>the<br>draft'],
      small(['rest']),
    ],
    one('DIFFERS', ['rest'], 'height: guide 40px, product 88px'),
    1,
  ],
  [
    'another color in another notation',
    [css('.bar .app-save { background: color(srgb 1 0 0) }'), small(['rest'])],
    one('DIFFERS', ['rest'], `background-color: guide ${accent}, product color(srgb 1 0 0)`),
    1,
  ],
  [
    'a mark that changes a moment later',
    [
      ['guide.html', '.chip {', '.save::before { content: ""; opacity: .5 } .save:hover::before { opacity: 1 }\n.chip {'],
      css('.app-save::before { content: ""; opacity: .5; transition: opacity .2s .2s } .app-save:hover::before { opacity: 1 }'),
      small(['rest', 'hover']),
    ],
    [],
    0,
  ],
  [
    'an icon as a control',
    [
      ['guide.html', '<h1>', '<svg class="save-icon" width="16" height="16" fill="#1d4ed8" aria-label="Saved" role="img"><path d="M0 0h16v16z"/></svg><h1>'],
      ['product.html', '<p>', '<svg class="app-icon" width="16" height="16" fill="#1f2937" aria-label="Saved" role="img"><path d="M0 0h16v16z"/></svg><p>'],
      small(['rest']),
      inList((list) => list.controls.push({ name: 'Icon', guide: { selector: '.save-icon' }, product: { selector: '.app-icon' } })),
    ],
    at('DIFFERS', 'Icon', ['rest'], ['light'], [1280], 'fill: guide rgb(29, 78, 216), product rgb(31, 41, 55)'),
    1,
  ],
  [
    'colors of a border and an outline that are not drawn',
    [css('.bar .app-save { border-color: red; outline-color: red; outline-width: 5px; outline-offset: 5px }'), small(['rest'])],
    [],
    0,
  ],
  [
    'one side of a border in another color and notation',
    [
      ['guide.html', 'border: 1px solid var(--text); border-radius: 999px', 'border: 1px solid #000; border-radius: 999px'],
      ['product.css', 'border: 1px solid var(--text); border-radius: 999px', 'border: 1px solid #000; border-top-color: color(srgb 1 0 0); border-radius: 999px'],
      inList((list) => Object.assign(list, { controls: [], themes: ['light'], viewports: [1280] }, { from: { ...list.from, control: { ...list.from.control, states: ['default'] } } })),
    ],
    at('DIFFERS', 'Chip', ['default'], ['light'], [1280], 'border-color: guide rgb(0, 0, 0), product color(srgb 1 0 0) rgb(0, 0, 0) rgb(0, 0, 0)'),
    1,
  ],
  // Steps before a state.
  [
    'the product opens behind a step',
    [
      ['product.html', '<main>', '<button id="enter" onclick="document.querySelector(\'main\').hidden = false">Enter</button><main hidden>'],
      inList((list) => {
        delete list.from;
        Object.assign(list, { themes: ['light'], viewports: [1280] });
        Object.assign(list.product, { do: [{ click: '#enter' }], shows: 'main' });
      }),
    ],
    [],
    0,
  ],
  [
    'a state behind a hover, a text and a key',
    [
      ['product.html', '</main>', '<input class="q"></main>'],
      script("const q = document.querySelector('.q')\nq.onpointerenter = () => (q.dataset.seen = 1)\nq.onkeydown = (e) => { if (q.dataset.seen && q.value === 'x' && e.key === 'Enter') chip.classList.add('is-chosen') }"),
      chosen([{ hover: '.q' }, { fill: '.q', text: 'x' }, { press: 'Enter' }]),
    ],
    [],
    0,
  ],
  [
    'a step nobody knows',
    [chosen([{ tap: '.app-chip' }])],
    at('not opened', 'Chip', ['chosen'], ['light'], [1280], 'product: no step {"tap":".app-chip"}: click, hover, fill or press'),
    1,
  ],
];

// /gone answers 404 with the page, /slow later than one step may take, /silent never. /watched asks for
// /open, which stays open as long as the page. Everything else is the fixture.
let pages = 0;
let most = 0;
const server = createServer((request, response) => {
  if (request.url === '/silent') return;
  if (request.url === '/open') {
    most = Math.max(most, ++pages);
    response.on('close', () => pages--);
    return;
  }
  const css = request.url.endsWith('.css');
  setTimeout(() => {
    response.writeHead(request.url === '/gone' ? 404 : 200, { 'content-type': css ? 'text/css' : 'text/html' });
    response.end(readFileSync(join(fixture, css ? 'product.css' : 'product.html')) + (request.url === '/watched' ? "<script>fetch('/open')</script>" : ''));
  }, request.url === '/slow' ? 4000 : 0);
});
try {
  let n = 0;
  let failed = 0;
  const copy = (edits) => {
    const folder = join(scratch, String(n++));
    cpSync(fixture, folder, { recursive: true });
    for (const [file, from, to] of edits) {
      const path = join(folder, file);
      const before = readFileSync(path, 'utf8');
      let after;
      if (typeof from === 'function') {
        const list = JSON.parse(before);
        from(list);
        after = JSON.stringify(list);
      } else after = before.replace(from, () => to);
      assert.notEqual(after, before, `nothing to change in ${file}: ${from}`);
      writeFileSync(path, after);
    }
    return folder;
  };
  const check = async (name, folder, args, expected, code) => {
    const result = await run(folder, args);
    try {
      const lines = verdicts(result.output);
      if (typeof expected === 'function') expected(lines);
      else assert.deepEqual([...lines].sort(), [...expected].sort());
      assert.equal(result.code, code);
    } catch (error) {
      failed++;
      console.log(`FAIL ${name}: exit ${result.code}\n${result.diagnostics}${result.output}\n${error.message}`);
      return result.output;
    }
    console.log(`ok  ${name}`);
    return result.output;
  };
  // Keep a text-step exception specific to one control and height.
  const spacing = ['spacing.json'];
  await check('linked height and row changes', copy([]), spacing, [], 0);
  const frozen = [['spacing.html', '/* override */', '.painted .product .large { column-gap: 8px }']];
  const fault = 'DIFFERS     Add / icon to label, rest, dark, 600 px: column-gap: guide 10px, product 8px (.painted .product .large { column-gap: 8px })';
  await check('frozen gap reports the winning declaration', copy(frozen), spacing, [fault], 1);
  const scoped = [['spacing.html', '/* override */', '@scope (.painted .product) { :scope > button.large { column-gap: 8px !important } }']];
  await check('a scoped gap reports its selector', copy(scoped), spacing,
    [fault.replace('.painted .product .large { column-gap: 8px', ':scope > button.large { column-gap: 8px !important')], 1);
  await check('declared text-step override', copy([...frozen, ['spacing.json', list => {
    list.accepted = [{ control: 'Add / icon to label', state: 'rest', theme: 'dark', viewport: 600,
      property: 'column-gap', guide: '10px', product: '8px', reason: 'two text steps on this toolbar' }];
  }]]), spacing, [fault.replace('DIFFERS    ', 'accepted   ') + ' (two text steps on this toolbar)'], 0);
  // Use fewer browser processes on shared hosts without changing any timeouts.
  const jobs = Number(process.env.DRIFT_JOBS ?? 4);
  assert(Number.isInteger(jobs) && jobs >= 1 && jobs <= 4, 'DRIFT_JOBS must be 1 to 4');
  const waiting = [...cases];
  const worker = async () => {
    for (let next; (next = waiting.shift()); ) {
      const [name, edits, expected, code] = next;
      const output = await check(name, copy(edits), ['drift.json'], expected, code);
      if (name !== 'nothing') continue;
      assert(output.startsWith(`${engine} `) && /^\w+ \d+\./.test(output));
      assert.match(output, /^COPY +value: --text: #1f2937 \(guide guide\.html:\d+, product product\.css:\d+\)$/m);
      assert.match(output, /^COPY +text: Saves the draft without closing it\./m);
      assert.match(output, /^left out +1 copies, a record: The first release had no draft at all\. \(tells how release 1 was\)$/m);
      assert.match(output, /^ {2}the elements inside Chip: 0 in the guide, 1 in the product$/m);
    }
  };
  await Promise.all(Array.from({ length: jobs }, worker));
  const pair = ['--pair', 'guide.html .save => product.html .app-save', '--states', 'rest,hover', '--themes', 'light', '--viewports', '600'];
  assert.match(await check('a pair on the command line, no list', copy([]), pair, [], 0), /Looked at: pair 1 \(\.save\)\n {2}in rest, hover; light; 600 px wide/);
  await new Promise((done) => server.listen(0, '127.0.0.1', done));
  const address = `http://127.0.0.1:${server.address().port}/gone`;
  const gone = ['--pair', `guide.html .save => ${address} .app-save`, '--themes', 'light'];
  await check('an address that answers 404 with a page', copy([]), gone, [`not opened  pair 1 (.save), every state: product: HTTP 404 at ${address}`], 1);
  const slow = ['--pair', `guide.html .save => ${address.replace('gone', 'slow')} .app-save`, '--themes', 'light', '--states', 'rest'];
  await check('a page that answers slowly', copy([]), slow, [], 0);
  const silent = address.replace('gone', 'silent');
  const never = ['--pair', `guide.html .save => ${silent} .app-save`, '--themes', 'light', '--states', 'rest'];
  await check('a page that never answers', copy([]), never, ['not opened  pair 1 (.save), every state: product: page.goto: Timeout 30000ms exceeded.'], 1);
  const watched = `${address.replace('gone', 'watched')} .app-save`;
  await check('one page is open at a time', copy([]), ['--pair', `${watched} => ${watched}`, '--themes', 'light'], [], 0);
  assert.equal(most, 1);
  const printed = (await run(copy([pressedInDark]), ['drift.json', '--json'])).output;
  assert.match(printed, /^ {2}"differences": \[$/m);
  const json = JSON.parse(printed);
  assert.equal(json.copies.found.length, 2);
  assert.deepEqual({ ...json.differences[0], reason: 'agreed on Monday' }, pressed(1280));
  console.log('ok  a difference in --json is an accepted difference without its reason');
  console.log(`${cases.length + 10 - failed} of ${cases.length + 10} cases passed in ${engine}`);
  process.exitCode = failed ? 1 : 0;
} finally {
  server.closeAllConnections();
  server.close();
  rmSync(scratch, { recursive: true, force: true });
}
