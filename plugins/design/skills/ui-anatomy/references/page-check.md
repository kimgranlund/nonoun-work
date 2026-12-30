# Check a rendered page

`scripts/check-page.mjs` opens a page in a real browser and reports structural mistakes in what is shown. It needs no manifest and no change to the page, and works for any framework, because it reads the DOM the browser has.

Contents: [Run it](#run-it) · [States](#states) · [Read the report](#read-the-report) · [Rules](#rules) · [Compared with axe-core](#compared-with-axe-core) · [Run axe-core for the rest](#run-axe-core-for-the-rest) · [What it does not see](#what-it-does-not-see)

## Run it

```sh
node scripts/check-page.mjs <project> <url|file.html> [--states <file.json>] [--rules <a,b>] [--engine chromium|firefox|webkit] [--timeout <ms>] [--json]
```

`<project>` is a folder with `playwright` or `playwright-core` installed. The checker takes Playwright and its browsers from there and writes nothing to it. A page that loads modules needs a server, because a browser does not load them from a file.

| Exit | Meaning |
|---|---|
| 0 | Every rule looked at something and found nothing wrong. Questions may remain |
| 1 | A finding, a state that did not open, or a rule or selector that found no element |
| 2 | A wrong argument, no Playwright, no browser, or a page that did not load |

A rule that finds no element fails, because it has checked nothing. If the page has no such part, name the rules that apply with `--rules`; the report then says which ones were left out.

## States

Most popups are closed when a page loads. The checker looks at the page as loaded and then once per state in a JSON file, each time on a fresh load:

```json
[
  {
    "name": "menu open",
    "do": [{ "click": "#more" }],
    "shows": "#more-menu"
  },
  {
    "name": "bold switched on",
    "do": [],
    "shows": "#tools",
    "redraw": { "group": "#tools", "focus": "#bold", "do": [{ "press": "Enter" }, { "wait": "#bold[aria-pressed=true]" }] }
  }
]
```

- `do` holds steps. Each has one of `click`, `focus`, `fill` (with `text`) and `wait` with a selector, `press` with a key, or `eval` with JavaScript that runs in the page. `wait` waits until an element is visible.
- `shows` is required: a selector that is visible once the state is open. Without it, a popup that never opened would count as checked.
- A selector in `click`, `focus`, `fill`, or in `group` and `focus` of a redraw, must find exactly one element. Selectors are Playwright's and reach into open shadow roots.
- `redraw` serves the rule `focus-redraw`. The checker puts focus on `focus`, runs the steps and asks whether focus is still inside `group`. Something in the group must change, or the state fails. Use `press` or `eval`: a click outside the group moves focus by itself.

## Read the report

- `FINDING` names the element as a selector, its start tag, the rule, what is there, what is expected, the source and the states it was seen in.
- `QUESTION` is the same, with something a person must decide. It does not change the exit code.
- `FAILED` is a state, a selector or a rule that could not check anything.
- `ok` says how many elements a rule looked at, over all states.
- `>>` in a selector enters a shadow root.

## Rules

Role, name, states and relations are read from attributes, from element references and from `ElementInternals`, also when those are in a private field, and in closed shadow roots created by script. Only shown elements count: not `hidden`, `inert` or `aria-hidden="true"`.

| Rule | Reports | Source |
|---|---|---|
| `half-combobox` | A text field with an active option in `aria-activedescendant` that lacks `role="combobox"`, `aria-expanded` or `aria-controls` | [combobox](https://www.w3.org/TR/wai-aria-1.2/#combobox), [aria-activedescendant](https://www.w3.org/TR/wai-aria-1.2/#aria-activedescendant) |
| `relation-target` | An id in `aria-labelledby` or `aria-describedby` that no element in the same tree has. While `aria-expanded` is `true`, also in `aria-controls`, `aria-owns` and `aria-activedescendant`, and each of these that is empty, except `aria-activedescendant` | [ID references](https://html.spec.whatwg.org/multipage/common-dom-interfaces.html#attr-associated-element) |
| `double-role` | A combobox, grid, listbox, radiogroup, searchbox, slider, spinbutton, tablist, textbox, tree or treegrid inside an element with the same role. A widget in a grid cell is a widget of its own | [One element per composite role](element.md#which-element) |
| `popup-name` | A menu, listbox, tree, grid or dialog without a name, or a table with `role="grid"` named only by `summary` | [Roles that need a name](element.md#what-each-element-carries) |
| `label-target` | A `label` whose `for` names no element, or one that cannot be labelled | [`for`](https://html.spec.whatwg.org/multipage/forms.html#attr-label-for) |
| `nested-interactive` | An interactive element or a `tabindex` inside a button, checkbox, link, menu item, option, radio, switch or tab. In a tree item it is a question. A submenu is a widget of its own | [ARIA in HTML](https://www.w3.org/TR/html-aria/#allowed-descendants-of-aria-roles) |
| `tab-stops` | More than one tab stop in a grid, listbox, menu, menubar, radiogroup, tablist, toolbar, tree or treegrid. Native radios with one `name` are one stop; an inner group or dialog counts for itself | [Keyboard navigation inside components](https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/#kbd_general_within) |
| `focus-redraw` | Focus that is no longer in the group after its content was drawn again | [Identity across a redraw](ownership.md#identity-across-a-redraw) |

- **Text area.** ARIA in HTML allows a `textarea` [no role but textbox](https://www.w3.org/TR/html-aria/#el-textarea), and a textbox may point to an option in a list it names in `aria-controls`. So a text area with that relation is a question: does the user learn that a list is open? Without `aria-controls` it is a finding. If a project sets `role="combobox"` on it anyway, this rule asks for the whole pattern, and axe-core reports the role.
- **What counts as a name.** `aria-label`, `aria-labelledby`, `title`, and what HTML itself takes: the [`caption`](https://www.w3.org/TR/html-aam-1.0/#table-element-accessible-name-computation) of a table, the [`legend`](https://www.w3.org/TR/html-aam-1.0/#fieldset-element-accessible-name-computation) of a fieldset, a `label` of a select or of a form-associated custom element, and the `title` child of an SVG element. A caption, legend or label that is empty or hidden is no name. A `figcaption` is none for these roles: Chromium 153 does not use it.
- **Grid names.** A table with `role="grid"` can get its name from the obsolete `summary` attribute. If that is its only name, `popup-name` reports the obsolete attribute. Use a visible `caption`, `aria-labelledby` or `aria-label` instead. A blank `summary` gives no name. Even an empty or hidden `caption` prevents a grid from taking its name from `summary`. The check accepts a `title`, though Chromium can prefer `summary` to it.
- **Menu name.** A name is [recommended](https://www.w3.org/WAI/ARIA/apg/practices/names-and-descriptions/#accessiblenameguidancebyrole) for a menu and required for the other four.
- **Tab stops** are counted from `tabIndex`, not by pressing Tab, so an engine whose Tab key passes over buttons gives the same result.

## Compared with axe-core

axe-core 4.14.1, its rules read in `axe.js` on 2026-12-24, not run. "Review" means axe-core reports the element as incomplete, for a person to look at. The checker holds only rules that axe-core covers in part or not at all. A rule it covers in part is run whole here, so one fault can be in both reports.

| Wanted rule | axe-core | What axe-core does, and what is open |
|---|---|---|
| Half-built pattern (`half-combobox`) | Partly covered | `aria-required-attr` asks for `aria-expanded` and `aria-controls` once `role="combobox"` is written, unless it is closed. A text field without the role passes: a textbox may have `aria-activedescendant` |
| Empty or dangling reference (`relation-target`) | Partly covered | `aria-valid-attr-value` fails a dangling `aria-activedescendant` or `aria-owns`, and a dangling `aria-controls` without `aria-haspopup`. With `aria-haspopup`, and for `aria-labelledby` and `aria-describedby`, it is a review. An empty value passes, and so does a list in which one id of several exists |
| Same widget role twice in one widget (`double-role`) | Not covered | `nested-interactive` sees a focusable control inside a slider, because the children of a slider are presentational. It does not compare roles |
| Missing or obsolete popup name (`popup-name`) | Partly covered | `aria-dialog-name` and `aria-input-field-name` read `role="dialog"` and `role="listbox"`, but skip a listbox that is the popup of a combobox. No rule asks for the name of a menu, tree, grid or native `dialog` |
| Label tied to an element that cannot be labelled (`label-target`) | Not covered | `label` starts from inputs and text areas. It reports the field that is left without a name, not the label |
| Interactive inside interactive (`nested-interactive`) | Partly covered | `nested-interactive` covers roles with presentational children, such as button, option and tab, and focusable descendants with a widget role. Open: links, menu items and tree items, and a `tabindex` on an element without a role |
| More than one tab stop (`tab-stops`) | Not covered | `tabindex` reports only values above 0 |
| Focus lost in a redraw (`focus-redraw`) | Not covered | axe-core looks at one moment and does not redraw |
| Role and relations through `ElementInternals` | Partly covered | Role and values are read if the internals are in a property named `_internals`, `internals` or `internals_`, a symbol described as `internals` or `privateInternals`, or a map the page provides, not in a private field. Rules that select by `[role="..."]` skip such an element |

These wanted checks are covered and not repeated here: a required attribute of a role (`aria-required-attr`), required children and parents (`aria-required-children`, `aria-required-parent`), names of buttons, fields and options (`button-name`, `label`, `aria-input-field-name`, `aria-toggle-field-name`), an id used twice in a relation (`duplicate-id-aria`), and a role an element may not have (`aria-allowed-role`).

## Run axe-core for the rest

Add [axe-core](https://github.com/dequelabs/axe-core) to the project as a development dependency and run it in the same states: load `axe.min.js` into the opened page, call `axe.run()`, and read both `violations` and `incomplete`. Its README describes the call and the integrations for test tools. Keep the two reports side by side; neither replaces a test with a screen reader.

## What it does not see

- Content of an `iframe`: open that page by its own address.
- A closed shadow root that is written in the HTML (`shadowrootmode="closed"`).
- A state nobody named. The report lists the ones it looked at.
- Whether keys work, and whether a name is a good one.
- An element that another one takes in through `aria-owns`: it counts where it stands in the DOM.
- A page behind a sign-in, unless the steps sign in.
