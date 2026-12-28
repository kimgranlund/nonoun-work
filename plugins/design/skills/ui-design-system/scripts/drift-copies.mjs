// Copies: texts, values and formulas that are written in the guide's sources and in the product's sources.
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { extname, join, relative, resolve } from 'node:path';

const READ = '.html .css .scss .less .js .mjs .jsx .ts .tsx .vue .svelte .astro .json .md .mdx'.split(' ');
const FORMULA = /(?<![\w$-])(?:Math\.\w+|calc|clamp|min|max|color-mix)(?=\()/g;
const DECLARED = /(?<!\w)--[\w-]+\s*:[^;}]+/g;
const COLOUR = /#(?:[\da-f]{8}|[\da-f]{6}|[\da-f]{3,4})(?![\w-])|(?<![\w-])(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\([^()]*\)/gi;
const BETWEEN_TAGS = />([^>{}]+)</g;
const QUOTED = /(\bclass(?:Name)?\s*=\s*\{?\s*)?(["'`])((?:(?!\2)[^\\\n]|\\.)+)\2/g;
const WORD = /^\p{L}[\p{L}\p{M}'’-]*[.,:;!?…]*$/u;

// The end of a call that starts at `start`, if it has one.
function closing(source, start) {
  let depth = 0;
  for (const m of source.slice(start).matchAll(/[()]/g)) {
    depth += m[0] === '(' ? 1 : -1;
    if (!depth) return start + m.index + 1;
  }
}

/** What one source holds, in its order: { kind, text, line, end }. What contains another item comes before it. */
export function extract(original, extension) {
  const source = original.replace(/<!--.*?-->|\/\*.*?\*\//gs, (comment) => comment.replace(/[^\n]/g, ' '));
  const found = [];
  const add = (kind, start, raw) => {
    const text = raw.trim().replace(/\s+/g, ' ');
    if (kind === 'text' && text.split(' ').filter((word) => WORD.test(word)).length < 3) return;
    found.push({ kind, text, line: source.slice(0, start).split('\n').length, start, end: start + raw.length });
  };
  for (const m of source.matchAll(DECLARED)) add('value', m.index, m[0]);
  for (const m of source.matchAll(FORMULA)) {
    const end = closing(source, m.index);
    if (end) add('formula', m.index, source.slice(m.index, end));
  }
  for (const m of source.matchAll(COLOUR)) add('value', m.index, m[0]);
  for (const m of source.matchAll(BETWEEN_TAGS)) add('text', m.index + 1, m[1]);
  for (const m of source.matchAll(QUOTED)) if (!m[1]) add('text', m.index + 1, m[3]);
  if (extension.startsWith('.md'))
    for (const m of source.matchAll(/[^\n|]+/g)) {
      const [mark] = m[0].match(/[\s#>*\d.-]*/);
      add('text', m.index + mark.length, m[0].slice(mark.length));
    }
  return found.sort((a, b) => a.start - b.start || b.end - a.end);
}
// Spaces and capitals do not make another value or formula.
const key = ({ kind, text }) => `${kind} ${kind === 'text' ? text : text.replace(/\s/g, '').toLowerCase()}`;

function filesOf(paths, folder, refuse) {
  const files = [];
  const walk = (path) => {
    if (!statSync(path).isDirectory()) return files.push(path);
    for (const name of readdirSync(path))
      if (name !== 'node_modules' && !name.startsWith('.')) walk(join(path, name));
  };
  for (const path of paths ?? []) {
    if (!existsSync(resolve(folder, path))) refuse(`copies: no file or folder ${path}`);
    walk(resolve(folder, path));
  }
  return [...new Set(files)];
}

/** `sources` is { guide: [paths], product: [paths], records: [{ text or file, reason }] }. */
export function copies({ guide, product, records = [] }, folder, refuse) {
  const named = filesOf(guide, folder, refuse);
  const others = filesOf(product, folder, refuse).filter((file) => !named.includes(file)); // a guide inside the product
  const extension = (file) => extname(file).toLowerCase();
  const readable = (files) => files.filter((file) => READ.includes(extension(file)));
  const files = { guide: readable(named), product: readable(others) };
  for (const host of ['guide', 'product']) if (!files[host].length) refuse(`copies: no ${host} file to read`);
  for (const record of records)
    if (!(record.text || record.file) || !record.reason?.trim())
      refuse(`copies: a record needs "text" or "file", and a "reason": ${JSON.stringify(record)}`);
  const show = (file) => relative(folder, file);
  const read = (file) => extract(readFileSync(file, 'utf8'), extension(file));

  const inProduct = new Map();
  for (const file of files.product)
    for (const item of read(file)) if (!inProduct.has(key(item))) inProduct.set(key(item), `${show(file)}:${item.line}`);
  const found = new Map();
  const leftOut = records.map((record) => ({ ...record, count: 0 }));
  for (const file of files.guide) {
    const here = [];
    for (const item of read(file)) {
      const other = inProduct.get(key(item));
      if (!other || here.some((outer) => item.end <= outer.end)) continue; // part of a copy
      here.push(item);
      const record = leftOut.find((r) => (!r.file || r.file === show(file)) && (!r.text || key({ ...item, text: r.text }) === key(item)));
      if (record) record.count++;
      else if (!found.has(key(item)))
        found.set(key(item), { kind: item.kind, text: item.text, guide: `${show(file)}:${item.line}`, product: other });
    }
  }
  const skipped = named.length + others.length - files.guide.length - files.product.length;
  return { found: [...found.values()], leftOut, files: { guide: files.guide.length, product: files.product.length, skipped } };
}
