// The Markdown page, for coding agents and for anyone without a browser. Nothing may hide behind a picker, a tab or a drawing here.
import { combinations, defaults, keyOf } from './record.mjs';
const cell = (s) => String(s ?? '').replace(/\|/g, '\\|').replace(/\s*\n\s*/g, ' '), fence = (lang, code) => { const f = code.includes('```') ? '````' : '```'; return `${f}${lang ?? ''}\n${code}\n${f}`; };
const table = (head, rows) => [`| ${head.map(cell).join(' | ')} |`, `|${head.map(() => '---|').join('')}`, ...rows.map((r) => `| ${r.map(cell).join(' | ')} |`)].join('\n');
export const at = (values, context, scale) => { const v = values?.[context]; return v && typeof v === 'object' ? v[scale] : v; };
export const num = (x) => (typeof x === 'number' ? String(Math.round(x * 100) / 100) : x ?? '');

export function markdown(r) {
  const out = [], options = r.options ?? [], forms = r.forms ?? [], base = defaults(options), put = (...x) => out.push(...x, '');
  const block = {
    text: (b) => put(b.text),
    code: (b) => put(...(b.label ? [`${b.label}:`, ''] : []), fence(b.lang, b.code)),
    playground: () => {
      const first = r.renderings[keyOf(options, base)]; put(fence(forms[0].lang, first.code[forms[0].id]));
      for (const o of options) put(`**${o.label}**`, '', table(['Value', 'Use it for'], o.values.map((v) => [`\`${v.value}\`${v.value === base[o.id] ? ' (default)' : ''}`, v.use ?? v.label ?? ''])));
      // One change at a time from the default: enough to see what each value adds, without printing every combination.
      const seen = new Set([first.code[forms[0].id]]);
      for (const o of options) for (const v of o.values) { const x = r.renderings[keyOf(options, { ...base, [o.id]: v.value })], c = x.code[forms[0].id]; if (c && !seen.has(c)) { seen.add(c); put(`${o.label}: ${v.label ?? v.value}`, '', fence(forms[0].lang, c)); } }
      if (forms.length > 1) { put('**Other ways to write it**'); for (const f of forms.slice(1)) { const hit = combinations(options).map((c) => r.renderings[c.key]).find((x) => x.code[f.id] !== null); put([`${f.label}.`, f.note, f.missing && `Not every variant has this form: ${f.missing}`].filter(Boolean).join(' '), '', hit ? fence(f.lang, hit.code[f.id]) : ''); } }
    },
    matrix: () => {}, // the playground's tables and samples say the same in words
    examples: (b) => { for (const x of b.items) put(`**${x.title}.**${x.text ? ` ${x.text}` : ''}`, '', fence(x.lang ?? 'html', x.code)); },
    geometry: (b) => {
      if (b.text) put(b.text);
      const s = b.scale, points = s ? (s.show ?? [s.default]) : [null];
      put(table(['Length', ...(b.lengths.some((l) => l.how) ? ['How it is made'] : []), ...(b.lengths.some((l) => l.token) ? ['Token'] : []), ...b.contexts.flatMap((c) => points.map((p) => (p === null ? c.label : `${c.label}, ${p}${s.unit ?? ''}`)))],
        b.lengths.map((l) => [l.name, ...(b.lengths.some((x) => x.how) ? [l.how ?? ''] : []), ...(b.lengths.some((x) => x.token) ? [l.token ? `\`${l.token}\`` : ''] : []), ...b.contexts.flatMap((c) => points.map((p) => num(at(l.values, c.id, p))))])));
      put(b.lengths.some((l) => l.measured) ? `Values are px, measured in ${b.engine ?? 'a browser'}.` : 'Values are px, worked out from the kit’s own formulas.');
    },
    usage: (b) => put([...(b.use ?? []).map((x) => `- Use: ${x}`), ...(b.avoid ?? []).map((x) => `- Avoid: ${x}`)].join('\n')),
    pairs: (b) => { for (const x of b.items) put(`**${x.title}.** ${x.why ?? ''}`.trim(), '', 'Don’t:', '', fence(x.lang ?? 'html', x.bad), '', 'Do:', '', fence(x.lang ?? 'html', x.good)); },
    rows: (b) => put(b.items.map((x) => `- **${x.name}**${x.meta?.length ? ` (${x.meta.join('; ')})` : ''}: ${[x.text].flat().join(' ')}`).join('\n')),
    table: (b) => put(table(b.columns, b.rows)),
    links: (b) => put(b.items.map((x) => `- [${x.label}](${x.markdown ?? x.href})${x.text ? `: ${x.text}` : ''}`).join('\n')),
    details: (b) => { put(`**${b.summary}**`); b.blocks.forEach(run); },
  };
  const run = (b) => block[b.type](b);
  put(`# ${r.page.title}`); put(`> ${r.page.summary}`);
  put([`${r.kit.name} ${r.kit.version}`, r.page.group, r.page.status, r.page.since && `since ${r.page.since}`].filter(Boolean).join(' · '));
  if (r.links?.length) put(r.links.map((l) => `- ${l.label}: ${l.href}`).join('\n'));
  for (const s of r.sections) { put(`<a id="${s.id}"></a>`, '', `## ${s.title}`); s.blocks.forEach(run); }
  return out.join('\n').replace(/\n{3,}/g, '\n\n').trim() + '\n';
}
