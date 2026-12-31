// Writes one page as HTML and Markdown, from a record that has no problems.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { html } from './html.mjs';
import { markdown } from './markdown.mjs';
import { withMeasured } from './record.mjs';
const here = dirname(fileURLToPath(import.meta.url)), read = (f) => readFileSync(join(here, f), 'utf8');
export const loadRecord = (file, measured) => { const r = JSON.parse(readFileSync(file, 'utf8')); return measured ? withMeasured(r, JSON.parse(readFileSync(measured, 'utf8'))) : r; };
export const loadSkin = async (file) => (file ? (await import(pathToFileURL(resolve(file)).href)).default : {});
export const writePage = (record, skin, out) => {
  mkdirSync(out, { recursive: true });
  writeFileSync(join(out, `${record.page.id}.html`), html(record, skin, { css: read('page.css'), js: read('page.js').replace('/* DRAWING */', () => read('drawing.js')) }));
  writeFileSync(join(out, `${record.page.id}.md`), markdown(record));
};
