// Reads Nowind's own sources and writes the page record for its Button. node adapter.mjs <nowind repo, built> > record.json
// Nowind is a CSS kit: tokens, utility classes and JSON component contracts. Its facts are in four places; each section names the one it reads.
import { readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
const repo = resolve(process.argv[2]), json = (f) => JSON.parse(readFileSync(join(repo, f), 'utf8')), load = (f) => import(pathToFileURL(join(repo, f)).href);
const V = json('packages/nowind-ui/package.json').version, contract = (id) => json(`packages/components/components/${id}.json`), c = contract('button');
const all = Object.values(await load('apps/docs/build/component_docs.mjs')).find((v) => Array.isArray(v) && v[0]?.slug), entry = all.find((x) => x.slug === 'button');
const { render } = await load('packages/components/lib/render.mjs'), meta = json('packages/catalogs/dist/components.index.json').items.find((i) => i.id === 'button');
const classes = new Map(json('packages/core/generated/classes.manifest.json').classes.map((x) => [x.class, x])), tokens = new Map(json('packages/nowind-ui/dist/manifests/tokens.registry.json').tokens.map((t) => [t.token, t]));
const CDN = 'https://cdn.jsdelivr.net/npm/', SITE = 'https://nowind.nonoun.io/', DOCS = `${SITE}site/docs/`, page = (id) => `${DOCS}c-${id}.html`;
const plain = (h) => h.replace(/<a href="([^"]+)"[^>]*>([\s\S]*?)<\/a>/g, (_, u, t) => `[${t}](${new URL(u, DOCS)})`).replace(/<\/?code>/g, '`').replace(/<[^>]+>/g, '').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const value = (k) => c.props[k].values, vr = c.root.variants, iconPart = c.root.children.find((x) => x.part === 'icon'), cap = (s) => s[0].toUpperCase() + s.slice(1);
// The contract says what each tone is for in one sentence: "primary for …, accent for …".
const toneUse = Object.fromEntries(c.props.tone.description.replace(/\.$/, '').split(new RegExp(`, (?=(?:${value('tone').join('|')}) )`)).map((x) => [x.split(' ')[0], cap(x.slice(x.indexOf(' ') + 1))]));

