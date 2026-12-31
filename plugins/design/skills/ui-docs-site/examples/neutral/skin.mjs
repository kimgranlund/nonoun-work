// Maps the page's twelve properties to the kit's own, and draws the page's buttons with the kit.
export default {
  head: '<link rel="stylesheet" href="kit.css">',
  css: ':root { --docs-bg: var(--kit-ground); --docs-fg: var(--kit-ink); --docs-line: var(--kit-line); --docs-raised: var(--kit-soft); --docs-accent: var(--kit-brand); }',
  button: ({ label, attrs }) => `<button type="button" class="button button-line button-small"${Object.entries(attrs).filter(([, v]) => v !== false && v != null).map(([k, v]) => (v === true ? ` ${k}` : ` ${k}="${String(v).replace(/"/g, '&quot;')}"`)).join('')}><span data-docs-label>${label}</span></button>`,
};
