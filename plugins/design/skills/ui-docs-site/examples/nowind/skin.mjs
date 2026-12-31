// Nowind's look: the page's twelve properties on Nowind's tokens, and its own classes on the page's controls.
const V = process.env.NOWIND_VERSION ?? '1.11.0', CDN = 'https://cdn.jsdelivr.net/npm/', esc = (s) => String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
const at = (o = {}) => Object.entries(o).filter(([, v]) => v !== false && v != null).map(([k, v]) => (v === true ? ` ${k}` : ` ${k}="${esc(v)}"`)).join('');
const button = 'inline-flex items-center justify-center h-8 px-4 rounded-sm state border border-transparent text-base font-medium cursor-pointer';
export default {
  head: ['nowind.fonts.css', 'nowind.min.css'].map((f) => `<link rel="stylesheet" href="${CDN}nowind-ui@${V}/dist/${f}">`).join('\n') + `\n<link rel="stylesheet" href="${CDN}@phosphor-icons/web@2.1.2/src/regular/style.css">`,
  bodyClass: 'tier-product', theme: { attr: 'data-color-mode', light: 'light', dark: 'dark' },
  css: `:root { --docs-bg: var(--bg-page); --docs-fg: var(--neutral-12); --docs-quiet: var(--neutral-11); --docs-line: var(--neutral-5); --docs-raised: var(--neutral-1); --docs-accent: var(--accent-1-11); --docs-font: var(--font-body); --docs-mono: var(--font-mono); --docs-radius: calc(var(--spacing) * 5); --docs-control: calc(var(--spacing) * 8); --docs-gap: calc(var(--spacing) * 4); }
.d-head h1 { font-family: var(--font-display); font-weight: 800; letter-spacing: -0.025em; } .d-brand { font-family: var(--font-display); font-weight: 800; } .d-body p, .d-head p { font-size: var(--text-base); } .d-preview { background: var(--neutral-1); }`,
  button: ({ label, attrs }) => `<button type="button" class="${button} ${'data-docs-form' in attrs ? 'bg-neutral-a2 pressed:bg-neutral-12 fg-neutral-12 pressed:fg-neutral-1' : 'bg-transparent fg-neutral-12'}"${at(attrs)}><span data-docs-label>${esc(label)}</span></button>`,
  select: ({ id, label, options, value, attrs }) => `<div class="flex flex-col gap-2 min-w-0"><label for="${id}" class="text-sm font-semibold">${esc(label)}</label><select id="${id}"${at(attrs)} class="select-base pe-0 border border-transparent hover:border-neutral-7 bg-neutral-a2 text-base w-full h-8 ps-4 rounded-sm">${options.map((o) => `<option value="${esc(o.value)}"${o.value === value ? ' selected' : ''}>${esc(o.label ?? o.value)}</option>`).join('')}</select></div>`,
  badge: (t) => `<span class="inline-flex items-center w-fit h-6 px-2.5 rounded-full bg-accent-1-3 fg-accent-1-11 text-sm">${esc(t)}</span>`,
};