// ---- every state of the example, in every form ----
const SAMPLE = { danger: ['Delete', 'trash'], other: ['Save changes', 'floppy-disk'] }, options = [
  { id: 'tone', label: 'Tone', default: 'primary', values: value('tone').map((v) => ({ value: v, label: v, use: toneUse[v] })) },
  { id: 'size', label: 'Size', default: 'md', values: value('size').map((v) => ({ value: v, label: v, use: `\`${vr.size[v]}\`` })) },
  { id: 'icon', label: 'Icon', default: 'none', values: [{ value: 'none', label: 'None' }, ...value('iconSize').map((v) => ({ value: v, label: cap(v), use: `\`${iconPart.variants['iconSize|size=md'][v]}\` in the icon's cell` }))] },
  { id: 'state', label: 'State', default: 'default', values: [{ value: 'default', label: 'Default' }, { value: 'pressed', label: 'Pressed', use: 'A toggle that is on: `aria-pressed="true"`.' }, { value: 'disabled', label: 'Disabled', use: 'The `disabled` attribute.' }] },
];
const forms = [
  { id: 'utilities', label: 'Utility', lang: 'html', note: 'The source. Change any part by changing its class.' },
  { id: 'recipe', label: 'Recipe', lang: 'html', note: 'Also link `nowind.recipes.min.css`, after `nowind.min.css`.' },
  { id: 'html', label: 'HTML', lang: 'html', note: 'Takes the element’s own defaults. It looks the same at rest.', missing: 'Plain HTML has no soft or ghost tone, no other size, no icon and no pressed state. Use Utility or Recipe.' },
  { id: 'props', label: 'Props', lang: 'js', note: '`npm install @nowind-ui/components`. Experimental: pin the version.' },
  { id: 'a2ui', label: 'A2UI', lang: 'json', note: 'One node of a surface, drawn by `@nowind-ui/a2ui`. Experimental: pin the version.' },
];
const renderings = {}; for (const { value: tone } of options[0].values) for (const { value: size } of options[1].values) for (const { value: icon } of options[2].values) for (const { value: state } of options[3].values) {
  const [label, glyph] = SAMPLE[tone] ?? SAMPLE.other, props = { label, tone, ...(size !== 'md' && { size }), ...(icon !== 'none' && { icon: glyph, ...(icon !== 'medium' && { iconSize: icon }) }), ...(state === 'pressed' && { pressed: 'true' }), ...(state === 'disabled' && { disabled: true }) };
  const at = state === 'pressed' ? ' aria-pressed="true"' : state === 'disabled' ? ' disabled' : '', utilities = render(c, props), inside = utilities.slice(utilities.indexOf('>') + 1);
  const bare = ['primary', 'accent', 'secondary', 'danger'].includes(tone) && size === 'md' && icon === 'none' && state !== 'pressed';
  renderings[[tone, size, icon, state].join('/')] = { preview: utilities, code: {
    utilities, recipe: `<button class="${['btn', `btn-${tone}`, size !== 'md' && `btn-${size}`, icon !== 'none' && 'ps-0'].filter(Boolean).join(' ')}" type="button"${at}>${inside}`,
    html: bare ? `<button type="${tone === 'primary' ? 'submit' : 'button'}"${['accent', 'danger'].includes(tone) ? ` data-tone="${tone}"` : ''}${at}><span>${label}</span></button>` : null,
    props: `import { render } from "@nowind-ui/components/lib/render.mjs";\nimport button from "@nowind-ui/components/components/button.json" with { type: "json" };\n\nconst html = render(button, ${JSON.stringify(props).replace(/"(\w+)":/g, '$1: ').replace(/,/g, ', ').replace('{', '{ ').replace('}', ' }')});`, a2ui: JSON.stringify({ id: 'action', component: 'Button', ...props }, null, 2) } };
}

// ---- geometry: lengths read off the class names, in units of a quarter of the text size ----
const num = (s, re) => Number(re.exec(s)[1]), lengths = Object.fromEntries(value('size').map((s) => [s, { h: num(vr.size[s], /\bh-([\d.]+)/), side: num(vr['size|!icon'][s], /px-([\d.]+)/), cell: num(iconPart.variants.size[s], /size-([\d.]+)/), corner: /rounded-sm\b/.test(vr.size[s]) ? tokens.get('--radius-units').value : num(vr.size[s], /rounded-([\d.]+)/) }]));
const range = (f) => Object.fromEntries(Array.from({ length: 13 }, (_, i) => [i + 12, f(i + 12)])), units = (k, only) => Object.fromEntries(value('size').flatMap((s) => [['', false], ['-icon', true]].map(([x, icon]) => [s + x, only === undefined || only === icon ? range((F) => (lengths[s][k] * F) / 4) : null])));
const every = (f) => Object.fromEntries(value('size').flatMap((s) => [[s, range(f)], [`${s}-icon`, range(f)]]));
const geometry = { type: 'geometry', text: 'Every length but the border follows the text size. One unit is a quarter of it: 4px at 16px text.', root: 'button', axis: 'x', tolerance: 0.06, parts: [{ name: 'icon', select: 'button i' }, { name: 'label', select: 'button span' }], contextLabel: 'Button', scale: { label: 'Text size', unit: 'px', min: 12, max: 24, default: 16, show: [16] },
  // The scope sets the text size and inheritSize lets it through; text-base alone ignores a scope. The outline replaces the fill so the bands show.
  contexts: value('size').flatMap((s) => [['', `${s}`], ['-icon', `${s} with icon`]].map(([x, label]) => ({ id: s + x, label, html: `<div class="scope">${render(c, { label: 'Save', tone: 'ghost', size: s, inheritSize: true, ...(x && { icon: 'floppy-disk' }) }).replace('border-transparent', 'border-neutral-8')}</div>` }))),
  lengths: [{ name: 'Height', token: 'h-*', measure: 'height', values: units('h') }, { name: 'Corner', token: 'rounded-*', measure: 'corner', values: units('corner') }, { name: 'Side padding', token: 'px-*', measure: 'end space', values: units('side') }, { name: 'Icon cell', token: 'size-*', how: 'Covers the border beside it.', measure: 'icon width', values: units('cell', true) }, { name: 'Label text', how: 'The text size itself.', measure: 'text', values: every((F) => F) }, { name: 'Border', token: 'border', how: 'Fixed.', measure: 'border', values: every(() => 1) }] };

