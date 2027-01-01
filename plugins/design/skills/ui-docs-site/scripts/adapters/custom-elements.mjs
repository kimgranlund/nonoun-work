#!/usr/bin/env node
import '../node-version.mjs';
// Starts a page record from a Custom Elements Manifest (custom-elements.json), the file most web-component tools write.
//   node custom-elements.mjs custom-elements.json my-button --content "Save changes" [--options variant,size,disabled] [--set "label='Hi'"] [--kit "Kit name"] [--version 1.0.0] > record.json
// --options picks what the example lets a reader change (default: the attributes with a short list of values); --set adds attributes to every example;
// --before and --after put HTML around it, such as the button that opens a dialog.
// It writes only what the manifest says. When to use the component, the keyboard and the lengths are not in the format: add them, or leave them out and say so.
import { readFileSync } from 'node:fs';
import { flags } from '../lib/browser.mjs';
import { combinations } from '../lib/record.mjs';
const o = flags(process.argv.slice(2)), [file, tag] = o._;
if (!tag) { console.error('usage: node custom-elements.mjs custom-elements.json <tag-name> [--content html] [--options a,b] [--set "open label=\'Hi\'"] [--kit name] [--version x]'); process.exit(2); }
const all = JSON.parse(readFileSync(file, 'utf8')).modules.flatMap((m) => m.declarations ?? []).filter((d) => d.tagName), d = all.find((x) => x.tagName === tag);
if (!d) { console.error(`no <${tag}> in ${file}. It has: ${all.map((x) => x.tagName).join(', ')}`); process.exit(1); }
const one = (s) => String(s ?? '').replace(/\s+/g, ' ').trim(), esc = (s) => String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;'), typeOf = (a) => a.type?.text ?? '', bare = (s) => String(s ?? '').replace(/^(['"`])([\s\S]*)\1$/, '$2');
const field = (a) => (d.members ?? []).find((m) => m.kind === 'field' && (m.attribute === a.name || m.name === (a.fieldName ?? a.name))), hidden = (x) => x.privacy === 'private' || x.privacy === 'protected' || x.name?.startsWith('#') || x.name?.startsWith('_');
const attributes = (d.attributes ?? []).map((a) => ({ ...field(a), ...a, default: a.default ?? field(a)?.default, description: a.description ?? field(a)?.description }));
const values = (a) => { const parts = typeOf(a).split('|').map((x) => x.trim()).filter((x) => x && x !== 'undefined' && x !== 'null'); if (parts.length === 1 && parts[0] === 'boolean') return ['off', 'on']; return parts.length > 1 && parts.every((x) => /^(['"]).*\1$/.test(x)) ? parts.map(bare) : null; };
const isFlag = (a) => values(a)?.[0] === 'off', wanted = o.options === undefined ? attributes.filter((a) => values(a) && !isFlag(a)).slice(0, 3).map((a) => a.name) : o.options.split(',').filter(Boolean);
const picked = wanted.map((n) => { const a = attributes.find((x) => x.name === n); if (!a || !values(a)) { console.error(`${tag} has no attribute "${n}" with a list of values. It has: ${attributes.filter(values).map((x) => x.name).join(', ')}`); process.exit(1); } return a; });
const options = picked.map((a) => { const vs = values(a), on = bare(a.default); return { id: a.name, label: a.name, default: isFlag(a) ? (on === 'true' ? 'on' : 'off') : vs.includes(on) ? on : vs[0], values: vs.map((value) => ({ value, label: value, ...(isFlag(a) && value === 'on' && a.description && { use: one(a.description) }) })) }; });
const attrs = (set) => picked.map((a) => { const v = set[a.name], opt = options.find((x) => x.id === a.name); return isFlag(a) ? (v === 'on' ? ` ${a.name}` : '') : v === opt.default && a.default !== undefined ? '' : ` ${a.name}="${esc(v)}"`; }).join('');
const renderings = Object.fromEntries(combinations(options).map(({ key, set }) => { const code = `${o.before ? `${o.before}\n` : ''}<${tag}${o.set ? ` ${o.set}` : ''}${attrs(set)}>${o.content ?? ''}</${tag}>${o.after ? `\n${o.after}` : ''}`; return [key, { preview: code, code: { html: code } }]; }));
const rows = (list, name, meta, fallback) => (list ?? []).filter((x) => !hidden(x)).map((x) => ({ name: name(x), meta: meta(x).filter(Boolean), text: one(x.description) || fallback })), code = (s) => `\`${s}\``;
const events = rows(d.events, (e) => e.name, (e) => ['Event', e.type?.text && e.type.text !== 'CustomEvent' && code(one(e.type.text))]).filter((e) => e.name), methods = rows((d.members ?? []).filter((m) => m.kind === 'method' && m.description), (m) => `${m.name}(${(m.parameters ?? []).map((p) => p.name).join(', ')})`, () => ['Method']);
const parts = [...rows(d.slots, (s) => s.name || '(default)', () => ['Slot']), ...rows(d.cssParts, (s) => `::part(${s.name})`, () => ['Styleable part'])], tokens = rows(d.cssProperties, (s) => s.name, (s) => ['Style property', s.default && `Default ${code(one(s.default))}`]);
const src = (x) => `custom-elements.json ${tag} ${x}`, section = (id, title, source, blocks) => ({ id, title, source: src(source), blocks });
const two = options.filter((x) => x.values.length > 1 && !isFlag(picked[options.indexOf(x)])), matrix = two[0] && options.find((x) => x !== two[0]);
const sections = [
  section('example', 'Example', 'attributes', [{ type: 'playground' }]),
  matrix && section('variants', 'Variants', 'attributes', [{ type: 'text', text: 'Press a cell to load it into the example.' }, { type: 'matrix', rows: two[0].id, columns: (two[1] ?? matrix).id }]),
  attributes.length && section('attributes', 'Attributes', 'attributes', [{ type: 'rows', items: rows(attributes, (a) => a.name, (a) => [values(a) && !isFlag(a) ? values(a).join(' · ') : code(one(typeOf(a)) || 'string'), a.default !== undefined && a.default !== "''" && `Default ${code(bare(a.default))}`], 'No description in the manifest.') }]),
  (events.length || methods.length) && section('events', events.length ? (methods.length ? 'Events and methods' : 'Events') : 'Methods', 'events, members', [{ type: 'rows', items: [...events, ...methods] }]),
  parts.length && section('parts', 'Slots and parts', 'slots, cssParts', [{ type: 'rows', items: parts }]),
  tokens.length && section('style-properties', 'Style properties', 'cssProperties', [{ type: 'rows', items: tokens }]),
].filter(Boolean);
console.log(JSON.stringify({
  kit: { name: o.kit ?? 'TODO: kit name', version: o.version ?? 'TODO: version' },
  page: { id: tag, title: tag, kind: 'Component', ...(typeof d.status === 'string' && { status: d.status }), ...(d.since && { since: String(d.since) }), summary: one(d.summary ?? d.description) || 'TODO: one sentence that says what it is for' },
  options, renderings, forms: [{ id: 'html', label: 'HTML', lang: 'html' }], sections,
}, null, 1));
console.error(`${tag}: ${attributes.length} attributes, ${events.length} events, ${methods.length} methods, ${parts.length} slots and parts, ${tokens.length} style properties. Not in this format: when to use it, keyboard, what each value is for, lengths.`);
