#!/usr/bin/env node
import './node-version.mjs';
// Tests this skill on its own neutral example.
//   node test.mjs                 everything; without Playwright the browser part is NOT RUN and the exit code is 3
//   node test.mjs --no-browser    only the part that needs no browser
import { execFileSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { problems } from './lib/record.mjs';
import { markdown } from './lib/markdown.mjs';
const here = dirname(fileURLToPath(import.meta.url)), neutral = join(here, '../examples/neutral'), dir = mkdtempSync(resolve(tmpdir(), 'ui-docs-site-')); let failed = 0;
process.once('exit', () => rmSync(dir, { recursive: true, force: true }));
const ok = (name, pass, note = '') => { console.log(`${pass ? 'pass' : 'FAIL'}  ${name}${pass || !note ? '' : `: ${note}`}`); if (!pass) failed++; };
const node = (args, o = {}) => { try { return { code: 0, out: execFileSync(process.execPath, args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], ...o }) }; } catch (e) { return { code: e.status, out: `${e.stdout ?? ''}${e.stderr ?? ''}` }; } };
cpSync(neutral, dir, { recursive: true }); const kept = (f) => readFileSync(join(neutral, f), 'utf8'), made = (f) => readFileSync(join(dir, f), 'utf8');

const adapter = node([join(neutral, 'adapter.mjs')]); writeFileSync(join(dir, 'record.json'), adapter.out); ok('the adapter writes the kept record', adapter.out === kept('record.json'));
const build = node([join(here, 'build.mjs'), join(dir, 'record.json'), '--skin', join(dir, 'skin.mjs'), '--out', dir]); ok('the record builds', build.code === 0, build.out); for (const f of ['button.html', 'button.md']) ok(`${f} is the kept file`, made(f) === kept(f), 'rebuild the example');

// Each bad record must be refused with a sentence that names the fault.
const good = JSON.parse(kept('record.json')), bad = (name, change, words) => { const r = structuredClone(good); change(r); const got = problems(r); ok(`refused: ${name}`, got.some((x) => x.includes(words)), got.join(' | ') || 'no problem found'); };
ok('the good record has no problem', !problems(good).length);
bad('a section with no source', (r) => { delete r.sections[0].source; }, 'names no source'); bad('an empty section', (r) => { r.sections[1].blocks = []; }, 'is empty'); bad('an id used twice', (r) => { r.sections[1].id = 'example'; }, 'used twice');
bad('an old link dropped', (r) => { r.page.previousIds.push('api'); }, '#api is on the page today'); bad('a missing rendering', (r) => { delete r.renderings['brand/small/default']; }, 'nothing for brand/small/default'); bad('a rendering no picker reaches', (r) => { r.renderings['x/y/z'] = { preview: 'x', code: {} }; }, 'matches no combination');
bad('a form with no code and no reason', (r) => { r.renderings['brand/small/default'].code.template = null; }, 'forms[].missing'); bad('a form not mentioned', (r) => { delete r.renderings['brand/small/default'].code.template; }, 'says nothing about the form'); bad('a default that is no value', (r) => { r.options[0].default = 'nope'; }, 'not one of its values');
bad('too many combinations', (r) => { r.options[0].values = Array.from({ length: 200 }, (_, i) => ({ value: `v${i}` })); }, '600 is the limit'); bad('private text', (r) => { r.private = ['\\bADR-\\d+']; r.sections[3].blocks[0].use[0] += ' (ADR-12)'; }, 'marked private'); bad('a ragged table', (r) => { r.sections.at(-1).blocks[0].rows[0].pop(); }, 'cells under');
bad('a length with nothing to measure', (r) => { delete r.sections[2].blocks[0].lengths[0].measure; }, 'nothing to measure');
const md = markdown(good); ok('the Markdown shows every value of every option', good.options.every((o) => o.values.every((v) => md.includes(`\`${v.value}\``)))); ok('the Markdown shows every form', good.forms.every((f) => md.includes(f.id === 'html' ? '```html' : f.label)));

