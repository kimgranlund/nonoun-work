#!/usr/bin/env node
import './node-version.mjs';
// Proves check-page.mjs in a real browser: every rule on a page that must pass and a broken one that must fail
// (fixtures/), two pages that use ElementInternals and element references, and small pages for each condition of a rule.
//
//   node scripts/check-rules.mjs <project-with-playwright> [chromium,firefox,webkit]
//
// The default is Chromium. No network: pages are files, data: URLs and one local server for the HTTP status.
// Exit 0: every case gave exactly the expected result. 1: not so. 2: no Playwright, no browser or a wrong argument.
import { spawnSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { CannotRun, address, checkPage, launch, playwrightFrom } from './page-check.mjs'

const HERE = dirname(fileURLToPath(import.meta.url)), fixture = (name) => join(HERE, 'fixtures', name)
const page = (html) => `data:text/html,${encodeURIComponent(`<!doctype html><html lang="en"><meta charset="utf-8"><title>case</title>${html}`)}`
/** a custom element with a private ElementInternals `i`; `body` runs when it is connected */
const element = (name, body, form = false) => `<script>customElements.define('${name}', class extends HTMLElement { static formAssociated = ${form}; #i = this.attachInternals(); connectedCallback() { const i = this.#i; ${body} } })</script>`
const open = { name: 'open', do: [{ click: '#more' }], shows: '[role=menu]' }
const redraw = (group, focus, js) => [{ name: 'drawn again', do: [], shows: 'body', redraw: { group, focus, do: [{ eval: js }] } }]

// ---- pages from fixtures/: [file, rules, states, looked at per rule, findings] ----
const FILES = [
  ['half-combobox.pass.html', 'half-combobox', [], [1], []],
  ['half-combobox.fail.html', 'half-combobox', [], [1], ['#note']],
  ['relation-target.pass.html', 'relation-target', [open], [4], []],
  ['relation-target.fail.html', 'relation-target', [open], [2], ['#more']],
  ['double-role.pass.html', 'double-role', [], [1], []],
  ['double-role.fail.html', 'double-role', [], [2], ['html > body > x-combo']],
  ['popup-name.pass.html', 'popup-name', [], [1], []],
  ['popup-name.fail.html', 'popup-name', [], [1], ['#more-menu']],
  ['label-target.pass.html', 'label-target', [], [1], []],
  ['label-target.fail.html', 'label-target', [], [1], ['html > body > label']],
  ['nested-interactive.pass.html', 'nested-interactive', [], [2], []],
  ['nested-interactive.fail.html', 'nested-interactive', [], [2], ['html > body > div > div']],
  ['tab-stops.pass.html', 'tab-stops', [], [1], []],
  ['tab-stops.fail.html', 'tab-stops', [], [1], ['html > body > div']],
  ['focus-redraw.pass.html', 'focus-redraw', redraw('#tools', '#bold', 'draw()'), [1], []],
  ['focus-redraw.fail.html', 'focus-redraw', redraw('#tools', '#bold', 'draw()'), [1], ['#tools']],
  ['internals-light.pass.html', 'half-combobox,relation-target,double-role,popup-name', [], [1, 4, 2, 1], []],
  ['internals-shadow.pass.html', 'half-combobox,relation-target,double-role,popup-name', [], [1, 4, 2, 1], []],
]
// The same two pages with one thing taken away: what the checker reads there is what makes them pass.
const BROKEN = [
  ['internals-light.pass.html', "this.#internals.role = 'combobox'", "this.#internals.role = 'textbox'", ['#city']],
  ['internals-light.pass.html', "this.#internals.ariaExpanded = 'true'", '', ['#city']],
  ['internals-light.pass.html', "this.#internals.role = 'listbox'\n      this.#internals.ariaLabelledByElements = [find('#caption')]", "this.#internals.role = 'listbox'", ['#cities']],
  ['internals-shadow.pass.html', 'this.#internals.ariaLabelledByElements', 'this.unused', ['html > body > x-city >> x-options']],
  ['internals-shadow.pass.html', 'input.ariaControlsElements', 'input.unused', ['html > body > x-city >> input']],
]

const field = (attributes) => `<input id="f" ${attributes}><div id="l"><i id="o">x</i></div>`
const FULL = 'aria-expanded="true" aria-controls="l" aria-activedescendant="o"'
const FOCUSABLE = '<b tabindex="0">1</b><b tabindex="0">2</b>'
// ---- small pages: [rule, what it shows, looked at, findings ("?" marks a question), html] ----
const CASES = [
  // half-combobox: role, state and relation, each missing alone
  ['half-combobox', 'whole', 1, [], field(`role="combobox" ${FULL}`)],
  ['half-combobox', 'no role on an input', 1, ['#f'], field(FULL)],
  ['half-combobox', 'searchbox', 1, ['#f'], field(`type="search" ${FULL}`)],
  ['half-combobox', 'no aria-expanded', 1, ['#f'], field('role="combobox" aria-controls="l" aria-activedescendant="o"')],
  ['half-combobox', 'no aria-controls', 1, ['#f'], field('role="combobox" aria-expanded="true" aria-activedescendant="o"')],
  ['half-combobox', 'an active option that is gone', 1, ['#f'], field('aria-activedescendant="gone"')],
  ['half-combobox', 'no active option', 0, [], field('aria-activedescendant=""')],
  ['half-combobox', 'an editable element', 1, ['#f'], `<div id="f" contenteditable aria-activedescendant="o">x</div><i id="o">x</i>`],
  ['half-combobox', 'a listbox may point to its option', 0, [], '<div role="listbox" aria-activedescendant="o"><div role="option" id="o">x</div></div>'],
  ['half-combobox', 'a text area that names its list is a question', 1, ['?#f'], '<textarea id="f" aria-controls="l" aria-activedescendant="o"></textarea><div id="l"><i id="o">x</i></div>'],
  ['half-combobox', 'an editable textbox can take the role', 1, ['#f'], '<div role="textbox" id="f" aria-controls="l" aria-activedescendant="o">x</div><div id="l"><i id="o">x</i></div>'],
  ['half-combobox', 'a text area with the role, whole', 1, [], `<textarea id="f" role="combobox" ${FULL}></textarea><div id="l"><i id="o">x</i></div>`],
  ['half-combobox', 'a text area with the role, not whole', 1, ['#f'], '<textarea id="f" role="combobox" aria-controls="l" aria-activedescendant="o"></textarea><div id="l"><i id="o">x</i></div>'],

  // relation-target
  ['relation-target', 'aria-controls, open and gone', 1, ['#f'], '<button id="f" aria-expanded="true" aria-controls="gone">x</button>'],
  ['relation-target', 'aria-owns, open and gone', 1, ['#f'], '<button id="f" aria-expanded="true" aria-owns="gone">x</button>'],
  ['relation-target', 'aria-activedescendant, open and gone', 1, ['#f'], '<button id="f" aria-expanded="true" aria-activedescendant="gone">x</button>'],
  ['relation-target', 'aria-labelledby, gone', 1, ['#f'], '<button id="f" aria-labelledby="gone">x</button>'],
  ['relation-target', 'aria-describedby, gone', 1, ['#f'], '<button id="f" aria-describedby="gone">x</button>'],
  ['relation-target', 'aria-activedescendant, open and there', 1, [], '<button aria-expanded="true" aria-activedescendant="a">x</button><i id="a">x</i>'],
  ['relation-target', 'aria-controls, open and there', 1, [], '<button aria-expanded="true" aria-controls="a">x</button><i id="a">x</i>'],
  ['relation-target', 'aria-describedby, open and there', 1, [], '<button aria-expanded="true" aria-describedby="a">x</button><i id="a">x</i>'],
  ['relation-target', 'aria-labelledby, open and there', 1, [], '<button aria-expanded="true" aria-labelledby="a">x</button><i id="a">x</i>'],
  ['relation-target', 'aria-owns, open and there', 1, [], '<button aria-expanded="true" aria-owns="a">x</button><i id="a">x</i>'],
  ['relation-target', 'one of two is gone', 1, ['#f'], '<i id="a">x</i><button id="f" aria-describedby="a gone">x</button>'],
  ['relation-target', 'a closed popup may be absent', 0, [], '<button aria-expanded="false" aria-controls="gone" aria-owns="gone" aria-activedescendant="gone">x</button>'],
  ['relation-target', 'aria-controls, open and empty', 1, ['#f'], '<button id="f" aria-expanded="true" aria-controls="">x</button>'],
  ['relation-target', 'aria-owns, open and empty', 1, ['#f'], '<button id="f" aria-expanded="true" aria-owns=" ">x</button>'],
  ['relation-target', 'aria-labelledby, open and empty', 1, ['#f'], '<button id="f" aria-expanded="true" aria-labelledby="">x</button>'],
  ['relation-target', 'aria-describedby, open and empty', 1, ['#f'], '<button id="f" aria-expanded="true" aria-describedby="">x</button>'],
  ['relation-target', 'no active option while open', 0, [], '<button aria-expanded="true" aria-activedescendant="">x</button>'],
  ['relation-target', 'an empty description of a plain field', 0, [], '<input aria-describedby="">'],
  ['relation-target', 'an id in another tree', 1, ['#f'], '<button id="f" aria-expanded="true" aria-controls="inside">x</button><x-a><template shadowrootmode="open"><i id="inside">x</i></template></x-a>'],
  // each relation set as an element reference
  ['relation-target', 'ariaControlsElements', 1, [], '<button id="f" aria-expanded="true">x</button><i id="a">x</i><script>f.ariaControlsElements = [a]</script>'],
  ['relation-target', 'ariaOwnsElements', 1, [], '<button id="f" aria-expanded="true">x</button><i id="a">x</i><script>f.ariaOwnsElements = [a]</script>'],
  ['relation-target', 'ariaLabelledByElements', 1, [], '<button id="f" aria-expanded="true">x</button><i id="a">x</i><script>f.ariaLabelledByElements = [a]</script>'],
  ['relation-target', 'ariaDescribedByElements', 1, [], '<button id="f" aria-expanded="true">x</button><i id="a">x</i><script>f.ariaDescribedByElements = [a]</script>'],
  ['relation-target', 'ariaActiveDescendantElement', 1, [], '<button id="f" aria-expanded="true">x</button><i id="a">x</i><script>f.ariaActiveDescendantElement = a</script>'],
  ['relation-target', 'an element reference into a shadow tree', 1, ['#f'], '<button id="f" aria-expanded="true">x</button><x-a id="a"><template shadowrootmode="open"><i>x</i></template></x-a><script>f.ariaControlsElements = [a.shadowRoot.firstChild]</script>'],
  ['relation-target', 'an ElementInternals reference to an element that is gone', 1, ['#f'], `<x-a id="f" aria-expanded="true">x</x-a><i id="a">x</i>${element('x-a', "i.ariaControlsElements = [document.querySelector('#a')]; document.querySelector('#a').remove()")}`],

  // popup-name: the five popup roles, and every way to a name
  ['popup-name', 'five roles without a name', 5, ['#a', '#b', '#c', '#d', '#e'], '<div role="menu" id="a">x</div><div role="listbox" id="b">x</div><div role="tree" id="c">x</div><div role="grid" id="d">x</div><div role="dialog" id="e">x</div>'],
  ['popup-name', 'a native dialog', 1, ['#a'], '<dialog open id="a">x</dialog>'],
  ['popup-name', 'a dialog that is closed', 0, [], '<dialog>x</dialog>'],
  ['popup-name', 'the first role of several, in capitals', 1, ['#a'], '<div role=" MENU list" id="a">x</div>'],
  ['popup-name', 'an empty role', 0, [], '<div role="">x</div>'],
  ['popup-name', 'aria-label', 1, [], '<div role="menu" aria-label="More">x</div>'],
  ['popup-name', 'a blank aria-label', 1, ['#a'], '<div role="menu" id="a" aria-label=" ">x</div>'],
  ['popup-name', 'title', 1, [], '<div role="menu" title="More">x</div>'],
  ['popup-name', 'aria-label through ElementInternals', 1, [], `<x-a role="menu">x</x-a>${element('x-a', "i.ariaLabel = 'More'")}`],
  ['popup-name', 'a label element of a form-associated element', 1, [], `<label for="a">City</label><x-a id="a">x</x-a>${element('x-a', "i.role = 'listbox'", true)}`],
  ['popup-name', 'an empty label element', 1, ['#a'], `<label for="a"> </label><x-a id="a">x</x-a>${element('x-a', "i.role = 'listbox'", true)}`],
  ['popup-name', 'named by a button without any name', 1, ['#a'], '<button id="b"></button><div role="menu" id="a" aria-labelledby="b">x</div>'],
  ['popup-name', 'named by an id that is gone', 1, ['#a'], '<div role="menu" id="a" aria-labelledby="gone">x</div>'],
  ['popup-name', 'named by an icon button with aria-label', 1, [], '<button id="b" aria-label="More"></button><div role="menu" aria-labelledby="b">x</div>'],
  ['popup-name', 'named by an icon button with title', 1, [], '<button id="b" title="More"></button><div role="menu" aria-labelledby="b">x</div>'],
  ['popup-name', 'named by a button with an image', 1, [], '<button id="b"><img alt="More"></button><div role="menu" aria-labelledby="b">x</div>'],
  ['popup-name', 'named by an image', 1, [], '<img id="b" alt="More"><div role="menu" aria-labelledby="b">x</div>'],
  // popup-name: what HTML itself takes as a name, measured in Chromium's accessibility tree
  ['popup-name', 'a table with a caption', 1, [], '<table role="grid"><caption>Sales</caption><tr><td>x</td></tr></table>'],
  ['popup-name', 'a caption with an image', 1, [], '<table role="grid"><caption><img alt="Sales"></caption><tr><td>x</td></tr></table>'],
  ['popup-name', 'an empty caption', 1, ['#a'], '<table role="grid" id="a"><caption> </caption><tr><td>x</td></tr></table>'],
  ['popup-name', 'a hidden caption', 1, ['#a'], '<table role="grid" id="a"><caption hidden>Sales</caption><tr><td>x</td></tr></table>'],
  ['popup-name', 'only the first caption counts', 1, ['#a'], '<table role="grid" id="a"><caption></caption><caption>Sales</caption><tr><td>x</td></tr></table>'],
  ['popup-name', 'the caption of a table inside', 1, ['#a'], '<div role="grid" id="a"><table><caption>Sales</caption><tr><td>x</td></tr></table></div>'],
  ['popup-name', 'a fieldset with a legend', 1, [], '<fieldset role="listbox"><legend>City</legend>x</fieldset>'],
  ['popup-name', 'an empty legend', 1, ['#a'], '<fieldset role="listbox" id="a"><legend></legend>x</fieldset>'],
  ['popup-name', 'a legend that is not a child', 1, ['#a'], '<fieldset role="listbox" id="a"><div><legend>City</legend></div>x</fieldset>'],
  ['popup-name', 'a legend outside a fieldset', 1, ['#a'], '<div role="dialog" id="a"><legend>City</legend>x</div>'],
  ['popup-name', 'a select with a label', 1, [], '<label for="a">City</label><select multiple role="listbox" id="a"><option>x</option></select>'],
  ['popup-name', 'a select in its label', 1, [], '<label>City <select multiple role="listbox" id="a"><option>x</option></select></label>'],
  ['popup-name', 'a select with an empty label', 1, ['#a'], '<label for="a"> </label><select multiple role="listbox" id="a"><option>x</option></select>'],
  ['popup-name', 'a label that holds nothing but the select', 1, ['#a'], '<label><select multiple role="listbox" id="a"><option>x</option></select></label>'],
  ['popup-name', 'a select with a hidden label', 1, ['#a'], '<label for="a" hidden>City</label><select multiple role="listbox" id="a"><option>x</option></select>'],
  ['popup-name', 'an svg with a title element', 1, [], '<svg role="tree"><title>Files</title><text y="20">x</text></svg>'],
  ['popup-name', 'an svg with an empty title element', 1, ['#a'], '<svg role="tree" id="a"><title> </title><text y="20">x</text></svg>'],
  ['popup-name', 'an svg with a title attribute', 1, [], '<svg role="tree" title="Files"><text y="20">x</text></svg>'],
  ['popup-name', 'a title element deeper in an svg', 1, ['#a'], '<svg role="tree" id="a"><g><title>Files</title><text y="20">x</text></g></svg>'],
  ['popup-name', 'another element in an svg is no title', 1, ['#a'], '<svg role="tree" id="a"><desc>Files</desc><text y="20">x</text></svg>'],
  ['popup-name', 'a title element in HTML', 1, ['#a'], '<div role="tree" id="a"><title>Files</title>x</div>'],
  ['popup-name', 'a property named labels on a custom element', 1, ['#a'], '<p id="b">City</p><x-a role="listbox" id="a">x</x-a><script>a.labels = [b]</script>'],
  // what is hidden is not looked at
  ['popup-name', 'hidden in five ways', 0, [], '<div role="menu" hidden>x</div><div role="menu" style="visibility:hidden">x</div><div inert><div role="menu">x</div></div><div role="menu" aria-hidden="true">x</div><details><summary>x</summary><div role="menu">x</div></details>'],

  // double-role: every role, and the way up through shadow trees
  ...['combobox', 'grid', 'listbox', 'radiogroup', 'searchbox', 'slider', 'spinbutton', 'tablist', 'textbox', 'tree', 'treegrid'].map((role) => ['double-role', role, 2, ['#a'], `<div role="${role}" id="a"><p><b role="${role}">x</b></p></div>`]),
  ...[['textbox', 'type="text"'], ['textbox', 'type="email"'], ['textbox', 'type="tel"'], ['textbox', 'type="url"'], ['searchbox', 'type="search"'], ['spinbutton', 'type="number"'], ['slider', 'type="range"']].map(([role, type]) => ['double-role', `${role} around a native ${type}`, 2, ['#a'], `<div role="${role}" id="a"><input ${type}></div>`]),
  ['double-role', 'textbox around a text area', 2, ['#a'], '<div role="textbox" id="a"><textarea></textarea></div>'],
  ['double-role', 'combobox around a select', 2, ['#a'], '<div role="combobox" id="a"><select><option>x</select></div>'],
  ['double-role', 'a custom element with a type is no field', 1, [], '<x-a><input type="search"></x-a><script>document.querySelector("x-a").type = "search"</script>'],
  ['double-role', 'two roles', 2, [], '<div role="listbox"><b role="textbox">x</b></div>'],
  ['double-role', 'three deep are two pairs', 3, ['#a', '#b'], '<div role="tree" id="a"><div role="tree" id="b"><div role="tree">x</div></div></div>'],
  ['double-role', 'a grid in the cell of a grid', 2, [], '<div role="grid"><div role="row"><div role="gridcell"><div role="grid">x</div></div></div></div>'],
  ['double-role', 'a grid in the cell of a native table', 2, [], '<table role="grid"><tr><td><div role="grid">x</div></td></tr></table>'],
  ['double-role', 'the host and an element in its open root', 2, ['#a'], '<x-a role="combobox" id="a"><template shadowrootmode="open"><input role="combobox"></template></x-a>'],
  ['double-role', 'the host and an element in its closed root', 2, ['#a'], `<x-a id="a"></x-a>${element('x-a', "i.role = 'combobox'; this.attachShadow({ mode: 'closed' }).innerHTML = '<input role=combobox>'")}`],

  // label-target
  ['label-target', 'an id that is nowhere', 1, ['#a'], '<label for="gone" id="a">x</label>'],
  ['label-target', 'a hidden input cannot be labelled', 1, ['#a'], '<label for="b" id="a">x</label><input type="hidden" id="b">'],
  ['label-target', 'a form-associated element', 1, [], `<label for="b">x</label><x-a id="b">x</x-a>${element('x-a', '', true)}`],
  ['label-target', 'a label without for', 0, [], '<label>x <input></label>'],
  ['label-target', 'an output with for', 0, [], '<output for="gone">x</output>'],

  // nested-interactive: every outer role, every inner element
  ...['button', 'checkbox', 'link', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'option', 'radio', 'switch', 'tab'].map((role) => ['nested-interactive', `in a ${role}`, 1, ['#a'], `<div role="${role}" id="a"><input></div>`]),
  ['nested-interactive', 'in a tree item it is a question', 1, ['?#a'], '<div role="treeitem" id="a"><input></div>'],
  ['nested-interactive', 'in a native button', 1, ['#a'], '<button id="a"><input></button>'],
  ['nested-interactive', 'in a native link', 1, ['#a'], '<a href="?" id="a"><input></a>'],
  ['nested-interactive', 'an anchor without href is no link', 0, [], '<a><input></a>'],
  ...['<a href="?">x</a>', '<button>x</button>', '<input>', '<input type="date">', '<select></select>', '<select multiple></select>', '<details><summary>x</summary></details>', '<textarea></textarea>', '<b tabindex="-1">x</b>'].map((inside) => ['nested-interactive', `${inside} in an option`, /^<(a|button)/.test(inside) ? 2 : 1, ['#a'], `<div role="option" id="a">${inside}</div>`]),
  ...['button', 'checkbox', 'link', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'option', 'radio', 'switch', 'tab'].map((role) => ['nested-interactive', `role ${role} in an option`, 2, ['#a'], `<div role="option" id="a"><b role="${role}">x</b></div>`]),
  ...['combobox', 'searchbox', 'slider', 'spinbutton', 'textbox'].map((role) => ['nested-interactive', `role ${role} in an option`, 1, ['#a'], `<div role="option" id="a"><b role="${role}">x</b></div>`]),
  ['nested-interactive', 'a submenu in a menu item', 2, [], '<div role="menuitem">x<div role="menu" tabindex="-1"><div role="menuitem" tabindex="-1">y</div></div></div>'],
  ['nested-interactive', 'a branch in a tree item', 2, [], '<div role="treeitem">x<div role="group"><div role="treeitem" tabindex="-1">y</div></div></div>'],
  ['nested-interactive', 'only the nearest is reported', 2, ['?#b'], '<div role="link"><b role="treeitem" id="b"><input></b></div>'],
  ['nested-interactive', 'a slotted button in an option', 2, ['#h >> div'], '<x-a id="h"><template shadowrootmode="open"><div role="option"><slot></slot></div></template><button>x</button></x-a>'],
  ['nested-interactive', 'text in an option', 1, [], '<div role="option"><b>x</b></div>'],

  // tab-stops: every group role, and what is a stop
  ...['grid', 'listbox', 'menu', 'menubar', 'radiogroup', 'tablist', 'toolbar', 'tree', 'treegrid'].map((role) => ['tab-stops', role, 1, ['#a'], `<div role="${role}" id="a">${FOCUSABLE}</div>`]),
  ['tab-stops', 'the container and an item', 1, ['#a'], '<div role="listbox" id="a" tabindex="0"><b tabindex="0">1</b></div>'],
  ['tab-stops', 'a disabled button', 1, [], '<div role="toolbar"><button>1</button><button disabled>2</button></div>'],
  ['tab-stops', 'an anchor without href takes no focus', 1, [], '<div role="toolbar"><a>1</a><b tabindex="0">2</b></div>'],
  ['tab-stops', 'an anchor with href does', 1, ['#a'], '<div role="toolbar" id="a"><a href="?">1</a><b tabindex="0">2</b></div>'],
  ['tab-stops', 'an anchor with tabindex does', 1, ['#a'], '<div role="toolbar" id="a"><a tabindex="0">1</a><b tabindex="0">2</b></div>'],
  ['tab-stops', 'native radios with one name', 1, [], '<div role="radiogroup"><input type="radio" name="s"><input type="radio" name="s"></div>'],
  ['tab-stops', 'native radios without a name', 1, ['#a'], '<div role="radiogroup" id="a"><input type="radio"><input type="radio"></div>'],
  ['tab-stops', 'native radios with two names', 1, ['#a'], '<div role="radiogroup" id="a"><input type="radio" name="s"><input type="radio" name="t"></div>'],
  ['tab-stops', 'checkboxes with one name', 1, ['#a'], '<div role="toolbar" id="a"><input type="checkbox" name="s"><input type="checkbox" name="s"></div>'],
  ['tab-stops', 'a group in a group has its own stop', 2, [], '<div role="toolbar"><b tabindex="0">1</b><div role="radiogroup"><b tabindex="0">2</b></div></div>'],
  ['tab-stops', 'an open dialog in a toolbar has its own', 1, [], `<div role="toolbar"><b tabindex="0">1</b><div role="dialog">${FOCUSABLE}</div></div>`],
  ['tab-stops', 'a host that passes focus on, with its button', 1, [], '<div role="toolbar"><x-a tabindex="0"><template shadowrootmode="open" shadowrootdelegatesfocus><button>1</button></template></x-a></div>'],
  ['tab-stops', 'a host out of the Tab order takes its button along', 1, [], '<div role="toolbar"><b tabindex="0">1</b><x-a tabindex="-1"><template shadowrootmode="open"><button>2</button></template></x-a></div>'],
  ['tab-stops', 'a light wrapper out of the Tab order does not', 1, ['#a'], '<div role="toolbar" id="a"><b tabindex="0">1</b><div tabindex="-1"><button>2</button></div></div>'],
  ['tab-stops', 'a host in the Tab order does not', 1, ['#a'], '<div role="toolbar" id="a"><x-a tabindex="0"><template shadowrootmode="open"><button>2</button></template></x-a></div>'],
  ['tab-stops', 'no group', 0, [], FOCUSABLE],

  // the selector in a finding
  ['label-target', 'a tag name that needs escaping', 1, ['html > body > x-a\\.b > label'], '<x-a.b><label for="gone">x</label></x-a.b>'],
  ['label-target', 'an id used twice is no selector', 2, ['html > body > label:nth-of-type(1)', 'html > body > label:nth-of-type(2)'], '<label for="gone" id="a">x</label><label for="gone" id="a">x</label>'],
  ['label-target', 'an id that needs escaping', 1, ['#\\:r1\\:'], '<label for="gone" id=":r1:">x</label>'],
]

const T = '<div id="g"><button id="b">x</button></div>'
// ---- states: [what it shows, rules, states, looked at, findings, failures that must be there, html] ----
const STATES = [
  ['a state is opened from a fresh load', 'popup-name', [open, { ...open, name: 'again' }], ['as loaded', 'open', 'again'], [], [], '<button id="more" onclick="this.insertAdjacentHTML(\'afterend\', \'<div role=menu title=x>x</div>\')">x</button><script>if (document.querySelector("[role=menu]")) throw 1</script>'],
  ['the steps: fill, focus, press, wait, eval', 'popup-name', [{ name: 'typed', do: [{ fill: '#i', text: 'os' }, { focus: '#j' }, { press: 'a' }, { eval: "setTimeout(() => { document.querySelector('#m').hidden = i.value !== 'os' || j.value !== 'a' }, 50)" }, { wait: '#m' }], shows: '#m' }], ['as loaded', 'typed'], [], [], '<input id="i"><input id="j"><div id="m" role="menu" title="x" hidden>x</div>'],
  ['a step on an element that comes later', 'popup-name', [{ name: 's', do: [{ click: '#late' }], shows: '#m' }], ['as loaded', 's'], [], [], '<div id="m" role="menu" title="x" hidden>x</div><script>setTimeout(() => { document.body.insertAdjacentHTML("beforeend", "<button id=late onclick=m.hidden=false>x</button>") }, 400)</script>'],
  ['a fill without a text empties the field', 'popup-name', [{ name: 's', do: [{ fill: '#i' }], shows: '#m' }], ['as loaded', 's'], [], [], '<input id="i" value="x" oninput="m.hidden = i.value"><div id="m" role="menu" title="x" hidden>x</div>'],
  ['a step that finds no element', 'popup-name', [{ name: 's', do: [{ click: '#gone' }], shows: 'body' }], ['as loaded'], [], ['state "s": "#gone" finds no element'], '<div role="menu" title="x">x</div>'],
  ['a step that Playwright gives up, in one line', 'popup-name', [{ name: 's', do: [{ click: '#b' }], shows: 'body' }], ['as loaded'], [], ['state "s": locator.click: Timeout 1500ms exceeded.'], '<button id="b" hidden>x</button><div role="menu" title="x">x</div>'],
  ['a step that finds two', 'popup-name', [{ name: 's', do: [{ click: 'button' }], shows: 'body' }], ['as loaded'], [], ['state "s": "button" finds 2 elements'], '<button>1</button><button>2</button><div role="menu" title="x">x</div>'],
  ['a state that shows nothing', 'popup-name', [{ name: 's', do: [], shows: '#m' }], ['as loaded'], [], ['state "s": "#m" finds no visible element'], '<div id="m" hidden>x</div><div role="menu" title="x">x</div>'],
  ['a wait that ends without it', 'popup-name', [{ name: 's', do: [{ wait: '#m' }], shows: 'body' }], ['as loaded'], [], ['state "s": "#m" finds no visible element'], '<div role="menu" title="x">x</div>'],
  ['a rule without an element', 'popup-name', [], ['as loaded'], [], ['rule popup-name: found no element; it needs a shown menu, listbox, tree, grid or dialog'], 'x'],
  ['no redraw named', 'focus-redraw', [], ['as loaded'], [], ['rule focus-redraw: found no element; it needs a state with a redraw'], 'x'],
  ['a redraw while the rule is left out', 'popup-name', redraw('#gone', '#gone', ''), ['as loaded', 'drawn again'], [], [], '<div role="menu" title="x">x</div>'],
  ['a redraw that draws nothing', 'focus-redraw', redraw('#g', '#b', '1'), ['as loaded', 'drawn again'], [], ['state "drawn again": redraw: nothing in "#g" changed', 'rule focus-redraw: found no element; it needs a state with a redraw'], T],
  ['a change outside the group is no redraw', 'focus-redraw', redraw('#g', '#b', 'document.body.append(1)'), ['as loaded', 'drawn again'], [], ['state "drawn again": redraw: nothing in "#g" changed', 'rule focus-redraw: found no element; it needs a state with a redraw'], T],
  ['focus that does not arrive', 'focus-redraw', redraw('#g', '#g', 'g.append(1)'), ['as loaded', 'drawn again'], [], ['state "drawn again": redraw: "#g" does not take focus', 'rule focus-redraw: found no element; it needs a state with a redraw'], T],
  ['the group itself is replaced', 'focus-redraw', redraw('#g', '#b', 'g.outerHTML = g.outerHTML'), ['as loaded', 'drawn again'], ['#g'], [], T],
  ['the group is gone', 'focus-redraw', redraw('#g', '#b', 'g.remove()'), ['as loaded', 'drawn again'], ['#g'], [], T],
  ['focus goes elsewhere', 'focus-redraw', redraw('#g', '#b', 'g.append(1); o.focus()'), ['as loaded', 'drawn again'], ['#g'], [], `${T}<button id="o">o</button>`],
  ['replaced, and focus put back', 'focus-redraw', redraw('#g', '#b', 'g.outerHTML = g.outerHTML; b.focus()'), ['as loaded', 'drawn again'], [], [], T],
  ['an attribute that changes', 'focus-redraw', redraw('#g', '#b', 'b.title = 1'), ['as loaded', 'drawn again'], [], [], T],
  ['a group and its button in an open root', 'focus-redraw', redraw('#g', '#b', "document.querySelector('x-a').shadowRoot.querySelector('#b').title = 1"), ['as loaded', 'drawn again'], [], [], `<x-a><template shadowrootmode="open">${T}</template></x-a>`],
  ['a slotted button in a group of the root', 'focus-redraw', redraw('#g', '#b', "document.querySelector('x-a').shadowRoot.querySelector('#g').title = 1"), ['as loaded', 'drawn again'], [], [], '<x-a><template shadowrootmode="open"><div id="g"><slot></slot></div></template><button id="b">x</button></x-a>'],
  ['a change that focus itself makes is no redraw', 'focus-redraw', redraw('#g', '#b', '1'), ['as loaded', 'drawn again'], [], ['state "drawn again": redraw: nothing in "#g" changed', 'rule focus-redraw: found no element; it needs a state with a redraw'], `${T}<script>b.onfocus = () => requestAnimationFrame(() => { b.title = 1 })</script>`],
  ['a redraw in the next frame', 'focus-redraw', redraw('#g', '#b', 'requestAnimationFrame(() => { g.innerHTML = g.innerHTML }); 1'), ['as loaded', 'drawn again'], ['#g'], [], T],
  ['a text that changes', 'focus-redraw', redraw('#g', '#b', 'b.firstChild.data = 1'), ['as loaded', 'drawn again'], [], [], T],
  ['the focused button in a closed root is replaced', 'focus-redraw', redraw('x-a', 'x-a', "document.querySelector('x-a').draw()"), ['as loaded', 'drawn again'], ['x-a'], [], "<x-a></x-a><script>customElements.define('x-a', class extends HTMLElement { #r = this.attachShadow({ mode: 'closed', delegatesFocus: true }); constructor() { super(); this.draw() } draw() { this.#r.innerHTML = '<p><button>x</button></p>' } })</script>"],
  ['a text in a closed root changes', 'focus-redraw', redraw('div', 'x-a', "document.querySelector('x-a').draw()"), ['as loaded', 'drawn again'], [], [], "<div><x-a></x-a></div><script>customElements.define('x-a', class extends HTMLElement { #r = this.attachShadow({ mode: 'closed', delegatesFocus: true }); constructor() { super(); this.#r.innerHTML = '<button>x</button>' } draw() { this.#r.firstChild.firstChild.data = 'y' } })</script>"],
]

// ---- the source a finding names ----
const ARIA = 'https://www.w3.org/TR/wai-aria-1.2/#', HTML = 'https://html.spec.whatwg.org/multipage/', APG = 'https://www.w3.org/WAI/ARIA/apg/'
const SOURCES = [
  ['half-combobox', field(FULL), `${ARIA}combobox`],
  ['half-combobox', '<textarea aria-activedescendant="o"></textarea><i id="o">x</i>', `${ARIA}aria-activedescendant`],
  ['half-combobox', '<textarea aria-controls="o" aria-activedescendant="o"></textarea><i id="o">x</i>', 'https://www.w3.org/TR/html-aria/#el-textarea'],
  ['relation-target', '<p aria-describedby="gone">x</p>', `${ARIA}aria-describedby`],
  ['relation-target', '<button aria-expanded="true" aria-controls="">x</button>', `${HTML}common-dom-interfaces.html#attr-associated-element`],
  ['double-role', '<div role="tree"><div role="tree">x</div></div>', `${ARIA}tree`],
  ['popup-name', '<div role="tree">x</div>', `${ARIA}tree`],
  ['label-target', '<label for="gone">x</label>', `${HTML}forms.html#attr-label-for`],
  ['nested-interactive', '<div role="option"><input></div>', 'https://www.w3.org/TR/html-aria/#allowed-descendants-of-aria-roles'],
  ['nested-interactive', '<div role="treeitem"><input></div>', `${ARIA}treeitem`],
  ['tab-stops', `<div role="toolbar">${FOCUSABLE}</div>`, `${APG}patterns/toolbar/`],
  ['tab-stops', `<div role="tree">${FOCUSABLE}</div>`, `${APG}practices/keyboard-interface/#kbd_general_within`],
]

const [project, engines = 'chromium'] = process.argv.slice(2)
let bad = 0, ran = 0
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b)
function expect(name, got, want) {
  ran++
  if (same(got, want)) return
  bad++
  console.log(`BAD  ${name}\n       got  ${JSON.stringify(got)}\n       want ${JSON.stringify(want)}`)
}
const elements = (result) => result.findings.map((found) => (found.kind === 'question' ? '?' : '') + found.element)
const temporary = mkdtempSync(join(tmpdir(), 'ui-anatomy-'))
const server = createServer((request, response) => { response.statusCode = 404; response.end('<div role="menu" title="x">x</div>') })
try {
  if (!project) throw new CannotRun('a project with Playwright is needed')
  const playwright = playwrightFrom(project)
  await new Promise((done) => server.listen(0, '127.0.0.1', done))
  for (const engine of engines.split(',')) {
    const browser = await launch(playwright, engine), before = bad
    try {
      const run = (url, rules, states) => checkPage(browser, { url, rules: rules.split(','), states, timeout: 1500 })
      const nothing = (rules) => rules.split(',').map((rule) => `rule ${rule}: found no element`)
      const short = (result) => result.failures.map((failure) => failure.split(';')[0])

      for (const [file, rules, states, looked, found] of FILES) {
        const result = await run(address(fixture(file)), rules, states)
        expect(`${engine} ${file}`, [Object.values(result.counts), elements(result), result.failures], [looked, found, []])
      }
      for (const [file, old, now, found] of BROKEN) {
        const source = readFileSync(fixture(file), 'utf8')
        if (!source.includes(old)) throw new Error(`${file} no longer holds ${old}`)
        writeFileSync(join(temporary, file), source.replace(old, () => now))
        const result = await run(address(join(temporary, file)), 'half-combobox,relation-target,double-role,popup-name', [])
        expect(`${engine} ${file} without ${old}`, elements(result), found)
      }
      for (const [rule, what, looked, found, html] of CASES) {
        const result = await run(page(html), rule, [])
        expect(`${engine} ${rule}: ${what}`, [result.counts[rule], elements(result), short(result)], [looked, found, looked ? [] : nothing(rule)])
      }
      for (const [what, rules, states, looked, found, failures, html] of STATES) {
        const result = await run(page(html), rules, states)
        expect(`${engine} state: ${what}`, [result.looked, elements(result), result.failures], [looked, found, failures])
      }

      // What a finding says, that it is one finding over two states, and what is left out.
      const twice = await run(page('<div role="menu" id="a">x</div>'), 'popup-name', [{ name: 'again', do: [], shows: 'body' }])
      expect(`${engine} one finding, two states`, [twice.findings, twice.leftOut], [[{
        kind: 'finding', rule: 'popup-name', element: '#a', html: '<div role="menu" id="a">', is: 'a menu without a name',
        expected: 'aria-labelledby that points to its title or to the control that opens it, or aria-label',
        source: 'https://www.w3.org/WAI/ARIA/apg/practices/names-and-descriptions/#accessiblenameguidancebyrole', states: ['as loaded', 'again'],
      }], ['half-combobox', 'relation-target', 'double-role', 'label-target', 'nested-interactive', 'tab-stops', 'focus-redraw']])
      const grids = await run(page(`
        <table role="grid" id="old" summary="Sales"><tr><td>x</td></tr></table>
        <table role="grid" id="unnamed"><tr><td>x</td></tr></table>
        <table role="grid" summary="Sales" aria-label="Sales"><tr><td>x</td></tr></table>
        <table role="grid" summary="Sales"><caption>Sales</caption><tr><td>x</td></tr></table>
      `), 'popup-name', [])
      expect(`${engine} grid names from summary, nothing, a label and a caption`, [
        grids.counts['popup-name'], grids.failures, elements(grids), grids.findings.map(({ is, expected }) => [is, expected]),
      ], [4, [], ['#old', '#unnamed'], [
        ['a grid named only by the obsolete summary attribute', 'a <caption>, aria-labelledby or aria-label'],
        ['a grid without a name', 'aria-labelledby that points to its title or to the control that opens it, or aria-label'],
      ]])
      const captions = await run(page(`
        <table role="grid" summary="Sales"><caption> </caption><tr><td>x</td></tr></table>
        <table role="grid" summary="Sales"><caption hidden>Totals</caption><tr><td>x</td></tr></table>
      `), 'popup-name', [])
      expect(`${engine} an empty or hidden caption blocks summary`, captions.findings.map(({ is }) => is),
        ['a grid without a name', 'a grid without a name'])
      const four = await run(page(`<div role="toolbar">${FOCUSABLE}${FOCUSABLE}</div>`), 'tab-stops', [])
      expect(`${engine} four tab stops, three named`, four.findings[0].is, `4 tab stops in one toolbar: ${[1, 2, 3].map((n) => `html > body > div > b:nth-of-type(${n})`).join(', ')} and more`)
      const to = async (js) => (await run(page(`${T}<button id="o">o</button>`), 'focus-redraw', redraw('#g', '#b', js))).findings[0].is
      expect(`${engine} where focus went`, [await to('g.remove()'), await to('g.append(1); o.focus()')], ['focus was on #b and is on body after the redraw', 'focus was on #b and is on button#o after the redraw'])
      const expected = async (html) => (await run(page(html), 'relation-target', [])).findings[0].expected
      expect(`${engine} what a relation needs, open and not`, [await expected('<p aria-expanded="true" aria-describedby="gone">x</p>'), await expected('<p aria-describedby="gone">x</p>')], ['aria-describedby names elements that exist in the same tree while the popup is open', 'aria-describedby names elements that exist in the same tree'])
      for (const [rule, html, source] of SOURCES) expect(`${engine} ${rule}: its source for ${html}`, (await run(page(html), rule, [])).findings.map((found) => found.source), [source])
      const long = await run(page(`<div role="menu" id="a" data-x="${'y'.repeat(300)}">x</div>`), 'popup-name', [])
      expect(`${engine} a long start tag is cut`, long.findings[0].html.length, 160)

      // The command: exit codes and output.
      const command = (...args) => { const { status, stdout, stderr } = spawnSync(process.execPath, [join(HERE, 'check-page.mjs'), project, ...args, '--engine', engine], { encoding: 'utf8' }); return { status, stdout, stderr } }
      const statesFile = join(temporary, 'states.json')
      writeFileSync(statesFile, JSON.stringify([open]))
      const passed = command(fixture('relation-target.pass.html'), '--rules', 'relation-target', '--states', statesFile)
      expect(`${engine} command: pass`, [passed.status, /^states looked at: as loaded, open$/m.test(passed.stdout), /^ok +relation-target: 4 looked at$/m.test(passed.stdout), /^left out by --rules: half-combobox, /m.test(passed.stdout)], [0, true, true, true])
      const failed = command(fixture('popup-name.fail.html'), '--rules', 'popup-name')
      expect(`${engine} command: finding`, [failed.status, ['FINDING  popup-name: #more-menu', 'element:  <div role="menu" id="more-menu">', 'is:       a menu without a name', 'expected: aria-labelledby', 'source:   https://www.w3.org/', 'states:   as loaded', '1 finding(s), 0 question(s), 0 failure(s)'].filter((line) => !failed.stdout.includes(line)), /^ok/m.test(failed.stdout)], [1, [], false])
      const asked = command(page('<div role="treeitem"><input></div>'), '--rules', 'nested-interactive')
      expect(`${engine} command: a question alone`, [asked.status, asked.stdout.includes('QUESTION nested-interactive'), asked.stdout.includes('decide:   can it')], [0, true, true])
      const empty = command(page('x'), '--rules', 'popup-name')
      expect(`${engine} command: a rule without an element`, [empty.status, empty.stdout.includes('FAILED   rule popup-name: found no element'), /^ok/m.test(empty.stdout)], [1, true, false])
      const every = command(page('x'))
      expect(`${engine} command: every rule by default`, [every.status, every.stdout.match(/^FAILED/gm).length, every.stdout.includes('left out')], [1, 8, false])
      const json = command(fixture('popup-name.fail.html'), '--rules', 'popup-name', '--json')
      expect(`${engine} command: --json`, [json.status, JSON.parse(json.stdout).findings.length], [1, 1])
      const slow = command(fixture('relation-target.pass.html'), '--rules', 'popup-name', '--timeout', '1', '--states', statesFile)
      expect(`${engine} command: --timeout`, [slow.status, slow.stdout.includes('FAILED   state "open"')], [1, true])
      const missing = await run(`http://127.0.0.1:${server.address().port}/`, 'popup-name', []).catch((error) => error)
      expect(`${engine} an HTTP error is no page`, [missing instanceof CannotRun, missing.message], [true, 'the page did not load: HTTP 404'])
      const nowhere = command('http://127.0.0.1:1/', '--rules', 'popup-name')
      expect(`${engine} command: a page that does not load`, [nowhere.status, nowhere.stderr.startsWith('the page did not load: ')], [2, true])
      console.log(`${engine} ${browser.version()}: ${bad === before ? 'every case as expected' : `${bad - before} case(s) not as expected`}`)
    } finally { await browser.close() }
  }
  console.log(`check-rules: ${ran} cases, ${bad} bad`)
  process.exitCode = bad ? 1 : 0
} catch (error) {
  if (!(error instanceof CannotRun)) throw error
  console.error(`${error.message}\nusage: node scripts/check-rules.mjs <project-with-playwright> [chromium,firefox,webkit]`)
  process.exitCode = 2
} finally { server.close(); rmSync(temporary, { recursive: true, force: true }) }
