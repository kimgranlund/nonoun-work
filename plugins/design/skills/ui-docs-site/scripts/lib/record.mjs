// The page record: what a docs page says, before any layout. One shape for every kit.
// problems(record) returns a list of plain sentences; an empty list means the record can be built.
export const BLOCKS = ['text', 'playground', 'matrix', 'examples', 'geometry', 'usage', 'pairs', 'rows', 'table', 'code', 'links', 'details'];

/** Every combination of the options, as { key, set }. The key is the values in option order, joined by "/". */
export const combinations = (options) => options.reduce((list, o) => list.flatMap((c) => o.values.map((v) => ({ ...c, [o.id]: v.value }))), [{}]).map((set) => ({ key: keyOf(options, set), set }));
export const keyOf = (options, set) => options.map((o) => set[o.id]).join('/');
export const defaults = (options) => Object.fromEntries(options.map((o) => [o.id, o.default ?? o.values[0].value]));

/** Every block, with those inside a details block. */
export const blocksOf = (record) => { const walk = (list) => list.flatMap((b) => [b, ...(b.type === 'details' ? walk(b.blocks ?? []) : [])]); return record.sections.flatMap((s) => walk(s.blocks ?? [])); };

/** Fills the lengths that have no value with those a browser measured (check-page.mjs --measure). */
export const withMeasured = (record, m) => { blocksOf(record).filter((b) => b.type === 'geometry').forEach((b, i) => { b.engine = m.engine; for (const l of b.lengths) if (!l.values) { l.values = m.geometry[i]?.[l.name]; l.measured = true; } }); return record; };

/** Every sentence a reader sees, for the private-text check. Code is included: an internal id in a sample is as visible as one in a sentence. */
export const wordsOf = (value) => (typeof value === 'string' ? [value] : Array.isArray(value) ? value.flatMap(wordsOf) : value && typeof value === 'object' ? Object.entries(value).filter(([k]) => !['source', 'href', 'private', 'select', 'measure'].includes(k)).flatMap(([, v]) => wordsOf(v)) : []);

const filled = (b) => ({
  text: () => b.text?.trim(), playground: () => true, matrix: () => b.rows && b.columns, examples: () => b.items?.length, geometry: () => b.contexts?.length && b.lengths?.length, usage: () => b.use?.length || b.avoid?.length,
  pairs: () => b.items?.length, rows: () => b.items?.length, table: () => b.columns?.length && b.rows?.length, code: () => b.code?.trim(), links: () => b.items?.length, details: () => b.summary && b.blocks?.length,
})[b.type]?.();

export function problems(r) {
  const out = [], say = (s) => out.push(s);
  for (const [path, v] of [['kit.name', r.kit?.name], ['kit.version', r.kit?.version], ['page.id', r.page?.id], ['page.title', r.page?.title], ['page.summary', r.page?.summary]]) if (!v) say(`${path} is missing`);
  if (!r.sections?.length) { say('sections is empty'); return out; }
  const ids = new Set(), options = r.options ?? [], forms = r.forms ?? [];
  const id = (x, what) => { if (!/^[a-z][a-z0-9-]*$/.test(x ?? '')) say(`${what} has the id "${x}": use lower-case letters, digits and hyphens`); else if (ids.has(x)) say(`the id "${x}" is used twice`); ids.add(x); };
  for (const s of r.sections) {
    id(s.id, `section "${s.title}"`); for (const a of s.aliases ?? []) id(a, `an alias of section "${s.title}"`);
    if (!s.title) say(`section ${s.id} has no title`);
    if (!s.source) say(`section ${s.id} names no source: say which file or field its facts come from`);
    if (!s.blocks?.length) say(`section ${s.id} is empty: leave it out`);
  }
  for (const old of r.page?.previousIds ?? []) if (!ids.has(old)) say(`#${old} is on the page today and nowhere in the record: add it to a section's aliases, or links to it break`);
  for (const b of blocksOf(r)) { if (!BLOCKS.includes(b.type)) say(`unknown block type "${b.type}"`); else if (!filled(b)) say(`a ${b.type} block is empty: leave it out`); }
  for (const o of options) { if (!o.id || !o.label || !o.values?.length) say(`option "${o.id ?? o.label}" needs an id, a label and values`); else if (o.default !== undefined && !o.values.some((v) => v.value === o.default)) say(`option ${o.id} has the default "${o.default}", which is not one of its values`); }
  const uses = blocksOf(r).some((b) => ['playground', 'matrix'].includes(b.type));
  if (uses) {
    if (!forms.length) say('a playground needs at least one form (a way to write the code)');
    const all = combinations(options);
    if (all.length > 600) say(`the options make ${all.length} combinations: show fewer options in the picker (600 is the limit)`);
    for (const { key } of all) {
      const x = r.renderings?.[key]; if (!x) { say(`renderings has nothing for ${key}`); continue; }
      if (!x.preview) say(`rendering ${key} has no preview`);
      for (const f of forms) { if (!(f.id in (x.code ?? {}))) say(`rendering ${key} says nothing about the form ${f.id}: give its code, or null when it has none`); else if (x.code[f.id] === null && !f.missing) say(`the form ${f.id} has no code for ${key}: write in forms[].missing why, in one sentence`); }
    }
    for (const key of Object.keys(r.renderings ?? {})) if (!all.some((c) => c.key === key)) say(`rendering ${key} matches no combination of the options`);
  }
  for (const b of blocksOf(r)) {
    if (b.type === 'matrix') for (const side of ['rows', 'columns']) if (!options.some((o) => o.id === b[side])) say(`the matrix's ${side} name an option that isn't there: ${b[side]}`);
    if (b.type === 'geometry') for (const l of b.lengths) { if (!l.measure) say(`the length "${l.name}" says nothing to measure`); for (const c of b.contexts) if (l.values && !(c.id in l.values)) say(`the length "${l.name}" has no value for ${c.id}: give it, or null where it doesn't apply`); }
    if (b.type === 'table') for (const row of b.rows) if (row.length !== b.columns.length) say(`a table row has ${row.length} cells under ${b.columns.length} headings: ${row[0]}`);
  }
  for (const p of r.private ?? []) { const re = new RegExp(p); const hits = [...new Set(wordsOf({ ...r, private: [] }).filter((w) => re.test(w)))]; if (hits.length) say(`text marked private (/${p}/) would be shown in ${hits.length} place(s), such as: ${hits[0].slice(0, 120)}`); }
  return [...new Set(out)];
}
