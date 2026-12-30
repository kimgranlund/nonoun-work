// The smallest useful adapter: reads one contract, writes one page record. node adapter.mjs > record.json
import { readFileSync } from 'node:fs';
const c = JSON.parse(readFileSync(new URL('./contract.json', import.meta.url), 'utf8')), P = c.props, plus = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M7 2h2v5h5v2H9v5H7V9H2V7h5z"/></svg>';
const classes = (s) => ['button', P.tone.classes[s.tone], P.size.classes[s.size]].filter(Boolean).join(' '), html = (s) => `<button class="${classes(s)}" type="button"${s.state === 'disabled' ? ' disabled' : ''}>Save changes</button>`;
const list = (p) => Object.entries(p.values).map(([value, use]) => ({ value, label: value, use }));
const options = [{ id: 'tone', label: 'Tone', default: P.tone.default, values: list(P.tone) }, { id: 'size', label: 'Size', default: P.size.default, values: list(P.size) }, { id: 'state', label: 'State', default: 'default', values: [{ value: 'default', label: 'Default' }, { value: 'disabled', label: 'Disabled', use: P.disabled.description }] }];
const renderings = {}; for (const tone of options[0].values) for (const size of options[1].values) for (const state of options[2].values) { const s = { tone: tone.value, size: size.value, state: state.value }; renderings[Object.values(s).join('/')] = { preview: html(s), code: { html: html(s), template: `button(${JSON.stringify({ label: 'Save changes', ...Object.fromEntries(Object.entries(s).filter(([k, v]) => k !== 'state' && v !== P[k].default)), ...(s.state === 'disabled' && { disabled: true }) })})` } }; }
const range = (f) => Object.fromEntries(Array.from({ length: 13 }, (_, i) => i + 12).map((F) => [F, f(F)])), at = (key, extra = 0) => ({ medium: range((F) => c.lengths.medium[key] * F + extra), small: range((F) => c.lengths.small[key] * F + extra) });
const record = {
  kit: { name: 'Sample kit', version: c.since, home: 'https://example.com/', llms: 'https://example.com/llms.txt' },
  page: { id: 'button', title: c.name, kind: 'Component', group: 'Actions', status: c.status, since: c.since, summary: c.description, previousIds: ['alternatives'] },
  links: [{ label: 'Contract', href: 'contract.json' }], nav: [{ group: 'Actions', items: [{ label: 'Button', current: true }, { label: 'Link', href: 'https://example.com/link' }] }, { group: 'Forms', items: [{ label: 'Text field', href: 'https://example.com/text-field' }] }], next: { label: 'Link', href: 'https://example.com/link' },
  options, renderings, forms: [{ id: 'html', label: 'HTML', lang: 'html', note: 'Works in any page that links `kit.css`.' }, { id: 'template', label: 'Template', lang: 'js', note: 'Returns the same HTML from a build script.' }],
  sections: [
    { id: 'example', title: 'Example', source: 'contract props', blocks: [{ type: 'playground' }, { type: 'details', summary: 'Setup', blocks: [{ type: 'code', label: 'HTML', lang: 'html', code: '<link rel="stylesheet" href="kit.css">' }] }] },
    { id: 'variants', title: 'Variants', source: 'contract props', blocks: [{ type: 'text', text: 'Press a cell to load it into the example.' }, { type: 'matrix', rows: 'tone', columns: 'size', fixed: { state: 'default' } }] },
    { id: 'geometry', title: 'Geometry', source: 'contract lengths', blocks: [{ type: 'geometry', text: 'Every length but the border follows the text size.', root: '.button', axis: 'x', parts: [{ name: 'icon', select: '.button svg' }, { name: 'label', select: 'text(.button span)' }], scale: { label: 'Text size', unit: 'px', min: 12, max: 24, default: 16, show: [16, 20] },
      contexts: ['medium', 'small'].map((size) => ({ id: size, label: size, html: `<button class="${classes({ tone: 'line', size })}">${plus}<span>Add</span></button>` })),
      lengths: [{ name: 'Height', measure: 'height', values: at('height') }, { name: 'Side padding', how: 'The border is outside it.', measure: 'start space', values: at('side') }, { name: 'Gap', measure: 'space after icon', values: at('gap') }, { name: 'Icon', measure: 'icon width', values: at('icon') }, { name: 'Corner', measure: 'corner', values: at('corner') }, { name: 'Border', measure: 'border', values: { medium: range(() => 1), small: range(() => 1) } }] }] },
    { id: 'usage', title: 'Usage', source: 'contract use, avoid, mistakes', aliases: ['alternatives'], blocks: [{ type: 'usage', use: c.use, avoid: c.avoid }, { type: 'pairs', items: c.mistakes.map((m) => ({ ...m, show: true })) }] },
    { id: 'props', title: 'Props', source: 'contract props', blocks: [{ type: 'rows', items: Object.entries(P).map(([name, p]) => ({ name, meta: [p.type ?? Object.keys(p.values).join(' · '), `Default ${p.default}`], text: p.description })) }] },
    { id: 'states', title: 'States and events', source: 'contract states, events', blocks: [{ type: 'rows', items: [...Object.entries(c.states).map(([name, text]) => ({ name, meta: ['State'], text })), ...Object.entries(c.events).map(([name, text]) => ({ name, meta: ['Event'], text }))] }] },
    { id: 'keyboard', title: 'Keyboard', source: 'contract keyboard', blocks: [{ type: 'table', columns: ['Key', 'What it does'], rows: c.keyboard }] },
  ],
};
console.log(JSON.stringify(record, null, 1));
