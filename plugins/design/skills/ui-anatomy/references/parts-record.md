# Parts record

A parts record is a JSON file with the structure of one component: its parts, who owns each one, where role, name, focus, label and form value sit. A program compares it with a rendered page or with another record. Paint, lengths, keys and events are not in it.

Contents: [Example](#example) · [Fields](#fields) · [Name and content](#name-and-content) · [Compare with a page](#compare-with-a-page) · [Your own names](#your-own-names) · [Compare two records](#compare-two-records) · [A first record from a page](#a-first-record-from-a-page) · [Example records](#example-records) · [The kit of ui-frameworks](#the-kit-of-ui-frameworks) · [What it does not see](#what-it-does-not-see)

## Example

An email field. The component adds the error while the value is wrong:

```json
{
  "focus": "control",
  "label": "control",
  "form": "control",
  "tabStops": "1",
  "states": { "invalid": { "part": "control", "source": "[aria-invalid=true]" } },
  "parts": {
    "root": { "element": "div", "owner": "page", "role": null, "name": "none", "content": "none" },
    "label": {
      "element": "label", "owner": "page", "role": null, "name": "none", "content": "static", "in": "root", "at": "start",
      "relations": { "for": { "to": "control" } }
    },
    "control": {
      "element": "input", "owner": "page", "role": null, "name": "label", "content": "none", "in": "root", "at": "after label",
      "attrs": { "aria-invalid": { "owner": "component" } },
      "relations": { "aria-errormessage": { "to": "error", "when": "invalid" } }
    },
    "error": { "element": "p", "owner": "component", "role": null, "name": "none", "content": "text", "in": "root", "when": "invalid" }
  }
}
```

## Fields

The format is [parts-record.schema.json](parts-record.schema.json). Every field is compared; a field that nothing reads does not belong in it. A text field takes `?` where nobody has decided yet: that value is not compared, and the command says so and exits 1.

For the component. The first three are required and may be `null`, or several names with spaces between them:

| Field | Meaning | Reported on a page |
|---|---|---|
| `focus` | The part that takes DOM focus | It cannot take focus. With `null`: a part is a tab stop |
| `label` | The part a `label` element points to | It cannot be labelled, or a label points to another part |
| `form` | The part that submits the value | It cannot submit one, or another part has a `name` and submits too |
| `tabStops` | Optional. Tab stops in one instance: `1`, `2`, `0..1` | Another number. Hidden elements do not count, native radios with one `name` are one |
| `states` | Optional. Per state the `part` that shows it and the `source`, a CSS selector the part matches while it holds | A state that held in no look, so that nothing can be said about it |

For each part. The first five are required. The part `root` is required and has no `in`, `at`, `region`, `count`, `when`, `lazy` or `tree`:

| Field | Meaning | Reported on a page |
|---|---|---|
| `element` | The tag, several tags (`input select`), `*` for any, or `::before` or `::after` of the part it is in | Another tag, or a pseudo-element that is not drawn |
| `owner` | `page` or `component`: [who writes it](ownership.md#parts) | A page does not show it. Each difference names it, so you know whose code to change |
| `role` | The role given by attribute or `ElementInternals`. `null`: none is given and the native one applies | Another role, or one where none belongs |
| `name` | [Where its name comes from](#name-and-content) | Another source |
| `content` | [What it may hold besides other parts](#name-and-content) | The first thing that goes beyond it |
| `in` | The nearest part around it, or several to choose from | It is inside another part |
| `region` | Optional logical `start`, `main` or `end` among siblings, with any number in each band | A marked sibling from a later band comes before it |
| `at` | `start`, `end` or `after <part>`, among its siblings. Several parts may be at the start or the end | Something else comes before it, or after it |
| `count` | How many there are in each part named by `in`, or in the root: `1`, `0..1`, `1..`. Without it, one | Too few or too many |
| `when` | The state it exists in. In every other state it is not in the DOM. A part that is only hidden has no `when` | It is missing in the state, or there without it |
| `lazy` | `true`: the component makes it when it is first needed | Nothing while it is missing. Once there, `count` holds |
| `tree` | `light` or `shadow`: in the tree of the root, or in a shadow tree below it | It is in the other tree |
| `attrs` | Per attribute the `value`, or none for any value, and the `owner` if it is not that of the part | It is missing or has another value. The difference names the owner of the attribute |
| `relations` | Per relation the part it leads `to`, and `when`, a state, if it is needed only then. `for`, `aria-labelledby`, `aria-describedby`, `aria-controls`, `aria-owns`, `aria-activedescendant` and `aria-errormessage` | It is missing, names an id that does not exist, or leads elsewhere. One right target among several is enough |

### Composite controls in reading order

Use `at` for exact order. It already handles a prefix `after icon`. Use `region` only to distinguish the main value from similar text around it or to preserve the order of bands when optional parts disappear. A part may use both. Only marked siblings participate in the band check. No wrapper, attribute or slot change is required. Keep DOM order in RTL.

| Start | Main | End | Adjacent gaps |
|---|---|---|---|
| Icon, prefix | Label | Suffix, icon | 4 |
| Text | Label | Icon | 2 |
| Icon | Label | Text | 2 |
| Icon, tag menu trigger | Label or editable value | Text | 3 |

Give each part a name such as `prefix` or `trailing-icon`. Separately describe what it holds (`content`), who writes it (`owner`) and how it behaves (`element`, `role`, `attrs` and `relations`). A decorative icon can be a page-owned, hidden-from-accessibility span with static content. Measure its box separately from the glyph. Use `ui-iconographer` for drawing detail if installed.

For a field the visible value in main need not name the input. Put `<label for="query">Search</label>` outside the control, give the input `id="query" name="q"`, and set its record name to `label`. Put the tag menu trigger in a sibling `button type="button"` with its own name and expanded state. Never nest a menu action in a button. Use `"focus":"trigger value"`, `"tabStops":"2"`, `"label":"value"` and `"form":"value"`. Tab visits trigger then value. Only the input contributes form data. Verify actual keyboard behavior, visible focus and targets separately (24 CSS px pointer, 44 coarse, or document the exception). For menu keys and focus return use `ui-interaction-dev` if installed.

## Name and content

`name`, the first that applies:

| Value | The name comes from |
|---|---|
| `aria-labelledby` | The elements it points to |
| `aria-label` | The attribute, or `ElementInternals` |
| `label` | A `label` element, a `caption` or a `legend` that is shown |
| `content` | Its own text, for a role or an element that [takes its name from content](https://www.w3.org/TR/wai-aria-1.2/#namefromcontent), such as a button or an option |
| `title` | The attribute |
| `none` | Nothing. Right for a box, a hint or the label itself |
| `any` | One of them; the page decides which |

`content`, from narrow to wide. Parts are always allowed: `in` says where they belong.

| Value | Besides parts it may hold |
|---|---|
| `none` | Nothing |
| `text` | Text |
| `static` | Text and elements that cannot be operated. Use it inside a button, option or tab |
| `any` | Anything |

## Compare with a page

```sh
node scripts/compare-record.mjs <record.json> <project> <url|file.html> [--map <map.json>] [--states <file.json>] [--engine chromium|firefox|webkit] [--timeout <ms>] [--json]
```

`<project>`, the page and the states file are those of [the page checker](page-check.md#run-it). The page is looked at as loaded and then in each state, every time on a fresh load. A `redraw` in the states file is not used here.

- A part is the element with `data-part="<name>"`, unless a [map](#your-own-names) says otherwise. Every `root` on the page is compared, and a part belongs to the nearest root around it.
- `FIRST` is the first differing part, with its owner, the element, what is there and what is expected. `ALSO` are the others. Missing and misplaced parts come before what a part carries, because the second often follows from the first.
- `FAILED` is a state that did not open, a page without a root, or a state of the record that held in no look. Give each state of the record an entry in the states file.
- Exit 0: no difference. 1: a difference, a failure or an open value. 2: a wrong argument, record or map, no browser, or a page that did not load.

Run the page checker too. It knows what is wrong in any component; the record knows what this one should be.

## Your own names

A map says where the parts of the record are on your page. The markup stays as it is:

```json
{
  "root": ".email-box",
  "parts": {
    "control": { "selector": ".email-box input" },
    "error": { "name": "message" }
  }
}
```

- `selector` is a CSS selector, matched on elements inside the root, also in shadow trees. It does not cross from one tree into another.
- `name` is the project's own name: here the error is `data-part="message"` on the page, or the part `message` in the other record.
- `root` is the selector of the root. A part the map does not name keeps `data-part`.

## Compare two records

```sh
node scripts/compare-record.mjs <record.json> <other-record.json> [--map <map.json>] [--json]
```

For two versions of a component, or the same one in two frameworks. It needs no browser. Parts that only one record has come first, then the fields, in the order of the first record. The owner is the one in the first record. With a map, its names are those of the second record.

## A first record from a page

```sh
node scripts/draft-record.mjs <project> <url|file.html> [--map <map.json>] [--states <file.json>] > <record.json>
```

It looks at the page as loaded and at one named state after another, and writes what it saw. The parts are those of the map, or without parts in a map every `data-part`. A page cannot say everything, and the record does not guess:

- `owner`, `content` (what may be there, not what is there) and `count` (whether it is required) are always `?`.
- `when` is `?` for a part or a relation that was not there every time.
- `role` and `name` are `?` if they differ between elements of one part. Often these are two parts.
- `focus`, `label` and `form` are `?` if a part could do it and none does.
- `at`, `attrs`, `states` and pseudo-elements are left out. Add those that matter.

Decide the open values, then compare the record with the page.

## Example records

In `examples/`: a record, its page, its states if it has any, and for the menu a map, because its page has no `data-part`.

| Record | Shows |
|---|---|
| `combobox` | Focus stays in the input, the options are reached by `aria-activedescendant` |
| `combobox-textarea` | The same on a text area: [no combobox role](element.md#which-element), and a list that exists only while open |
| `grid` | One tab stop, on a header or a cell |
| `tree` | Items in the root or in a group, each named by its label |
| `menu` | Rows of three roles, a line, a set of choices, a drawn mark |
| `field` | A label, a control of three possible elements, a hint, and an error with a state |
| `pad` | Two axes: two inputs, so two parts for focus, label and form value |

They are examples of the format, not finished components: the pages have only the script that opens a state.

## The kit of ui-frameworks

Each component of the skill `ui-frameworks` has a record in this format, `<id>.parts.json`, and its manifest names it. That skill holds the table from the fields of an older manifest to these, and the command that moves them. Four things are particular to the kit:

- A root that a list gives its tabindex has `focus` on `root` and no `attrs.tabindex`. A root that is a tab stop by itself has it, with the owner `component`.
- States that only a pointer or the keyboard brings about, such as hover, stay in the manifest. No attribute shows them.
- A role that the component gives an element later, or that the page gives a plain one, is in the record like any other. The manifest marks it.
- One role per part. An alert that is a `status` or an `alert` by its variant differs on one of the two; list that where you compare.

## What it does not see

- A part outside its root, such as a popup moved to the end of `body`. Take a root that holds both, or keep a record for each.
- A part of another component inside this one that has the same `data-part`. Give the part a selector in the map.
- An element that is no part, unless `content` rules it out.
- The name of an `input` of type `submit`, `reset` or `button`, which is its `value`.
- What the page checker does not see either: [the list](page-check.md#what-it-does-not-see).
