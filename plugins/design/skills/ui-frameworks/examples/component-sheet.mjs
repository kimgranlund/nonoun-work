// The example map of a component sheet and a guide (docs/specs/component-sheet.md). Optional: no kit needs one.
//
//   import { guide, sheet } from './examples/component-sheet.mjs';   beside kit/ and references/, in a page that
//   await sheet(document.querySelector('main'));                      links kit/styles/kit.css
//
// `examples` is keyed by the component's id in kit/registry.json, then by target. The guide and the sheet mount the
// same `composition`, made of the shipped modules, so neither can show a copy that has drifted.
// scripts/verify-kit.py sheet mounts both and holds every row to its manifest.
const KIT = new URL('../kit/', import.meta.url);
const STATES = new URL('../references/states.json', import.meta.url);
const SCALE = 3;

/**
 * The composition the guide and the sheet share: a form that saves a draft. Its data is a stub and its effects
 * go to `calls`, so mounting it touches nothing outside `host`.
 * @param {HTMLElement} host @param {{ save(): void, notify(on: boolean): void }} calls
 */
export function composition(host, calls) {
  const draft = { title: 'Autumn menu' };
  host.innerHTML = `
    <form aria-label="${draft.title}">
      <ui-checkbox name="notify">Notify reviewers</ui-checkbox>
      <ui-button type="submit" variant="primary">Save draft</ui-button>
    </form>`;
  const form = /** @type {HTMLFormElement} */ (host.querySelector('form'));
  form.addEventListener('submit', (event) => { event.preventDefault(); calls.save(); });
  form.addEventListener('change', (event) => calls.notify(/** @type {any} */ (event.target).checked));
}

/** A style-only recipe: a native element with data-ui. It has no script, so it can only be shown. @param {HTMLElement} host */
const badge = (host) => { host.innerHTML = '<span data-ui="badge" data-variant="success">Saved</span>'; };

/**
 * status    live      mounted from the shipped modules, and operated by the check
 *           frozen    mounted to be looked at; `reason` says why nothing operates it
 *           proposed  the target is planned in the manifest; `reason` says what is missing, nothing is mounted
 *           exempt    built, but this page cannot run it; `reason` names the host that can
 * A live row also declares what the check holds against the manifest and the page: its accessible `name`, the
 * `parts` present, the `states` shown, and one action: the `key`, the `event` it causes and the stub `call` that follows.
 */
export const examples = {
  button: {
    'web-components': { status: 'live', mount: composition, select: 'ui-button', name: 'Save draft', parts: ['root', 'submit'], states: ['hover', 'focus-visible', 'active', 'disabled'], key: 'Enter', event: 'click', call: 'save' },
    react: { status: 'exempt', reason: 'Host required: a page that provides React.' },
    solid: { status: 'proposed', reason: 'The Solid target is planned.' },
  },
  checkbox: {
    'web-components': { status: 'live', mount: composition, select: 'ui-checkbox', name: 'Notify reviewers', parts: ['root', 'mark'], states: ['hover', 'focus-visible', 'active', 'checked', 'disabled'], key: 'Space', event: 'change', call: 'notify true' },
  },
  badge: {
    'web-components': { status: 'frozen', mount: badge, select: '[data-ui="badge"]', reason: 'Style-only recipe: a native span with nothing to operate.' },
  },
};

/** The rows the guide and the sheet promise. A row without an example fails the check, so a removed example is noticed. */
export const documented = ['button/web-components', 'button/react', 'button/solid', 'checkbox/web-components', 'badge/web-components'];

const json = async (/** @type {URL} */ url) => (await fetch(url)).json();
/** The manifest of a component, and the parts of the record it names: what is an element and what is drawn. */
const contract = async (/** @type {string} */ id) => {
  const manifest = await json(new URL(`components/${id}/${id}.manifest.json`, KIT));
  return { tokens: manifest.tokens, parts: (await json(new URL(`components/${id}/${manifest.record}`, KIT))).parts };
};
const add = (/** @type {Element} */ to, /** @type {string} */ tag, text = '', attrs = {}) => {
  const el = document.createElement(tag);
  el.textContent = text;
  for (const [name, value] of Object.entries(attrs)) el.setAttribute(name, value);
  return to.appendChild(el);
};
const rows = () => documented.map((key) => { const [id, target] = key.split('/'); return { key, id, target, row: examples[id]?.[target] }; });

