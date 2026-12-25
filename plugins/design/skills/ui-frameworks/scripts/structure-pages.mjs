// One page per component of the kit, for scripts/check-structure.mjs: the markup its manifest asks of an author, with an
// instance in each state its parts record names. Every instance is compared with the record.
//
//   <id>: { html, selectors, states, findings }
//
// `selectors` say where a part is that carries no data-part, because the author writes a plain element.
// `states` are the steps of ui-anatomy's checker for a state that no attribute in the markup brings about. `findings` are
// the differences that are known and stay, each `<part> <field>: <is> -> <expected>` with its reason. The check fails on
// a difference that is not listed, and on a listed one that is gone. One that starts with an engine is known in that one.

const icon = '<ui-icon name="check"></ui-icon>';
const listbox = (label) => `<ui-listbox aria-label="${label}"><ui-option value="a">Free</ui-option><ui-option value="b">Team</ui-option></ui-listbox>`;
const menu = '<ui-menu><ui-menu-item>Copy</ui-menu-item><ui-menu-item>Move</ui-menu-item></ui-menu>';
/** Every invalid control in the form is told that it is, as after an attempt to submit. */
const told = (shows) => [{ name: 'told', do: [{ eval: "document.querySelector('form').requestSubmit()" }], shows }];
const tableOf = (attributes) => `<table ${attributes}><caption>Plans</caption><thead><tr><th>Plan</th><th>Seats</th></tr></thead><tbody><tr><td>Free</td><td>1</td></tr></tbody></table>`;
const ONE_ROLE = 'A record holds one role for a part.';
/** An item that its list moves focus to. */
const DISABLED_ITEM = { 'root focus: cannot take focus -> focus on root': 'A disabled item has no tabindex and takes no focus. A record cannot say "unless disabled".' };