// Custom Elements Manifest → record, with an attribute list, a flag, a private member and an unknown tag.
writeFileSync(join(dir, 'cem.json'), JSON.stringify({ modules: [{ declarations: [{ tagName: 'x-chip', summary: 'A small label.', attributes: [{ name: 'tone', type: { text: "'plain' | 'strong' | undefined" }, default: "'plain'", description: 'How loud it is.' }, { name: 'disabled', type: { text: 'boolean' }, default: 'false' }], members: [{ kind: 'method', name: 'hide', description: 'Hides it.' }, { kind: 'method', name: 'secret', privacy: 'private', description: 'No.' }], slots: [{ name: '', description: 'The label.' }], cssParts: [{ name: 'base', description: 'The box.' }] }] }] }));
const cem = node([join(here, 'adapters/custom-elements.mjs'), join(dir, 'cem.json'), 'x-chip', '--options', 'tone,disabled', '--content', 'New', '--kit', 'X', '--version', '1']), rec = cem.code ? {} : JSON.parse(cem.out.slice(cem.out.indexOf('{')));
ok('a custom element becomes a valid record', cem.code === 0 && !problems(rec).length, cem.out); ok('its variants are right', rec.renderings?.['strong/on']?.preview === '<x-chip tone="strong" disabled>New</x-chip>' && rec.renderings?.['plain/off']?.preview === '<x-chip>New</x-chip>'); ok('its private member is left out', !cem.out.includes('secret')); ok('an unknown tag is refused', node([join(here, 'adapters/custom-elements.mjs'), join(dir, 'cem.json'), 'x-nope']).code === 1);

// Follow the guide's actual manifest command. Use Node arguments, never a shell.
if (!process.argv.includes('--child')) {
  const commands = readFileSync(join(here, '../SKILL.md'), 'utf8').split('\n');
  const argsFor = (script) => commands.find(line => line.startsWith(`node <skill>/scripts/${script}.mjs `)).split(' #')[0].trim().split(/\s+/).slice(2);
  const [tagFile, ...args] = argsFor('adapters/custom-elements');
  const [redirect, record] = args.splice(-2);
  ok('guide creates the site input folder and writes its record', commands.includes('mkdir -p records') && redirect === '>' && record === 'records/my-button.json');
  const demo = join(dir, 'demo');
  mkdirSync(join(demo, 'records'), { recursive: true });
  writeFileSync(join(demo, 'custom-elements.json'), JSON.stringify({ modules: [{ declarations: [{
    tagName: 'my-button', summary: 'Save a draft.', attributes: [
      { name: 'loading', type: { text: 'boolean' } },
      { name: 'disabled', type: { text: 'boolean' }, description: 'Unavailable.' },
    ],
  }] }] }));
  const skin = readFileSync(join(here, '../references/skin.md'), 'utf8').split('```js\n')[1].split('```')[0];
  writeFileSync(join(demo, 'skin.mjs'), skin);
  const got = node([join(here, 'adapters/custom-elements.mjs'), tagFile, ...args], { cwd: demo });
  if (got.code !== 0) throw new Error(got.out);
  if (!/^(records\/)?[a-z-]+\.json$/.test(record)) throw new Error('Expected a local record filename');
  writeFileSync(join(demo, record), got.out);
  const built = node([join(here, 'build.mjs'), ...argsFor('build')], { cwd: demo });
  const [html, flag, source] = argsFor('check-page');
  ok('guide builds with the skin example', built.code === 0, built.out);
  ok('guide checks the page and record it built', html === 'my-button.html' && flag === '--record' && source === record, built.out);
  if (built.code === 0) for (const file of ['my-button.html', 'my-button.md']) {
    const page = readFileSync(join(demo, file), 'utf8');
    ok(`${file} names the missing description and keeps the documented one`, /loading.{0,200}No description in the manifest\./s.test(page) && page.includes('Unavailable.') && !page.includes('TODO:'));
  }
  const sample = JSON.parse(got.out);
  ok('guide includes the loading state', sample.renderings.on?.preview === '<my-button loading>Save</my-button>');
  ok('adapter reports only missing descriptions', sample.sections.find(s => s.id === 'attributes').blocks[0].items.map(x => x.text).join(' ') === 'No description in the manifest. Unavailable.');
  const siteBuild = node([join(here, 'build-site.mjs'), ...argsFor('build-site')], { cwd: demo });
  ok('guide builds the site from the same record', siteBuild.code === 0, siteBuild.out);
}

