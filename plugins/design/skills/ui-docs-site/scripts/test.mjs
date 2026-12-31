#!/usr/bin/env node
// Tests this skill on its own neutral example.
//   node test.mjs                 everything; without Playwright the browser part is NOT RUN and the exit code is 3
//   node test.mjs --no-browser    only the part that needs no browser
import { execFileSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { problems } from './lib/record.mjs';
import { markdown } from './lib/markdown.mjs';
const here = dirname(fileURLToPath(import.meta.url)), neutral = join(here, '../examples/neutral'), dir = mkdtempSync(join(tmpdir(), 'ui-docs-site-')); let failed = 0;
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

const audit = node([join(here, 'audit.mjs'), join(dir, 'button.html')]); ok('the audit finds the Markdown version', /ok +Markdown version: button\.md/.test(audit.out), audit.out); writeFileSync(join(dir, 'bare.html'), '<title>x</title><div id="app"></div><a href="#/a"></a><a href="#/b"></a><a href="#/c"></a><a href="#/d"></a>'); const poor = node([join(here, 'audit.mjs'), join(dir, 'bare.html')]); ok('the audit names the gaps of an empty shell', ['almost no text', '#/ addresses', 'no Markdown', 'h1: none'].every((x) => poor.out.includes(x)), poor.out);

// A site: two pages, an index, llms.txt and the registry, with links that resolve.
const recs = join(dir, 'records'), site = join(dir, 'site'); mkdirSync(recs); const link = structuredClone(good); Object.assign(link.page, { id: 'link', title: 'Link', previousIds: [] }); for (const r of [good, link]) writeFileSync(join(recs, `${r.page.id}.json`), JSON.stringify({ ...r, links: [] }));
const all = node([join(here, 'build-site.mjs'), recs, '--out', site, '--base', 'https://kit.example/docs/']), txt = all.code ? '' : readFileSync(join(site, 'llms.txt'), 'utf8'), reg = all.code ? {} : JSON.parse(readFileSync(join(site, 'components.json'), 'utf8')); ok('a folder of records becomes a site', all.code === 0, all.out);
ok('llms.txt lists every page', ['button', 'link'].every((x) => txt.includes(`(https://kit.example/docs/${x}.md)`))); ok('the registry names every variant', reg.components?.length === 2 && reg.components[0].variants.tone.join() === 'plain,brand,line'); ok('pages link to each other', !all.code && readFileSync(join(site, 'button.html'), 'utf8').includes('href="link.html"'));
writeFileSync(join(recs, 'copy.json'), JSON.stringify(good)); ok('two records with one id are refused', node([join(here, 'build-site.mjs'), recs, '--out', site]).code === 1);

// The child gets no Playwright: `dir` is a temporary folder with none. TMPDIR nests its files in `dir`, so even a loop of children would end.
if (process.argv[2] === '--no-browser') {
  const none = node([fileURLToPath(import.meta.url)], { cwd: dir, env: { ...process.env, PLAYWRIGHT_FROM: '', NODE_PATH: '', TMPDIR: dir } }); ok('without Playwright the whole test is not a pass', none.code === 3 && none.out.includes('NOT RUN') && !none.out.includes('all passed'), none.out);
  console.log(failed ? `\n${failed} failed` : '\nall passed without a browser'); process.exit(failed ? 1 : 0);
}

const page = [join(here, 'check-page.mjs'), join(dir, 'button.html'), '--record', join(dir, 'record.json')], check = node(page), notRun = check.code === 3;
if (notRun) console.log(`NOT RUN  the browser checks. ${check.out.trim()}`);
else {
  ok('the page has 0 problems', check.code === 0, check.out); const self = node([...page, '--self-test']); ok('every deliberate break is caught', self.code === 0 && !/MISSED|NOT RUN/.test(self.out), self.out);
  const label = '<button class="button" type="button">Save</button>', compare = (b) => { writeFileSync(join(dir, 'forms.json'), JSON.stringify({ head: `<style>${kept('kit.css')}</style>`, base: 'a', items: [{ key: 'one', forms: { a: label, b } }] })); return node([join(here, 'compare-forms.mjs'), join(dir, 'forms.json')]); };
  ok('two equal forms are called the same', compare(label).code === 0); ok('two unequal forms are not', compare(label.replace('"button"', '"button button-brand"')).code === 1);
}
console.log(failed ? `\n${failed} failed` : notRun ? '\nthe rest passed; the browser checks did not run' : '\nall passed'); process.exit(failed ? 1 : notRun ? 3 : 0);
