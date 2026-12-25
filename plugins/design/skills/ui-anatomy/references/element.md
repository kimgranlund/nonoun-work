# Elements: which one, and what it carries

Contents: [Which element](#which-element) · [What each element carries](#what-each-element-carries) · [Relations](#relations) · [Focus and tab stops](#focus-and-tab-stops) · [What a part may contain](#what-a-part-may-contain)

## Which element

Take the first row that fits.

| Case | Use |
|---|---|
| A native element has the behavior and can be styled as needed | The native element. [ARIA supplements native semantics and does not replace them](https://www.w3.org/TR/wai-aria-1.2/#introduction) |
| Native behavior fits, but the look needs more elements around it | The native control inside a root. The control keeps focus, name and value |
| No native element has the pattern (tree, menu, grid with cell focus) | An element with a role, and every part, state and key of that pattern. [A role is a promise](https://www.w3.org/WAI/ARIA/apg/practices/read-me-first/#no_aria_better_bad_aria): it brings no keyboard behavior |
| The same structure with behavior is used in many places without one shared framework | A custom element, built from one of the rows above |

- A new element is never the reason to give up a native control. `<x-field><input></x-field>` keeps the input.
- Do not change the role of a native element where [ARIA in HTML](https://www.w3.org/TR/html-aria/#docconformance) allows none. A `textarea`, for example, [may only be a textbox](https://www.w3.org/TR/html-aria/#el-textarea), so it cannot become a combobox by role.
- Take a pattern whole or not at all. A `radiogroup` without its keys, or a `listbox` that nothing points to, is worse than plain buttons.
- One widget has one element per composite role. If a wrapper and its input both say `combobox`, remove the wrapper's.

## What each element carries

Four jobs, and usually one element for all four: the one that takes focus.

| Job | Belongs on | Why |
|---|---|---|
| Role and its states | The element that holds focus, or the container of a group | A native input [has its role already](https://www.w3.org/TR/html-aria/#docconformance). The same role on a wrapper describes the control twice |
| Name | The element with the role | [Listbox](https://www.w3.org/TR/wai-aria-1.2/#listbox), [combobox](https://www.w3.org/TR/wai-aria-1.2/#combobox), [radiogroup](https://www.w3.org/TR/wai-aria-1.2/#radiogroup), [grid](https://www.w3.org/TR/wai-aria-1.2/#grid), [tree](https://www.w3.org/TR/wai-aria-1.2/#tree), [slider](https://www.w3.org/TR/wai-aria-1.2/#slider) and [dialog](https://www.w3.org/TR/wai-aria-1.2/#dialog) require one. For a menu it is [recommended](https://www.w3.org/WAI/ARIA/apg/practices/names-and-descriptions/#accessiblenameguidancebyrole): point to the button that opens it |
| Label target (`for`) | A labelable element | [Only button, input (not hidden), meter, output, progress, select, textarea and form-associated custom elements](https://html.spec.whatwg.org/multipage/forms.html#category-label) can be labelled by `label` |
| Form value | One element with a `name` | A native control, or a [form-associated custom element](https://html.spec.whatwg.org/multipage/custom-elements.html#custom-elements-face-example) through `setFormValue`. Never both, or the value is sent twice |

- A `div` with a role cannot be the target of `for`. Give the label an id and use `aria-labelledby`. A click on the label then does nothing by itself, because only [a labeled control](https://html.spec.whatwg.org/multipage/forms.html#labeled-control) gets it.
- When a root wraps a native input, `for` points to the input, not to the root.
- A `label` that wraps its control names [the first labelable descendant](https://html.spec.whatwg.org/multipage/forms.html#labeled-control). A button placed before the input inside the label takes the name and the click.
- A role whose name [comes from its content](https://www.w3.org/TR/accname-1.2/#comp_name_from_content) takes in its descendants. A "Delete" button inside an option becomes part of the option's name.
- Resetting a form and pointing at an invalid field are behavior: `form.reset`, `form.visible-control`.

## Relations

| Relation | From | To |
|---|---|---|
| `for` | `label` | The labelable control |
| `aria-labelledby`, `aria-describedby` | The element with the role | The elements that hold the text |
| `aria-controls` | The control that opens or changes something | That element. A [combobox](https://www.w3.org/WAI/ARIA/apg/patterns/combobox/#roles_states_properties) points to its popup and needs it only while the popup shows |
| `aria-activedescendant` | The element with DOM focus | The active item. The item must be [a descendant, owned by `aria-owns`, or inside the element that a combobox or textbox names in `aria-controls`](https://www.w3.org/TR/wai-aria-1.2/#aria-activedescendant) |
| `aria-owns` | A parent | Children the DOM places elsewhere. [An element has one owner at most, and it is not used where the DOM already shows the relation](https://www.w3.org/TR/wai-aria-1.2/#aria-owns) |

- An id is resolved [in the tree of the element that refers to it](https://html.spec.whatwg.org/multipage/common-dom-interfaces.html#attr-associated-element). It does not reach into or out of a shadow tree: [shadow-dom.md](shadow-dom.md#relations).
- An id is [unique in its tree](https://html.spec.whatwg.org/multipage/dom.html#the-id-attribute). A component that creates ids makes one per instance, and uses the author's id when the part already has one.
- When a part is removed or replaced, the relation is written again or removed. A reference to an id that is gone [finds no element](https://html.spec.whatwg.org/multipage/common-dom-interfaces.html#attr-associated-element), and nothing reports it.
- A required parent or child is a relation too. An `option` [must be in or owned by a `listbox`, or a `group` within one](https://www.w3.org/TR/wai-aria-1.2/#option). A `menuitem` [belongs to a `menu` or `menubar`, also through a `group`](https://www.w3.org/TR/wai-aria-1.2/#menuitem).

## Focus and tab stops

Decide which element holds DOM focus. Which key moves it, and when, belongs to `ui-interaction-dev`.

| Structure | DOM focus is on | Tab stops |
|---|---|---|
| Single control | The control, not its wrapper | 1 |
| Group with moving focus (tabs, toolbar, tree, menu) | The active item: `tabindex="0"`, all others `-1` | 1 |
| Group with a fixed focus (combobox, some listboxes) | The input or container, with `aria-activedescendant` | 1, and the items have no `tabindex="0"` |
| Native radios with one `name` | The checked radio, as in the [radio group pattern](https://www.w3.org/WAI/ARIA/apg/patterns/radio/#keyboard_interaction) | 1. [Chromium's code](https://raw.githubusercontent.com/chromium/chromium/153.0.8010.12/third_party/blink/renderer/core/html/forms/radio_input_type.cc) does this for one [radio button group](https://html.spec.whatwg.org/multipage/input.html#radio-button-group), arrow keys included |
| Plain list of rows with buttons | Each button | One per button. This is right when it has no composite role |

- A composite is [one stop in the tab sequence](https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/#kbd_generalnav): `focus.one-stop`, `focus.cursor`.
- A container that is scripted to pass focus on must not be a stop itself.
- When the item that holds the stop goes away, another takes it: `focus.roving-fold`, `focus.after-move-out`.
- `tabindex="-1"` on an ordinary wrapper leaves its children in the Tab order. On a shadow host it removes all of them: [shadow-dom.md](shadow-dom.md#focus).

## What a part may contain

State it for every part the page can fill. Three limits come from the platform.

| Limit | Effect |
|---|---|
| Content model of the element | A `p` holds only [phrasing content](https://html.spec.whatwg.org/multipage/grouping-content.html#the-p-element). The parser [closes it](https://html.spec.whatwg.org/multipage/parsing.html#parsing-main-inbody) when a `div`, `ul`, `p` or heading starts, so the block lands outside. After server rendering the page no longer matches the source: [frameworks.md](frameworks.md#server-rendering) |
| Interactive content | A `button` allows [no interactive descendant and none with `tabindex`](https://html.spec.whatwg.org/multipage/form-elements.html#the-button-element). [ARIA in HTML](https://www.w3.org/TR/html-aria/#allowed-descendants-of-aria-roles) sets the same limit for elements with an interactive role such as `button` or `option` |
| Presentational children | Inside `button`, `checkbox`, `img`, `menuitemcheckbox`, `menuitemradio`, `meter`, `option`, `progressbar`, `radio`, `scrollbar`, `separator`, `slider`, `switch` and `tab`, [browsers should not expose the descendants](https://www.w3.org/TR/wai-aria-1.2/#childrenArePresentational). A heading or link in a tab is lost |

- A part for free text from the page is a `div`, unless its content is limited to phrasing.
- A row with its own actions is a list item with buttons, or a grid row. If an existing listbox must keep a pointer control in an option, `focus.option-controls` says what that needs. It stays outside the ARIA in HTML limit above.