// A child using the test folder as its working folder must still find the page with a relative TMPDIR.
const audit = node([join(here, 'audit.mjs'), join(dir, 'button.html')], { cwd: dir }); ok('the audit finds the Markdown version', /ok +Markdown version: button\.md/.test(audit.out), audit.out); writeFileSync(join(dir, 'bare.html'), '<title>x</title><div id="app"></div><a href="#/a"></a><a href="#/b"></a><a href="#/c"></a><a href="#/d"></a>'); const poor = node([join(here, 'audit.mjs'), join(dir, 'bare.html')]); ok('the audit names the gaps of an empty shell', ['almost no text', '#/ addresses', 'no Markdown', 'h1: none'].every((x) => poor.out.includes(x)), poor.out);

// A site: two pages, an index, llms.txt and the registry, with links that resolve.
const recs = join(dir, 'records'), site = join(dir, 'site'); mkdirSync(recs); const link = structuredClone(good); Object.assign(link.page, { id: 'link', title: 'Link', previousIds: [] }); for (const r of [good, link]) writeFileSync(join(recs, `${r.page.id}.json`), JSON.stringify({ ...r, links: [] }));
const all = node([join(here, 'build-site.mjs'), recs, '--out', site, '--base', 'https://kit.example/docs/']), txt = all.code ? '' : readFileSync(join(site, 'llms.txt'), 'utf8'), reg = all.code ? {} : JSON.parse(readFileSync(join(site, 'components.json'), 'utf8')); ok('a folder of records becomes a site', all.code === 0, all.out);
ok('llms.txt lists every page', ['button', 'link'].every((x) => txt.includes(`(https://kit.example/docs/${x}.md)`))); ok('the registry names every variant', reg.components?.length === 2 && reg.components[0].variants.tone.join() === 'plain,brand,line'); ok('pages link to each other', !all.code && readFileSync(join(site, 'button.html'), 'utf8').includes('href="link.html"'));
writeFileSync(join(recs, 'copy.json'), JSON.stringify(good)); ok('two records with one id are refused', node([join(here, 'build-site.mjs'), recs, '--out', site]).code === 1);

const page = [join(here, 'check-page.mjs'), join(dir, 'button.html'), '--record', join(dir, 'record.json')];