export const pages = {
  accordion: { html: '<ui-accordion><ui-disclosure><h3><ui-button variant="ghost">Terms<ui-icon name="chevron-down" data-part="caret"></ui-icon></ui-button></h3><div data-part="panel">Text</div></ui-disclosure></ui-accordion>' },
  alert: { html: `<ui-alert><ui-icon name="check" data-part="icon"></ui-icon>Saved.</ui-alert><ui-alert variant="critical">Not saved. <a href="#">Try again</a></ui-alert>` },
  avatar: {
    html: '<span data-ui="avatar"><img alt="Ada Lovelace" src="data:image/gif;base64,R0lGODlhAQABAAAAACw="></span><span data-ui="avatar" role="img" aria-label="Ada Lovelace">AL</span>',
    findings: { 'root role: img -> none given': `Initials need role="img" and a label, a picture has its own. ${ONE_ROLE}`, 'root name: named by aria-label -> named by none': 'The same avatar with initials.' },
  },
  'avatar-group': { html: '<div data-ui="avatar-group" role="group" aria-label="Reviewers"><span data-ui="avatar" role="img" aria-label="Ada">A</span><span data-ui="avatar" role="img" aria-label="Bo">B</span></div>' },
  badge: { html: '<span data-ui="badge">3 unread</span>' },
  breadcrumb: { html: '<ui-breadcrumb><a href="#a">Home</a><a href="#b" aria-current="page">Plans</a></ui-breadcrumb>' },
  button: { html: `<form><ui-button>Save</ui-button><ui-button type="submit" name="go">Send</ui-button><ui-button disabled>Save</ui-button><ui-button variant="ghost" aria-label="Close">${icon}</ui-button></form>` },
  calendar: {
    html: '<form><ui-calendar aria-label="Day" name="d" value="2026-02-10"></ui-calendar><ui-calendar aria-label="Today"></ui-calendar><ui-calendar aria-label="Start" required></ui-calendar><ui-calendar aria-label="End" disabled></ui-calendar></form>',
    states: told('ui-calendar[aria-invalid=true]'),
    findings: { 'day focus: cannot take focus -> focus on day': 'A day of a neighbouring month, and every day of a disabled calendar, takes no focus. A record says which part takes focus, not which of several.' },
  },
  card: { html: '<div data-ui="card"><h3>Team</h3><a href="#">Open</a></div>' },
  carousel: { html: '<ui-carousel aria-label="News"><div data-part="slides"><div>One</div><div>Two</div></div><ui-button data-part="previous" aria-label="Previous">‹</ui-button><ui-button data-part="next" aria-label="Next">›</ui-button></ui-carousel>' },
  checkbox: { html: '<form><ui-checkbox name="a">Notify</ui-checkbox><ui-checkbox checked>Notify</ui-checkbox><ui-checkbox indeterminate>All</ui-checkbox><ui-checkbox required>Agree</ui-checkbox><ui-checkbox disabled>Notify</ui-checkbox></form>', states: told('ui-checkbox[aria-invalid=true]') },
  combobox: {
    html: `<label for="plan">Plan</label><ui-combobox><input id="plan" name="plan" data-part="input"><div data-part="popup">${listbox('Plans')}</div></ui-combobox><ui-combobox><input data-part="input" aria-label="Plan" readonly><div data-part="popup">${listbox('Plans')}</div></ui-combobox><ui-combobox><input data-part="input" aria-label="Plan" disabled><div data-part="popup">${listbox('Plans')}</div></ui-combobox>`,
    states: [{ name: 'open', do: [{ focus: '#plan' }, { press: 'ArrowDown' }], shows: 'ui-combobox [data-part=popup]' }],
  },
  'date-field': {
    html: `<form>${['id="first" name="day" required', 'disabled', ''].map((attributes, i) => `<ui-date-field ${attributes}><input data-part="input" aria-label="Day"${i === 2 ? ' readonly' : ''}><div data-part="popup" aria-label="Choose"><ui-calendar aria-label="Day"></ui-calendar></div></ui-date-field>`).join('')}</form>`,
    states: [{ name: 'open', do: [{ click: '#first [data-part=toggle]' }], shows: '#first [data-part=popup]' }, ...told('[data-part=input][aria-invalid=true]')],
  },
  dialog: {
    html: '<ui-dialog id="full"><dialog data-part="panel"><h2 data-part="title">Edit</h2><p data-part="description">Change the name.</p><form method="dialog" data-part="actions"><ui-button type="submit">Save</ui-button></form></dialog></ui-dialog><ui-dialog><dialog data-part="panel"><h2 data-part="title">Edit</h2><input aria-label="Name"></dialog></ui-dialog>',
    states: [{ name: 'open', do: [{ eval: "document.querySelector('#full').open = true" }], shows: '#full dialog' }],
    findings: { 'firefox panel focus: is a tab stop -> no part for focus': 'Firefox counts an open dialog element among the tab stops, Chromium and WebKit do not.' },
  },
  disclosure: { html: '<ui-disclosure><ui-button variant="ghost">Terms<ui-icon name="chevron-down" data-part="caret"></ui-icon></ui-button><div data-part="panel">Text</div></ui-disclosure><ui-disclosure open><button>Terms</button><div data-part="panel">Text</div></ui-disclosure>' },
  feed: { html: '<ui-feed aria-label="News"><article aria-labelledby="h"><h3 id="h">One</h3></article></ui-feed><ui-feed aria-label="More" loading></ui-feed>' },
  'file-field': { html: '<form><ui-file-field><input type="file" name="f" data-part="input" aria-label="File" required></ui-file-field><ui-file-field disabled><input type="file" data-part="input" aria-label="File"></ui-file-field></form>', states: told('ui-file-field[invalid]') },
  'form-field': {
    html: '<form><ui-form-field><label data-part="label">Name</label><ui-text-field><input data-part="input" required></ui-text-field><p data-part="help">As on the card.</p><p data-part="error">Write a name.</p></ui-form-field><ui-form-field><label data-part="label">Name</label><ui-text-field disabled><input data-part="input"></ui-text-field></ui-form-field></form>',
    states: told('ui-form-field[invalid] [data-part=error]'),
  },
  grid: {
    selectors: { header: 'thead th' },
    html: `<ui-grid>${tableOf('data-part="table"')}</ui-grid><ui-grid tree>${tableOf('data-part="table"').replace('<tr><td>', '<tr data-level="1"><td>')}</ui-grid>`,
    findings: { 'table role: treegrid -> grid': `With tree the table is a treegrid. ${ONE_ROLE}` },
  },
  icon: {
    html: `${icon}<ui-icon name="check" aria-label="Done"></ui-icon>`,
    findings: { 'root role: img -> none given': `Only an icon with a name has the role img. ${ONE_ROLE}`, 'root name: named by aria-label -> named by none': 'The same icon with a name.' },
  },
  link: { html: '<a data-ui="link" href="#a">Plans</a><a data-ui="link" href="#b" aria-current="page">Team</a>' },
  listbox: { html: `<form>${listbox('Plan').replace('<ui-listbox', '<ui-listbox name="p"')}${listbox('Plan').replace('<ui-listbox', '<ui-listbox required')}${listbox('Plan').replace('<ui-listbox', '<ui-listbox disabled')}</form>`, states: told('ui-listbox[aria-invalid=true]') },
  menu: { html: menu.replace('<ui-menu', '<ui-menu aria-label="File"') + menu.replace('<ui-menu', '<ui-menu open aria-label="Edit"') },
  'menu-button': { html: `<ui-menu-button><ui-button>Actions</ui-button>${menu}</ui-menu-button>` },
  'menu-group': { html: '<ui-menu open aria-label="View"><ui-menu-group><div data-part="label">Size</div><ui-menu-item-radio checked>Small</ui-menu-item-radio><ui-menu-item-radio>Large</ui-menu-item-radio></ui-menu-group><ui-menu-group aria-label="More"><ui-menu-item>Reset</ui-menu-item></ui-menu-group></ui-menu>' },
  'menu-item': { html: `<ui-menu open aria-label="File"><ui-menu-item>${icon}Copy</ui-menu-item><ui-menu-item disabled>Move</ui-menu-item></ui-menu>`, findings: DISABLED_ITEM },
  'menu-item-checkbox': { html: '<ui-menu open aria-label="View"><ui-menu-item-checkbox>Grid</ui-menu-item-checkbox><ui-menu-item-checkbox checked>Rulers</ui-menu-item-checkbox><ui-menu-item-checkbox disabled>Guides</ui-menu-item-checkbox></ui-menu>', findings: DISABLED_ITEM },
  'menu-item-radio': { html: '<ui-menu open aria-label="View"><ui-menu-group aria-label="Size"><ui-menu-item-radio>Small</ui-menu-item-radio><ui-menu-item-radio checked>Large</ui-menu-item-radio><ui-menu-item-radio disabled>Huge</ui-menu-item-radio></ui-menu-group></ui-menu>', findings: DISABLED_ITEM },
  menubar: { html: `<ui-menubar aria-label="Main"><ui-menu-button><ui-button>File</ui-button>${menu}</ui-menu-button><ui-menu-button><ui-button>Edit</ui-button>${menu}</ui-menu-button></ui-menubar>` },
  meter: { html: '<ui-meter aria-label="Storage" value="30" max="100"></ui-meter>' },
  option: { html: '<ui-listbox aria-label="Plan"><ui-option value="a">Free</ui-option><ui-option value="b" selected>Team</ui-option><ui-option value="c" disabled>Large</ui-option></ui-listbox>' },
  pagination: { selectors: { item: 'a, button' }, html: '<nav data-ui="pagination" aria-label="Pagination"><button disabled aria-label="Previous">‹</button><a href="#1" aria-current="page">1</a><a href="#2">2</a><a href="#2" aria-label="Next">›</a></nav>' },
  popover: { html: '<ui-popover><ui-button>Filter</ui-button><div data-part="content" aria-label="Filter"><input aria-label="Text"></div></ui-popover><ui-popover open><button>Info</button><div data-part="content" aria-label="Info">Text</div></ui-popover>' },
  progress: { html: '<ui-progress aria-label="Upload" value="30" max="100"></ui-progress><ui-progress aria-label="Work"></ui-progress>' },
  radio: { html: ['', ' variant="segmented" orientation="horizontal"'].map((attributes) => `<ui-radio-group aria-label="Size"${attributes}><ui-radio value="s">Small</ui-radio><ui-radio value="m" checked>Medium</ui-radio><ui-radio value="l" disabled>Large</ui-radio></ui-radio-group>`).join(''), findings: DISABLED_ITEM },
  'radio-group': { html: `<form>${['name="s" required', 'disabled', 'variant="segmented" orientation="horizontal" value="s"'].map((attributes) => `<ui-radio-group aria-label="Size" ${attributes}><ui-radio value="s">Small</ui-radio><ui-radio value="l">Large</ui-radio></ui-radio-group>`).join('')}</form>`, states: told('ui-radio-group[aria-invalid=true]') },
  'range-slider': {
    html: '<ui-range-slider aria-label="Price" name="p" low="20" high="60"></ui-range-slider><ui-range-slider aria-label="Price" disabled></ui-range-slider>',
    findings: Object.fromEntries(['low', 'high'].flatMap((thumb) => [
      [`${thumb} attrs.tabindex: missing -> "0"`, 'A disabled range slider takes the tabindex off its thumbs. A record cannot name a state in which an attribute is missing.'],
      [`${thumb} focus: cannot take focus -> focus on ${thumb}`, 'The same disabled range slider.'],
    ])),
  },
  select: {
    html: `<form>${['id="first" name="p" required', 'disabled'].map((attributes) => `<ui-select aria-label="Plan" ${attributes}><div data-part="popup">${listbox('Plans')}</div></ui-select>`).join('')}</form>`,
    states: [{ name: 'open', do: [{ focus: '#first' }, { press: 'ArrowDown' }], shows: '#first [data-part=popup]' }, ...told('ui-select[aria-invalid=true]')],
  },
  separator: { html: '<hr data-ui="separator">' },
  skeleton: { html: '<span data-ui="skeleton" aria-hidden="true"></span>' },
  slider: { html: '<ui-slider aria-label="Volume" name="v" value="30"></ui-slider><ui-slider aria-label="Volume" orientation="vertical"></ui-slider><ui-slider aria-label="Volume" disabled></ui-slider>' },
  spinbutton: { html: `<form>${['required name="n"', 'readonly value="1"', 'disabled'].map((attributes) => `<ui-spinbutton><input data-part="input" aria-label="Seats" ${attributes}></ui-spinbutton>`).join('')}</form>`, states: told('ui-spinbutton [aria-invalid=true]') },
  splitter: { html: ['', ' orientation="vertical"'].map((attributes) => `<ui-splitter${attributes}><div data-part="start">List</div><div data-part="end">Detail</div></ui-splitter>`).join('') },
  stepper: { selectors: { item: 'li' }, html: '<ol data-ui="stepper" aria-label="Order"><li>Cart</li><li aria-current="step">Payment</li><li>Done</li></ol>' },
  submenu: { html: `<ui-menu open aria-label="File"><ui-submenu><ui-menu-item>Share</ui-menu-item>${menu}</ui-submenu></ui-menu>` },
  switch: { html: '<form><ui-switch name="a">Wi-Fi</ui-switch><ui-switch checked>Wi-Fi</ui-switch><ui-switch required>Agree</ui-switch><ui-switch disabled>Wi-Fi</ui-switch></form>', states: told('ui-switch[aria-invalid=true]') },
  tab: { html: '<ui-tabs><ui-tab-list aria-label="Plan"><ui-tab>Free</ui-tab><ui-tab>Team</ui-tab><ui-tab disabled>Large</ui-tab></ui-tab-list><ui-tab-panel>One</ui-tab-panel><ui-tab-panel>Two</ui-tab-panel><ui-tab-panel>Three</ui-tab-panel></ui-tabs>', findings: DISABLED_ITEM },
  table: { selectors: { header: 'thead th' }, html: tableOf('data-ui="table"') },
  tag: { html: '<span data-ui="tag">Design<button data-part="remove" aria-label="Remove Design"><ui-icon name="close" size="sm"></ui-icon></button></span><span data-ui="tag">Code</span><span data-ui="tag">Art<button data-part="remove" aria-label="Remove Art" disabled></button></span>' },
  'text-field': { html: `<form><label for="t">Name</label>${['id="t" name="t" required', 'readonly aria-label="Name"'].map((attributes) => `<ui-text-field><input data-part="input" ${attributes}></ui-text-field>`).join('')}<ui-text-field disabled><input data-part="input" aria-label="Name"></ui-text-field></form>`, states: told('ui-text-field [aria-invalid=true]') },
  toast: {
    html: `<ui-toaster><ui-toast open duration="0"><ui-icon name="check" data-part="icon"></ui-icon>Saved.<ui-button data-part="close" aria-label="Close">${icon}</ui-button></ui-toast><ui-toast open duration="0" variant="critical">Not saved.</ui-toast></ui-toaster>`,
    findings: { 'root role: alert -> status': `A critical toast is an alert. ${ONE_ROLE}` },
  },
  toaster: { html: '<ui-toaster><ui-toast open duration="0">Saved.</ui-toast></ui-toaster>' },
  toolbar: { html: ['', ' orientation="vertical"'].map((attributes) => `<ui-toolbar aria-label="Text"${attributes}><ui-button>Bold</ui-button><ui-button>Italic</ui-button></ui-toolbar>`).join('') },
  tooltip: { html: '<ui-tooltip open><ui-button>Save</ui-button><span data-part="content">Keeps a copy</span></ui-tooltip>' },
  tree: { html: '<ui-tree aria-label="Files"><ui-tree-item value="a"><span data-part="label">Docs</span><div data-part="group"><ui-tree-item value="b"><span data-part="label">Plan</span></ui-tree-item></div></ui-tree-item></ui-tree>' },
};
pages['tab-list'] = { html: pages.tab.html + pages.tab.html.replace('<ui-tab-list', '<ui-tab-list orientation="vertical"') };
pages['tab-panel'] = pages.tabs = { html: pages.tab.html };
pages['tag-group'] = { html: ['', ' disabled'].map((attributes) => `<ui-tag-group aria-label="Topics"${attributes}><span data-ui="tag">Design<button data-part="remove" aria-label="Remove Design"></button></span></ui-tag-group>`).join('') };
pages['tree-item'] = { html: pages.tree.html.replace('value="a"', 'value="a" expanded').replace('</ui-tree>', '<ui-tree-item value="c" selected><span data-part="label">Code</span></ui-tree-item><ui-tree-item value="d" disabled><span data-part="label">Old</span></ui-tree-item></ui-tree>'), findings: DISABLED_ITEM };
