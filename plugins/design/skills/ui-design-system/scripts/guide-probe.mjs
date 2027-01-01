import './node-version.mjs';
// Opens the generated guide and the bundled example in a real browser: search by visible words, and state links.
// generate.mjs checks that files exist. This checks what a page does, so it stays a separate command.
//   node scripts/guide-probe.mjs TRUSTED_PLAYWRIGHT_ENTRY [chromium|webkit|firefox]
// Each rule runs on the real files, then on copies with one part broken, where the same rule must fail.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { generate } from './generate.mjs';

const base = fileURLToPath(new URL('../', import.meta.url));
const [entry, engine = 'chromium', ...extra] = process.argv.slice(2);
assert(
  entry && !extra.length && ['chromium', 'webkit', 'firefox'].includes(engine),
  'Usage: node scripts/guide-probe.mjs TRUSTED_PLAYWRIGHT_ENTRY [chromium|webkit|firefox]',
);
const eq = assert.equal;
// WebKit on macOS moves through links with Option+Tab, as Safari does by default.
const TAB = engine === 'webkit' && process.platform === 'darwin' ? 'Alt+Tab' : 'Tab';

const rows = (page) => page.locator('.row:visible > a').allTextContents();
const status = (page) => page.getByRole('status').textContent();
async function find(page, query) {
  await page.getByRole('searchbox').fill(query);
  return rows(page);
}
async function settled(read, expected, what) {
  let seen;
  for (let i = 0; i < 40; i++) {
    seen = await read();
    try {
      assert.deepEqual(seen, expected);
      return;
    } catch {
      await new Promise((done) => setTimeout(done, 25));
    }
  }
  assert.deepEqual(seen, expected, what);
}
// What a reader sees, read from the page and its computed style rather than from the fragment.
const seen = (page) =>
  page.evaluate(() => {
    const shown = (el) => !!el && getComputedStyle(el).display !== 'none';
    const recover = document.querySelector('#recover');
    const channels = getComputedStyle(document.body).backgroundColor.match(/[\d.]+/g).map(Number);
    return {
      heading: document.querySelector('h1').textContent,
      theme: channels[0] < (channels[0] > 1 ? 128 : 0.5) ? 'dark' : 'light',
      padding: getComputedStyle(document.querySelector('#repair')).paddingBlockStart,
      outcome: document.querySelector('#result').textContent,
      recovery: shown(recover) ? recover.textContent : '',
      notice: shown(document.querySelector('#notice')),
      edits: document.querySelector('#edits').value,
    };
  });
const start = {
  heading: 'Repair selection',
  theme: 'light',
  padding: '12px',
  outcome: 'Select an editable item first.',
  recovery: '',
  notice: false,
  edits: '0',
};
const failed = {
  ...start,
  theme: 'dark',
  padding: '4px',
  outcome: 'The repair failed. The item is unchanged.',
  recovery: 'Try again',
};
const repaired = { ...start, outcome: 'Repaired the selected item.', recovery: 'Restore item' };