// ---- the rest of the page ----
const parts = []; (function walk(x) { if (x.part) parts.push(x); (x.children ?? []).forEach(walk); })(c.root);
const used = new Set(); (function walk(x) { const add = (s) => s.split(/\s+/).forEach((k) => k && used.add(k)); add(x.class ?? ''); for (const g of Object.values(x.variants ?? {})) Object.values(g).forEach(add); (x.children ?? []).forEach(walk); })(c.root);
const rules = [...used].filter((k) => classes.has(k.split(':').at(-1))).sort().map((k) => [`\`${k}\``, `\`${classes.get(k.split(':').at(-1)).declares.split(/;\s*/).filter((x) => !/^--_/.test(x)).join('; ')}\``]);
const family = [...new Set(['icon-button', 'split-button', 'button-group', ...c.alternatives.map((a) => a.use), 'text-trigger'])].map((id) => { const x = contract(id), a = c.alternatives.find((y) => y.use === id); return { label: x.name, href: page(id), text: a ? `When ${a.when}.` : x.description.split('. ')[0].replace(/\.?$/, '.'), preview: render(x, x.examples[0].props) }; });
const TOKENS = [['--fluid', '1', 'Size. The scale grows with the window; 0 keeps it at the root font size, which then sets every control’s size.'], ['--radius-units', '4', 'Corner, in units.'], ['--corner-shape', null, 'The curve the corner is drawn with.'], ['--border-width', null, 'Width of the edge.'], ['--font-control', null, 'Typeface of the label.'], ['--neutral-12', null, 'Fill of the primary tone, and the label of the quiet ones.'], ['--accent-1-9', null, 'Fill of the accent tone. Change all 24 accent steps together.'], ['--danger-9', null, 'Fill of the danger tone.']];
const first = (v) => String(Array.isArray(v) ? v[0] : v), setup = `<link rel="stylesheet" href="${CDN}nowind-ui@${V}/dist/nowind.min.css">\n<link rel="stylesheet" href="${CDN}@phosphor-icons/web@2.1.2/src/regular/style.css">`;
const built = readFileSync(join(repo, 'apps/docs/docs/c-button.html'), 'utf8'), summary = plain(/<p class="text-lg[^>]*>([\s\S]*?)<\/p>/.exec(built)[1]);
const next = all[all.indexOf(entry) + 1];
console.log(JSON.stringify({
  kit: { name: 'NOWIND', version: V, home: SITE, llms: `${SITE}llms.txt` },
  site: [['Docs', `${DOCS}docs-home.html`], ['Components', `${DOCS}components-index.html`, true], ['Patterns', `${DOCS}patterns-index.html`], ['Playground', `${SITE}site/playground/`]].map(([label, href, current]) => ({ label, href, current })),
  // previousIds are the section ids of the page as it is today. Each must still resolve.
  page: { id: 'button', title: c.name, kind: 'Component', group: c.group, status: cap(meta.status), since: c.since, summary, previousIds: ['example', 'accent', 'sizes', 'icon-sizes', 'usage', 'instead', 'donts', 'classes'] },
  links: [{ label: 'Contract', href: `${CDN}@nowind-ui/components@${V}/components/button.json` }, { label: 'Source', href: 'https://github.com/kimgranlund/nowind/blob/main/packages/components/components/button.json' }],
  nav: [...new Set(all.map((x) => x.group))].map((group) => ({ group, items: all.filter((x) => x.group === group).map((x) => (x === entry ? { label: x.name, current: true } : { label: x.name, href: page(x.slug) })) })), next: { label: next.name, href: page(next.slug) },
  options, forms, renderings,
  sections: [
    { id: 'example', title: 'Example', source: 'component contract, render.mjs', blocks: [{ type: 'playground' }, { type: 'details', summary: 'Setup', blocks: [{ type: 'code', label: 'head.html', lang: 'html', code: setup }] }] },
    { id: 'variants', title: 'Variants', source: 'contract props.tone, props.size', aliases: ['accent', 'sizes', 'icon-sizes'], blocks: [{ type: 'text', text: 'Press a button to load it into the example, with its code.' }, { type: 'matrix', rows: 'tone', columns: 'size', fixed: { icon: 'none', state: 'default' } }] },
    { id: 'geometry', title: 'Geometry', source: 'class names in contract root.variants', blocks: [geometry] },
    { id: 'usage', title: 'Usage', source: 'docs entry use, avoid', blocks: [{ type: 'usage', use: entry.use.map(plain), avoid: entry.avoid.map(plain) }] },
    { id: 'props', title: 'Props', source: 'contract props', blocks: [{ type: 'text', text: 'For the component renderers. In plain HTML, use the classes in the example.' }, { type: 'rows', items: Object.entries(c.props).map(([name, p]) => ({ name, meta: [p.type === 'enum' ? p.values.join(' · ') : p.type, p.required ? 'Required' : p.default === undefined ? null : `Default ${p.default}`].filter(Boolean), text: p.description })) }] },
    { id: 'parts', title: 'Parts', source: 'contract root', blocks: [{ type: 'rows', items: parts.map((x) => ({ name: x.part, text: `\`<${x.element}>\`${x.when ? `, when \`${x.when}\` is set` : ''}` })) }] },
    { id: 'states', title: 'States and events', source: 'contract states, events', blocks: [{ type: 'rows', items: [...Object.entries(c.states).map(([name, s]) => ({ name, meta: ['State'], text: s.trigger })), ...Object.entries(c.events).map(([name, e]) => ({ name, meta: ['Event'], text: `Fires on \`${e}\`.` }))] }] },
    { id: 'keyboard', title: 'Keyboard and accessibility', source: 'contract a11y', blocks: [{ type: 'rows', items: [{ name: 'Keys', text: c.a11y.keyboard }, { name: 'Role', text: `\`${c.a11y.role}\`` }, { name: 'Name', text: c.a11y.name }] }] },
    { id: 'instead', title: 'The button family', source: 'contract alternatives; the related contracts', blocks: [{ type: 'links', items: family }] },
    { id: 'donts', title: 'Common mistakes', source: 'contract donts', blocks: [{ type: 'rows', items: c.donts.map((d) => ({ name: d.label, text: `${d.why}${d.instead ? ` Use [${contract(d.instead).name}](${page(d.instead)}) instead.` : ''}` })) }] },
    { id: 'tokens', title: 'Theme tokens', source: 'token registry; each one tried in a browser first', blocks: [{ type: 'table', columns: ['Token', 'Default', 'What it changes'], rows: TOKENS.map(([t, d, text]) => [`\`${t}\``, d ?? first(tokens.get(t).value), text]) }] },
    { id: 'classes', title: 'Classes', source: 'class manifest', blocks: [{ type: 'details', summary: `All ${rules.length} classes and their CSS`, blocks: [{ type: 'table', columns: ['Class', 'CSS'], rows: rules }] }] },
  ],
}));