/** Mounts each distinct composition once, in the page's own size, and loads the shipped modules behind the live rows. */
async function mountAll(/** @type {HTMLElement} */ host, /** @type {any} */ calls) {
  const mounted = new Map();
  for (const { row } of rows()) if (row?.mount && !mounted.has(row.mount)) {
    const box = add(host, 'div', '', { 'data-example': row.status });
    row.mount(box, calls);
    mounted.set(row.mount, box);
  }
  for (const { id, target, row } of rows()) if (row?.status === 'live' && target === 'web-components') await import(new URL(`components/${id}/${id}.js`, KIT).href).catch((error) => console.error(`${id}/${target}: its module did not load`, error));
  await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
  /** Each documented row with its element, or null when its mount has none. */
  return rows().map((r) => ({ ...r, element: r.row?.mount ? mounted.get(r.row.mount).querySelector(r.row.select) : null }));
}
const stub = { save() {}, notify() {} };

/** The guide: the working composition, and what it is for. @param {HTMLElement} host */
export async function guide(host, calls = stub) {
  add(host, 'h1', 'Saving a draft');
  add(host, 'p', 'One primary action ends the form. A choice that belongs to it sits before it.');
  return mountAll(host, calls);
}

/** The rendered size of one declared part of a live element, before anything is enlarged. */
function size(/** @type {Element} */ element, /** @type {string} */ name, /** @type {any} */ part) {
  if (part.element?.startsWith('::')) { const s = getComputedStyle(element, part.element); return [parseFloat(s.inlineSize), parseFloat(s.blockSize)]; }
  const { width, height } = (name === 'root' ? element : element.querySelector(`:scope > [data-part="${name}"]`))?.getBoundingClientRect() ?? { width: 0, height: 0 };
  return [width, height];
}

/** An enlarged, inert copy with labels from the parts of the record, the tokens of the manifest and the sizes measured on the live element. */
function anatomy(/** @type {HTMLElement} */ host, /** @type {any} */ { key, row, element }, /** @type {any} */ m) {
  const sizes = row.parts.map((/** @type {string} */ name) => [name, ...size(element, name, m.parts[name] ?? {})]);
  const [, width, height] = sizes[0];
  const figure = add(host, 'figure', '', { 'data-anatomy': key });
  const stage = add(figure, 'div', '', { inert: '', 'aria-hidden': 'true', style: `inline-size:${width * SCALE}px;block-size:${height * SCALE}px` });
  const copy = /** @type {HTMLElement} */ (element.cloneNode(true));
  copy.style.cssText = `transform:scale(${SCALE});transform-origin:0 0`;
  stage.append(copy);
  const labels = add(figure, 'ul');
  for (const [name, w, h] of sizes) add(labels, 'li', w && h ? `${name}: ${+w.toFixed(1)} × ${+h.toFixed(1)}px` : `${name}: not shown`, { 'data-part-label': name });
  for (const token of m.tokens) add(labels, 'li', token, { 'data-token-label': token });
}

/** Inert pictures of the states that have a forced attribute. The live control above them shows the real ones. */
function frozenStates(/** @type {HTMLElement} */ host, /** @type {any} */ { row, element }, /** @type {any[]} */ states) {
  const list = add(host, 'ul', '', { inert: '' });
  for (const state of states) if (row.states.includes(state.id) && state.forced) {
    const item = add(list, 'li', `${state.id} (frozen picture) `);
    const copy = /** @type {HTMLElement} */ (element.cloneNode(true));
    copy.setAttribute(state.forced, '');
    item.append(copy);
  }
}

/** The sheet: the same composition, then per live row its anatomy and states, then every row with its status. @param {HTMLElement} host */
export async function sheet(host, calls = stub) {
  add(host, 'h1', 'Component sheet');
  const mounted = await mountAll(host, calls);
  const { states } = await json(STATES);
  for (const r of mounted) if (r.row?.status === 'live' && r.element && r.row.parts && r.row.states) {
    add(host, 'h2', r.key);
    anatomy(host, r, await contract(r.id));
    frozenStates(host, r, states);
  }
  add(host, 'h2', 'Coverage');
  const list = add(host, 'ul');
  for (const { key, row } of mounted) add(list, 'li', `${key}: ${row ? row.status : 'no example'}${row?.reason ? `. ${row.reason}` : ''}`);
  return mounted;
}