// Launch stand-ins record each attempt. They can start but cannot check a page.
if (!process.argv.includes('--child')) {
  const linked = node([join(here, '../examples/linked/build.mjs'), '--check']);
  ok('both linked comparisons match the measured records', linked.code === 0, linked.out);
  const chosen = join(dir, 'named project'), empty = join(dir, 'empty');
  mkdirSync(empty);
  for (const [folder, name] of [[dir, 'local'], [chosen, 'chosen']]) {
    const pkg = join(folder, 'node_modules/playwright');
    mkdirSync(pkg, { recursive: true });
    writeFileSync(join(pkg, 'index.js'), `
      exports.chromium = { async launch(options) {
        console.log('launch ${name}', JSON.stringify(options));
        if (options.executablePath === 'broken' || (options.channel && process.env.NO_CHROME)) throw Error('unavailable');
        return { version: () => '123.4', contexts: () => [], close() {}, newContext() { throw Error('stand-in'); } };
      } };
    `);
  }
  const env = { ...process.env, NODE_PATH: join(dir, 'node_modules') };
  delete env.PLAYWRIGHT_FROM;
  delete env.CHROME_PATH;
  delete env.NO_CHROME;
  const probe = (extra, expected, code, message) => {
    const r = node(page, { cwd: dir, env: { ...env, ...extra } });
    const calls = r.out.split('\n').filter(x => x.startsWith('launch '));
    ok(message, r.code === code && calls.join('|') === expected && (code !== 3 || r.out.includes('NOT RUN')), r.out);
    return r.out;
  };
  const picked = probe({ PLAYWRIGHT_FROM: 'named project', CHROME_PATH: 'selected' }, 'launch chosen {"executablePath":"selected"}', 1, 'the named project and browser win');
  ok('a failed page names its browser and version', picked.includes('button: 1 problem(s) (Chromium 123.4)'), picked);
  const broken = probe({ CHROME_PATH: 'broken' }, 'launch local {"executablePath":"broken"}', 3, 'a broken browser has no fallback');
  ok('the error names CHROME_PATH', broken.includes('CHROME_PATH'), broken);
  probe({}, 'launch local {"channel":"chrome"}', 1, 'installed Chrome comes first');
  probe({ NO_CHROME: '1' }, 'launch local {"channel":"chrome"}|launch local {}', 1, 'Playwright Chromium follows unavailable Chrome');

  // Run the whole suite as a child, without nesting these probes again.
  const tmp = join(dir, 'tmp'), sibling = 'ui-docs-site-keep';
  mkdirSync(join(tmp, sibling), { recursive: true });
  const child = (args, project, code, result, label, script = fileURLToPath(import.meta.url)) => {
    const r = node([script, ...args, '--child'], {
      cwd: dir, env: { ...env, PLAYWRIGHT_FROM: project, TMPDIR: './tmp', TEMP: './tmp', TMP: './tmp' }
    });
    ok(label, r.code === code && r.out.includes(result) && (code !== 3 || (r.out.includes('NOT RUN') && !r.out.includes('all passed') && !r.out.includes('launch '))), r.out);
    const left = readdirSync(tmp);
    ok(`only the sibling remains after ${label}`, left.length === 1 && left[0] === sibling, left.join(', '));
  };
  child(['--no-browser'], chosen, 0, 'all passed without a browser', 'a pass with --no-browser');
  const copy = join(dir, 'copy');
  cpSync(here, join(copy, 'scripts'), { recursive: true });
  cpSync(neutral, join(copy, 'examples/neutral'), { recursive: true });
  writeFileSync(join(copy, 'examples/neutral/button.md'), 'outdated');
  child(['--no-browser'], chosen, 1, 'FAIL  button.md is the kept file', 'a failure with --no-browser', join(copy, 'scripts/test.mjs'));
  child([], chosen, 1, 'stand-in', 'a page failure');
  child([], empty, 3, 'PLAYWRIGHT_FROM', 'a missing Playwright in PLAYWRIGHT_FROM');
}

if (process.argv[2] === '--no-browser') {
  console.log(failed ? `\n${failed} failed` : '\nall passed without a browser'); process.exit(failed ? 1 : 0);
}

const check = node(page), notRun = check.code === 3;
if (notRun) console.log(`NOT RUN  the browser checks. ${check.out.trim()}`);
else {
  if (!process.argv.includes('--child')) {
    const linked = node([join(here, '../examples/linked/browser.mjs')]);
    ok('the comparison has named controls, working links and fits both schemes', linked.code === 0, linked.out);
  }
  ok('the page has 0 problems', check.code === 0, check.out);
  ok('the result names the browser and version', /^button: .*\(Chromium \d+(?:\.\d+)+\)$/m.test(check.out), check.out);
  const self = node([...page, '--self-test']); ok('every deliberate break is caught', self.code === 0 && !/MISSED|NOT RUN/.test(self.out), self.out);
  const label = '<button class="button" type="button">Save</button>', compare = (b) => { writeFileSync(join(dir, 'forms.json'), JSON.stringify({ head: `<style>${kept('kit.css')}</style>`, base: 'a', items: [{ key: 'one', forms: { a: label, b } }] })); return node([join(here, 'compare-forms.mjs'), join(dir, 'forms.json')]); };
  ok('two equal forms are called the same', compare(label).code === 0); ok('two unequal forms are not', compare(label.replace('"button"', '"button button-brand"')).code === 1);
}
console.log(failed ? `\n${failed} failed` : notRun ? '\nthe rest passed; the browser checks did not run' : '\nall passed'); process.exit(failed ? 1 : notRun ? 3 : 0);
