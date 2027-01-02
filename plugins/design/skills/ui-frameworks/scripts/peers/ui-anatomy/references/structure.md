<!-- Generated copy of the words in plugins/design/skills/ui-anatomy/SKILL.md and two sections of plugins/design/skills/ui-anatomy/references/parts-record.md. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs. -->

# Structure of a component

## Words

| Word | Meaning |
|---|---|
| Root | The outermost element of a component: the custom element, or a native element in a framework. It carries the author attributes, the ARIA role and the states |
| Part | A named element of a component, marked `data-part="<name>"`. The page may write it or the component may create it |
| Author attribute | An attribute on the root that the component declares as its public API and that the person writing the markup sets: a variant, a value, or a state such as `disabled` |
| Managed attribute | An attribute the component writes on its own root or parts after it starts: the role, `tabindex`, the ARIA states that mirror author attributes, and `data-*` states. The author does not write a managed state attribute. A `role`, a `tabindex` or a naming attribute the author did write is left as written |

## Fields

The format is parts-record.schema.json. Every field is compared; a field that nothing reads does not belong in it. A text field takes `?` where nobody has decided yet: that value is not compared, and the command says so and exits 1.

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
| `owner` | `page` or `component`: who writes it | A page does not show it. Each difference names it, so you know whose code to change |
| `role` | The role given by attribute or `ElementInternals`. `null`: none is given and the native one applies | Another role, or one where none belongs |
| `name` | Where its name comes from | Another source |
| `content` | What it may hold besides other parts | The first thing that goes beyond it |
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