// Each rule gets a function that opens a file in a clean context, and a list of [what is broken, file, from, to].
const rules = [
  {
    name: 'search: names, IDs, aliases and visible labels lead to the sheet',
    async run(open) {
      const page = await open('guide/index.html');
      for (const [query, expected] of [
        ['Repair button', ['Repair button']],
        ['repair-selection', ['Repair selection']],
        ['  fix   SELECTION ', ['Repair selection']],
        ['Restore item', ['Repair selection']],
      ])
        assert.deepEqual(await find(page, query), expected, query);
      await find(page, 'Fix selection');
      await page.locator('.row:visible > a').click();
      await page.waitForURL('**/component-repair-selection.html');
      eq(await page.getByRole('heading', { level: 1 }).textContent(), 'Repair selection');
    },
    broken: [
      ['names not searched', 'guide/index.html', /(<a href="component-[^"]*") data-term/g, '$1'],
      ['IDs not searched', 'guide/index.html', /ID <span data-term>/g, 'ID <span>'],
      ['aliases not searched', 'guide/index.html', /Also called <span data-term>/g, 'Also called <span>'],
      ['labels not searched', 'guide/index.html', /Shown as <span data-term>/g, 'Shown as <span>'],
      ['script missing', 'guide/index.html', '<script src="search.js"></script>', ''],
    ],
  },
  {
    name: 'scripts off: the same words are readable in the index',
    async run(open) {
      const page = await open('guide/index.html', { javaScriptEnabled: false });
      const text = await page.locator('main').innerText();
      for (const word of ['Repair selection', 'repair-selection', 'Fix selection', 'Select editable item'])
        assert(text.includes(word), 'Not readable without scripts: ' + word);
      assert(!(await page.getByRole('searchbox').isVisible()), 'A search box that cannot work is shown');
    },
    broken: [
      ['alias text only for scripts', 'guide/index.html', 'Also called <span', 'Also called <span hidden'],
      ['dead search box shown', 'guide/index.html', 'role="search" hidden', 'role="search"'],
    ],
  },
  {
    name: 'shared label: a keyboard user tells two Undo buttons apart and opens either',
    async run(open) {
      for (const [name, place, file] of [
        ['Undo last edit', 'In Editor toolbar · Host editor', 'component-undo-edit.html'],
        ['Undo one repair', 'In Result card · Host editor', 'component-undo-repair.html'],
      ]) {
        const page = await open('guide/index.html');
        await page.getByRole('searchbox').focus();
        await page.keyboard.type('Undo');
        assert.deepEqual(await rows(page), ['Undo last edit', 'Undo one repair']);
        assert(await page.getByText(place, { exact: true }).isVisible(), 'No visible place for ' + name);
        const focused = () =>
          page.evaluate(() => {
            const el = document.activeElement;
            const place = document.getElementById(el.getAttribute('aria-describedby'));
            return [el.textContent, place?.textContent ?? ''];
          });
        for (let i = 0; i < 20 && (await focused())[0] !== name; i++) await page.keyboard.press(TAB);
        assert.deepEqual(await focused(), [name, place], 'Focused link and its description');
        await page.keyboard.press('Enter');
        await page.waitForURL('**/' + file, { timeout: 5000 });
      }
    },
    broken: [
      ['place not shown', 'guide/index.html', /<p id="place-undo-[^/]*\/p>/g, ''],
      ['place not tied to the link', 'guide/index.html', / aria-describedby="[^"]*"/g, ''],
      ['link out of the tab order', 'guide/index.html', '<a href="component-undo-repair.html"', '<a tabindex="-1" href="component-undo-repair.html"'],
    ],
  },
  {
    name: 'results: the count is announced, no match says so, and the search can be cleared',
    async run(open) {
      const page = await open('guide/index.html');
      const all = await rows(page);
      assert.deepEqual(await find(page, 'undo'), ['Undo last edit', 'Undo one repair']);
      eq(await status(page), '2 results for “undo”');
      await find(page, 'fix selection');
      eq(await status(page), '1 result for “fix selection”');
      assert.deepEqual(await find(page, 'zzz'), []);
      eq(await status(page), 'No results for “zzz”. Try another word or clear the search.');
      await page.getByRole('button', { name: 'Clear search' }).press('Enter');
      assert.deepEqual(await rows(page), all);
      eq(await page.getByRole('searchbox').inputValue(), '');
      eq(await status(page), `Search cleared. ${all.length} components shown.`);
      assert(await page.getByRole('searchbox').evaluate((el) => el === document.activeElement), 'Focus lost');
    },
    broken: [
      ['count not in a live region', 'guide/index.html', ' role="status"', ''],
      ['no message for no match', 'guide/search.js', /`No results[^`]*`/, "''"],
      ['Clear keeps the query', 'guide/search.js', "input.value = '';", ''],
      ['Clear loses focus', 'guide/search.js', 'input.focus();', ''],
      ['rows not hidden', 'guide/sheet.css', 'display: none !important;', ''],
    ],
  },
  {
    name: 'state link: a clean load and a reload restore variant, theme, outcome and recovery',
    async run(open) {
      const page = await open('example/index.html#compact.dark.failed');
      await settled(() => seen(page), failed, 'State after a load in a clean context');
      await page.reload();
      await settled(() => seen(page), failed, 'State after a reload');
      // The recovery action works, and is the first edit on this page.
      await page.getByRole('button', { name: 'Try again' }).click();
      await settled(async () => (await seen(page)).recovery, 'Restore item', 'Recovery');
      eq((await seen(page)).edits, '1');
      // The link a reader copies from a changed page names the same state.
      const first = await open('example/index.html');
      await settled(() => seen(first), start, 'Default state');
      await first.getByLabel('Variant').selectOption('compact');
      await first.getByLabel('Theme').selectOption('dark');
      await first.getByLabel('Outcome').selectOption('failed');
      const link = first.getByRole('link', { name: 'Link to this state' });
      await settled(() => link.getAttribute('href'), '#compact.dark.failed', 'Link to the shown state');
    },
    broken: [
      // The file and its heading still exist, so the generator accepts it.
      ['fragment ignored', 'example/index.html', 'location.hash.slice(1)', "''"],
      ['variant not restored', 'example/index.html', /.*dataset\.variant = .*\n/, ''],
      ['theme not restored', 'example/index.html', /.*dataset\.theme = .*\n/, ''],
      ['outcome not restored', 'example/index.html', "$('result').textContent = message;", ''],
      ['recovery not restored', 'example/index.html', "$('recover').hidden = !recover;", ''],
      ['fragment lost before a reload', 'example/index.html', "addEventListener('pageshow', show);", "addEventListener('pageshow', () => { show(); history.replaceState(null, '', location.pathname); });"],
    ],
  },
  {
    name: 'history: Back and Forward move between two states',
    async run(open) {
      const page = await open('example/index.html#regular.light.repaired');
      await page.getByLabel('Outcome').selectOption('ready');
      await settled(async () => (await seen(page)).outcome, 'One item selected.', 'Second state');
      await page.goBack();
      await settled(() => seen(page), repaired, 'Back');
      await page.goForward();
      await settled(async () => (await seen(page)).outcome, 'One item selected.', 'Forward');
    },
    broken: [
      ['history changes not drawn', 'example/index.html', "addEventListener('hashchange', show);", "addEventListener('hashchange', show, { once: true });"],
      ['states replace each other', 'example/index.html', 'location.hash = idOf({ ...state, ...change });', "location.replace('#' + idOf({ ...state, ...change }));"],
    ],
  },
  {
    name: 'obsolete link: a visible notice and the default state',
    async run(open) {
      for (const id of ['regular.light.archived', 'repair', 'regular.light.repaired.extra', 'regular.light.toString']) {
        const page = await open('example/index.html#' + id);
        await settled(() => seen(page), { ...start, notice: true }, id);
      }
    },
    broken: [
      ['notice never shown', 'example/index.html', "$('notice').hidden = !id || !!known;", ''],
      ['any outcome name accepted', 'example/index.html', 'Object.hasOwn(outcomes, outcome)', 'outcome in outcomes'],
    ],
  },
  {
    name: 'no edit: opening a link changes nothing, while Repair counts one edit',
    async run(open) {
      const page = await open('example/index.html#regular.light.repaired');
      await settled(() => seen(page), repaired, 'Opened link');
      await page.goto(page.url().replace('repaired', 'ready'));
      await settled(async () => (await seen(page)).outcome, 'One item selected.', 'Ready');
      eq((await seen(page)).edits, '0');
      await page.getByRole('button', { name: 'Repair', exact: true }).click();
      await settled(() => seen(page), { ...repaired, edits: '1' }, 'Edit by a click');
    },
    broken: [
      ['opening runs the repair', 'example/index.html', "addEventListener('pageshow', show);", "addEventListener('pageshow', () => { show(); if (state.outcome === 'repaired') edit('repaired'); });"],
    ],
  },
];

const playwright = await import(pathToFileURL(resolve(entry)).href);
const api = playwright[engine] ?? playwright.default?.[engine];
const scratch = mkdtempSync(join(tmpdir(), 'ui-design-system-guide-'));
const browser = await api.launch();
let failures = 0;
const inventory = execFileSync(process.execPath, [join(base, 'scripts/example.mjs'), '--shared-label']);
function build(root) {
  const data = JSON.parse(inventory);
  data.components[0].example = 'index.html#compact.dark.failed';
  generate(data, join(root, 'example'), join(root, 'guide'));
}
async function attempt(rule, root) {
  const contexts = [];
  try {
    await rule.run(async (path, options = {}) => {
      const context = await browser.newContext(options);
      contexts.push(context);
      const page = await context.newPage();
      page.setDefaultTimeout(5000);
      const [file, id] = path.split('#');
      await page.goto(pathToFileURL(join(root, file)).href + (id ? '#' + id : ''));
      return page;
    });
  } catch (error) {
    return error;
  } finally {
    for (const context of contexts) await context.close();
  }
}
const brief = (error) => error.message.replace(/\s+/g, ' ').slice(0, 110);
try {
  const sound = join(scratch, 'sound');
  cpSync(join(base, 'assets/example'), join(sound, 'example'), { recursive: true });
  build(sound);
  let n = 0;
  for (const rule of rules) {
    const error = await attempt(rule, sound);
    if (error) failures++;
    console.log(error ? `FAIL ${rule.name}\n${error.stack}` : 'ok   ' + rule.name);
    for (const [what, file, from, to] of rule.broken) {
      const root = join(scratch, 'broken-' + n++);
      cpSync(sound, root, { recursive: true });
      const path = join(root, file);
      const before = readFileSync(path, 'utf8');
      const after = before.replace(from, to);
      assert.notEqual(after, before, 'This control changed nothing: ' + what);
      writeFileSync(path, after);
      // A broken example must still satisfy the static check, or this would only repeat that check.
      if (file.startsWith('example/')) {
        rmSync(join(root, 'guide'), { recursive: true });
        build(root);
      }
      const red = await attempt(rule, root);
      if (!red) failures++;
      console.log(red ? `  red  ${what}: ${brief(red)}` : `  FAIL ${what}: the rule still passes`);
    }
  }
  console.log(`${engine} ${browser.version()}: ${rules.length} rules, ${n} broken copies, ${failures} failures`);
} finally {
  await browser.close();
  rmSync(scratch, { recursive: true, force: true });
}
process.exitCode = failures ? 1 : 0;
