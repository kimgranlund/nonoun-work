---
name: ui-anatomy
description: Decide or review the structure of a UI component, in plain HTML, custom elements, React, Svelte or Solid; NOT its keys and events (ui-interaction-dev). Covers which element to use, who owns each part and attribute, which element holds focus, role, name, label and form value, relations by id, late or nested children, where state lives. Checks a rendered page for structural mistakes, and compares it with a record of the component's parts. NOT for lengths (ui-geometry), paint (ui-materials), words (ui-content) or building a kit (ui-frameworks).
---

# UI anatomy

Choose and review a component's elements, owners, roles, names, focus, values and states.

Contents: [Route](#route) · [Words](#words) · [Procedure](#procedure) · [Neighbors](#neighbors) · [Sources](#sources)

## Route

Run from this folder with Node.js 22 or newer. Page checks need Playwright and its browser.

Read the row whose question is open.

| Question | Read |
|---|---|
| Native element, a role, or a new element? | [element.md](references/element.md#which-element) |
| Which element carries role, name, label target and form value? | [element.md](references/element.md#what-each-element-carries) |
| How do two elements refer to each other? | [element.md](references/element.md#relations) |
| Which element holds focus, and how many tab stops does a group have? | [element.md](references/element.md#focus-and-tab-stops) |
| What may a part contain? | [element.md](references/element.md#what-a-part-may-contain) |
| Who owns this part: page, framework or component? | [ownership.md](references/ownership.md#parts) |
| The page wrote an attribute the component also writes. Who wins? | [ownership.md](references/ownership.md#attributes) |
| Children arrive late, are replaced, are wrapped, or the component sits inside its own kind | [ownership.md](references/ownership.md#children) |
| What must stay the same element when a list is drawn again? | [ownership.md](references/ownership.md#identity-across-a-redraw) |
| Where does the state live? Draft or accepted value? | [ownership.md](references/ownership.md#state) |
| What changes in shadow DOM? | [shadow-dom.md](references/shadow-dom.md) |
| What changes in React, Svelte or Solid, and with server rendering? | [frameworks.md](references/frameworks.md) |
| What does the mistake look like, and what is right? | [mistakes.md](references/mistakes.md) |
| Which structural mistakes does this rendered page have? | [page-check.md](references/page-check.md), run `node scripts/check-page.mjs <project-with-playwright> <url>` |
| How is the structure written down, so that a program can compare it with a page or another version? | [parts-record.md](references/parts-record.md), run `node scripts/compare-record.mjs <record.json> <project-with-playwright> <url>` |
| Draft from `data-part="root"` and its marked parts, or supply `--map <map.json>` | [parts-record.md](references/parts-record.md#a-first-record-from-a-page), run `node scripts/draft-record.mjs <project-with-playwright> <url> > draft.json` |

## Words

These words have their home here. `ui-frameworks` uses them and the parts record for its kit, from a generated copy.

| Word | Meaning here |
|---|---|
| Root | The outermost element of a component: the custom element, or a native element in a framework. It carries the author attributes, the ARIA role and the states |
| Part | A named element of a component, marked `data-part="<name>"`. The page may write it or the component may create it |
| Author attribute | An attribute on the root that the component declares as its public API and that the person writing the markup sets: a variant, a value, or a state such as `disabled` |
| Managed attribute | An attribute the component writes on its own root or parts after it starts: the role, `tabindex`, the ARIA states that mirror author attributes, and `data-*` states. The author does not write a managed state attribute. A `role`, a `tabindex` or a naming attribute the author did write is left as written |
| Parts record | A JSON file with the parts of one component, their owners, roles and relations: [parts-record.md](references/parts-record.md) |
| Page | Whoever writes the markup around and inside the component, by hand or through a framework |

Three words have several meanings across projects. Here each has one:

| Word | Only meaning here |
|---|---|
| `slot` element | The HTML element in a shadow tree that shows children of the shadow host. Not a length, not a part |
| Shadow host | The element a shadow root is attached to. In light DOM there is none: say root |
| Variant | An author attribute that picks a look from a closed set. It changes neither behavior nor ARIA state. Two versions with different parts are two structures, not two variants |

## Procedure

1. List the elements. For each: native or not, owner, role, where its name comes from ([element.md](references/element.md), [ownership.md](references/ownership.md)).
2. Per control, name one owner each for focus, label target and form value where applicable. A form can have several stops. Use Tab and Shift+Tab. Fill and submit by keyboard. Check that focus stays visible.
3. For each attribute that both page and component may write, pick its row in [the attribute table](references/ownership.md#attributes).
4. Name the one source of each state.
5. For changing children, try replacement, wrapping, moves and nesting. Redraw lists with focus inside.
6. Compare the result with the [seven mistakes](references/mistakes.md).
7. Report element, rule and fix. Open popups with [checker states](references/page-check.md#states). Rules with no target fail. Select applicable rules with `--rules` (e.g. `--rules label-target` for labels alone). Run axe-core too. Test keyboard use separately.
8. If the component is used in several places, has several versions or changes often, write a [parts record](references/parts-record.md) and compare it after each change.

## Neighbors

| Question | Skill |
|---|---|
| Which key moves focus, when it moves, where it goes after a part is removed; pointer, Escape, announcements | `ui-interaction-dev` |
| Heights, paddings, radii, type sizes | `ui-geometry` |
| Paint, layers, materials | `ui-materials` |
| Colors | `ui-colors` |
| The wording of a name, label or message | `ui-content` |
| The kit: ready components, manifests, recipes, targets | `ui-frameworks` |
| Coverage of a whole design system | `ui-design-system` |

A rule id such as `focus.one-stop` is a rule in `ui-interaction-dev`. This skill names it and does not repeat it.

## Sources

A claim about a specification or a framework links to its primary source. ARIA links go to WAI-ARIA 1.2 unless they say 1.3, HTML and DOM links to the living standards as read on 2026-12-24. "Measured" means also run on that day in Chromium 153, Firefox 155 and WebKit 26.6; it stands beside the source, not in its place. A rule without a link is a design rule of this skill.
