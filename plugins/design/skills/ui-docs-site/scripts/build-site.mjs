#!/usr/bin/env node
import './node-version.mjs';
// Builds a site from a folder of page records: every page as HTML and Markdown, an index, llms.txt and components.json.
//   node build-site.mjs records/ --out site/ [--skin skin.mjs] [--base https://kit.example/docs/] [--summary "One sentence about the kit."]
// Navigation, the next link and both agent files come from the records, so a new record is the only step a new page needs.
// records/<id>.json is a page; records/<id>.measured.json, when there is one, holds the lengths a browser measured for it.
import { existsSync, readdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { flags } from './lib/browser.mjs';
import { blocksOf, problems } from './lib/record.mjs';
import { loadRecord, loadSkin, writePage } from './lib/write.mjs';
const o = flags(process.argv.slice(2)), from = o._[0]; if (!from || !o.out) { console.error('usage: node build-site.mjs <folder of records> --out folder [--skin skin.mjs] [--base address] [--summary text]'); process.exit(2); }
const records = readdirSync(from).filter((f) => f.endsWith('.json') && !f.endsWith('.measured.json')).sort().map((f) => { const m = join(from, f.replace(/\.json$/, '.measured.json')); return { file: f, r: loadRecord(join(from, f), existsSync(m) ? m : undefined) }; });
const bad = records.flatMap(({ file, r }) => problems(r).map((x) => `${file}: ${x}`)), say = (s) => bad.push(s);
if (!records.length) say(`no records in ${from}`);
const ids = new Map(); for (const { file, r } of records) { if (r.page?.id === 'index') say(`${file}: the id "index" is the index page's`); if (ids.has(r.page?.id)) say(`${file}: the page id "${r.page.id}" is also in ${ids.get(r.page.id)}`); ids.set(r.page?.id, file); }
const kits = new Set(records.map(({ r }) => `${r.kit?.name} ${r.kit?.version}`)); if (kits.size > 1) say(`the records come from different kits or versions: ${[...kits].join(', ')}`);
if (o.base && !o.base.endsWith('/')) say('--base must end in "/"');
if (bad.length) { console.error([...new Set(bad)].join('\n')); process.exit(1); }

const pages = records.map((x) => x.r).sort((a, b) => (a.page.order ?? 1e6) - (b.page.order ?? 1e6) || a.page.title.localeCompare(b.page.title, 'en')), groups = [...new Set(pages.map((r) => r.page.group ?? 'Components'))], inGroup = (g) => pages.filter((r) => (r.page.group ?? 'Components') === g), line = groups.flatMap(inGroup);
const { kit } = line[0], base = o.base ?? '', out = resolve(o.out), skin = await loadSkin(o.skin), nav = (id) => groups.map((g) => ({ group: g, items: inGroup(g).map((r) => (r.page.id === id ? { label: r.page.title, current: true } : { label: r.page.title, href: `${r.page.id}.html` })) }));
const summary = o.summary ?? kit.summary ?? `The components of ${kit.name}.`, shared = { ...kit, home: kit.home ?? 'index.html', llms: `${base}llms.txt` };
for (const [i, r] of line.entries()) writePage({ ...r, kit: shared, nav: nav(r.page.id), next: line[i + 1] && { label: line[i + 1].page.title, href: `${line[i + 1].page.id}.html` } }, skin, out);
writePage({ kit: shared, page: { id: 'index', title: kit.name, kind: 'Page', summary }, nav: nav(), sections: groups.map((g, i) => ({ id: /^[a-z]/.test(g.toLowerCase()) ? g.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/-$/, '') : `group-${i + 1}`, title: g, source: 'the records', blocks: [{ type: 'links', items: inGroup(g).map((r) => ({ label: r.page.title, href: `${r.page.id}.html`, text: r.page.summary })) }] })), links: [{ label: 'llms.txt', href: 'llms.txt' }, { label: 'components.json', href: 'components.json' }] }, skin, out);
// llms.txt: a name, a summary, then lists of links. An agent that is given only an address reads this first.
const plain = (s) => String(s).replace(/\s+/g, ' ').trim();
writeFileSync(join(out, 'llms.txt'), `# ${kit.name}\n\n> ${plain(summary)}\n\nVersion ${kit.version}. Each link below is one component's whole page as Markdown. The same page as HTML has the same address with .html. To choose a component, read components.json first: it is smaller than the pages and names every variant.\n\n## Data\n\n- [components.json](${base}components.json): every component, with its id, group, status, variants and addresses\n\n${groups.map((g) => `## ${g}\n\n${inGroup(g).map((r) => `- [${r.page.title}](${base}${r.page.id}.md): ${plain(r.page.summary)}`).join('\n')}`).join('\n\n')}\n`);
writeFileSync(join(out, 'components.json'), `${JSON.stringify({ kit: kit.name, version: kit.version, components: line.map((r) => ({ id: r.page.id, title: r.page.title, group: r.page.group ?? 'Components', ...(r.page.status && { status: r.page.status }), ...(r.page.since && { since: r.page.since }), summary: plain(r.page.summary), variants: Object.fromEntries((r.options ?? []).map((x) => [x.id, x.values.map((v) => v.value)])), sections: r.sections.map((s) => s.id), html: `${base}${r.page.id}.html`, markdown: `${base}${r.page.id}.md`, ...(r.page.contract && { contract: r.page.contract }) })) }, null, 1)}\n`);
// A relative link between pages must reach one of them.
const files = new Set([...line.map((r) => r.page.id), 'index'].flatMap((id) => [`${id}.html`, `${id}.md`]).concat('llms.txt', 'components.json')), lost = line.flatMap((r) => [...blocksOf(r).flatMap((b) => (b.type === 'links' ? b.items : [])), ...(r.links ?? [])].map((x) => x.href).filter((h) => h && !/^([a-z]+:|#|\/)/i.test(h) && !files.has(h.split('#')[0]) && !existsSync(join(out, h.split('#')[0]))).map((h) => `${r.page.id} links to ${h}, which the site doesn't have`));
console.log(`${line.length} pages in ${groups.length} group(s), an index, llms.txt and components.json in ${out}`); if (lost.length) { console.error(lost.map((x) => `problem  ${x}`).join('\n')); process.exit(1); }
