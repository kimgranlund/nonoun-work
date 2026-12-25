# Ownership: parts, attributes, children, state

Contents: [Parts](#parts) · [Attributes](#attributes) · [Children](#children) · [Identity across a redraw](#identity-across-a-redraw) · [State](#state)

One fact has one writer. When two sides must write in the same place, the place is divided so that each knows what is its own.

## Parts

| Owner | Creates | May change it | The others |
|---|---|---|---|
| Page | The markup inside the root: labels, options, an input | Text, attributes, order, removal | The component reads it and adds managed attributes. It does not move, wrap or remove it |
| Framework | The elements it renders, on behalf of the page | On every render | Scripts outside add no children between its children |
| Component | Parts it makes itself: a marker, a status line, a hidden input | At any time | The page does not address them |

Light DOM is the hard case: all three write into one list of children. Shadow DOM separates them, because the component's parts sit in [a tree of their own](https://dom.spec.whatwg.org/#concept-shadow-tree). In light DOM:

- Mark each part with `data-part`, whoever wrote it. The component uses the part the page wrote and creates one only when it is missing.
- The component puts its own parts at the start or the end of the root, never between the page's children.
- Give changing content a container of its own. The page or framework then replaces the children of the container and not those of the root.
- Never clear the root with `innerHTML` or `replaceChildren`, from either side.

## Attributes

| Attribute | Owner | The component |
|---|---|---|
| `aria-label`, `aria-labelledby`, `id`, `class`, `style` | Page | Leaves them. It writes a name only when there is none |
| `role`, `tabindex` on the root | Page if written, else component | Fills them in when missing. A roving `tabindex` on items is managed |
| `aria-controls`, `aria-haspopup` | Page if written, else component | Fills them in when missing and updates only the value it wrote |
| `aria-expanded`, `aria-selected`, `aria-checked`, `aria-activedescendant`, `aria-invalid` | Component | Overwrites always, also a value in the markup: it is stale from the first change |
| `aria-describedby`, `class` tokens | Both | Adds and removes only its own ids or tokens, keeps the rest |
| `open`, `checked`, `value`, `disabled` on the root | Page sets, component updates by its contract | One source: [State](#state) |

On a native control the native attribute is the state. `aria-checked` on a checkbox input [is ignored](https://www.w3.org/TR/html-aria/#example-the-implicit-checked-state-takes-precedent-over-the-explicit-aria-attribute), so do not write it there.

**Both write the same attribute.** "We set this once" is not enough: the page may have changed it since. Remember the value that was written, and touch the attribute only while it still holds that value.

```html
<button id="own" aria-controls="author-panel">Filter</button>
<button id="free">Sort</button>
<script>
  const written = new WeakMap(); // element -> { attribute: value the component wrote }

  function fill(element, name, value) {
    const mine = written.get(element) ?? {};
    const now = element.getAttribute(name);
    if (now !== null && now !== mine[name]) return; // the page wrote it
    if (value === null) element.removeAttribute(name);
    else element.setAttribute(name, value);
    written.set(element, { ...mine, [name]: value });
  }

  fill(document.querySelector('#own'), 'aria-controls', 'panel-1');  // stays author-panel
  fill(document.querySelector('#free'), 'aria-controls', 'panel-1'); // set
  fill(document.querySelector('#free'), 'aria-controls', 'panel-2'); // updated
</script>
```

For an attribute that holds a list, remember ids instead of the whole value: [mistake 7](mistakes.md#7-one-rule-or-attribute-with-two-writers).

## Children

| Case | Rule |
|---|---|
| **They arrive late** | When the parser creates a defined custom element, `connectedCallback` runs [before its children exist](https://html.spec.whatwg.org/multipage/parsing.html#creating-and-inserting-nodes) (measured: 0 children). Look parts up when they are needed, and watch the root with a [`MutationObserver`](https://dom.spec.whatwg.org/#interface-mutationobserver), or [`slotchange`](https://dom.spec.whatwg.org/#signal-a-slot-change) in shadow DOM |
| **They are replaced** | Keep no reference to a part between updates. After a change, write managed attributes and relations again |
| **They are wrapped** | A framework or an author may put a `div` around options. Search descendants, not `children`, and stop at a nested root. A plain `div` between a `listbox` and its options does no harm, since [any descendant counts as owned](https://www.w3.org/TR/wai-aria-1.2/#dfn-owned-element); an element with a role of its own there, such as `li`, takes `role="none"` |
| **The element moves** | `connectedCallback` [can run more than once](https://html.spec.whatwg.org/multipage/custom-elements.html#custom-element-conformance). It must not create a second copy of a part |
| **The component sits in its own kind** | A part belongs to the nearest root of that kind. Check it on every lookup and every event |

```html
<x-disclosure id="outer">
  <div>
    <x-disclosure id="inner"><button data-part="trigger" id="inner-trigger">Inner</button></x-disclosure>
  </div>
  <button data-part="trigger" id="outer-trigger">Outer</button>
</x-disclosure>
<script>
  function parts(root, name) {
    return [...root.querySelectorAll(`[data-part="${name}"]`)]
      .filter((part) => part.parentElement.closest(root.localName) === root);
  }
  // root.querySelector('[data-part="trigger"]') would return the inner trigger here
  window.found = parts(document.querySelector('#outer'), 'trigger').map((part) => part.id);
</script>
```

An event that bubbles [goes through the ancestors of its target](https://dom.spec.whatwg.org/#interface-event), so one from the inner component also reaches the outer one. Before acting, compare `event.target.closest(root.localName)` with the root.

## Identity across a redraw

An element that is replaced by an equal one is a different element. Do not count on anything the old one held. When the focused element leaves the page, [focus falls back to the document](https://html.spec.whatwg.org/multipage/webappapis.html#event-loop-processing-model).

These stay the same element:

- the focused element and every ancestor up to the part that is redrawn;
- a text field with a draft in it;
- the root of an open popup, and the control that opened it;
- a scroll container;
- an element that something refers to by element reference and not by id.

So:

- Give each row a key from its data, never its position, and update the row in place.
- Change text and attributes. Do not assign `innerHTML` or `outerHTML` over a part that can hold focus.
- Moving a node by removing and inserting it also loses focus. [`moveBefore`](https://dom.spec.whatwg.org/#dom-parentnode-movebefore) keeps its state. Test for it first.
- If a replacement cannot be avoided, where focus goes next is behavior: `focus.after-drop`, `focus.virtual-keep-focused`, `mode.focus-return`.

## State

- Each state has one source. Everything else is written from it: ARIA, `data-*`, the hidden input, text. Never read ARIA back to find out the state.
- Choose the source once per state: the native control where there is one, else the author attribute or the property behind it, else the page (a controlled component).
- When the page holds the value, the component asks for a change and shows what comes back. It does not keep a copy that can differ.
- **Draft and accepted value are two states**, not one with a flag. The text in a combobox, a half-typed date and a color during a drag are drafts. The value the form submits is the accepted one. Say when a draft is accepted and what cancel restores: `overlay.draft-cancel`, `overlay.escape-unsent-edit`, `form.reset`.
- Active and selected are two states as well. `aria-activedescendant` [identifies the active element](https://www.w3.org/TR/wai-aria-1.2/#aria-activedescendant), `aria-selected` [the selected state](https://www.w3.org/TR/wai-aria-1.2/#aria-selected).
- A state that can be computed (count, empty, invalid) is computed, not stored.
