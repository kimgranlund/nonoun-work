#!/usr/bin/env node
import './node-version.mjs';
// Builds one docs page from a page record: <id>.html and <id>.md, from the same facts.
//   node build.mjs record.json [--skin skin.mjs] [--measured measured.json] [--out folder]
import { resolve } from 'node:path';
import { flags } from './lib/browser.mjs';
import { problems } from './lib/record.mjs';
import { loadRecord, loadSkin, writePage } from './lib/write.mjs';
const o = flags(process.argv.slice(2)); if (!o._[0]) { console.error('usage: node build.mjs record.json [--skin skin.mjs] [--measured measured.json] [--out folder]'); process.exit(2); }
const record = loadRecord(o._[0], o.measured), bad = problems(record);
if (bad.length) { console.error(bad.map((x) => `record: ${x}`).join('\n')); process.exit(1); }
writePage(record, await loadSkin(o.skin), resolve(o.out ?? '.'));
console.log(`${record.page.id}: ${record.sections.length} sections, ${Object.keys(record.renderings ?? {}).length} renderings, ${(record.forms ?? []).length} form(s)`);
