# Light DOM and shadow DOM

Contents: [Choose](#choose) · [Role and name](#role-and-name) · [Relations](#relations) · [Focus](#focus) · [Children in a slot element](#children-in-a-slot-element)

## Choose

| | Light DOM | Shadow DOM |
|---|---|---|
| Parts the component creates | Beside the page's children, so ownership needs rules: [ownership.md](ownership.md#parts) | In [a tree of their own](https://dom.spec.whatwg.org/#concept-shadow-tree), out of the page's way |
| Ids and `label for` | Work across the component | Work only inside one tree |
| Role and states | As attributes on root or parts | As defaults on the shadow host through `ElementInternals` |
| Text field with a label and hint from the page | Simple: the page writes label, input and hint | Relations need element references or text passed in |

If the page must label or describe a native control inside, prefer light DOM.

## Role and name

- A component that writes `role` or `aria-*` on its own root competes with the page. `ElementInternals` avoids that: `internals.role` and `internals.aria*` are [defaults, and an attribute from the page overrides them](https://html.spec.whatwg.org/multipage/custom-elements.html#accessibility-semantics). It works for any autonomous custom element, with or without a shadow root.
- So a page can override a state by mistake. Tell authors to write a name, not states.
- These values are kept in [a map of the element's own](https://html.spec.whatwg.org/multipage/custom-elements.html#internal-content-attribute-map), not in the HTML (measured in three engines). A review of markup alone reports a missing role that is there. Look at the accessibility tree.
- The accessible name comes from the page: `aria-label`, `aria-labelledby`, or `label` when the element is [form-associated](https://html.spec.whatwg.org/multipage/forms.html#category-label).
- If a native control in the shadow tree holds focus, that control needs the role and the name. The shadow host then takes no role of its own, or the control is described twice.

```html
<x-volume tabindex="0" aria-label="Volume"></x-volume>
<script>
  customElements.define('x-volume', class extends HTMLElement {
    static formAssociated = true;
    #internals = this.attachInternals();
    #value = 0;
    constructor() {
      super();
      this.#internals.role = 'slider';
      this.#internals.ariaValueMin = '0';
      this.#internals.ariaValueMax = '100';
      this.value = 40;
    }
    get value() { return this.#value; }
    set value(next) {
      this.#value = next;
      this.#internals.ariaValueNow = String(next);
      this.#internals.setFormValue(String(next));
    }
  });
</script>
```

The example shows where role, name and value live. The source of the value is `#value`; ARIA and the form value are written from it ([State](ownership.md#state)). A finished slider also needs its keys.

## Relations

- An id does [not cross a shadow boundary](https://html.spec.whatwg.org/multipage/common-dom-interfaces.html#attr-associated-element), in either direction. A relation can be set as an element reference instead: `ariaLabelledByElements`, `ariaDescribedByElements`, `ariaControlsElements`, `ariaActiveDescendantElement` ([defined in WAI-ARIA 1.3](https://www.w3.org/TR/wai-aria-1.3/#ARIAMixin), a draft).
- The target must be [in the same tree as the referring element or in a tree that contains it](https://html.spec.whatwg.org/multipage/common-dom-interfaces.html#attr-associated-element). An element in the shadow tree can refer out to the page. The page cannot refer into the shadow tree: the property then reads back without the element (measured in three engines).
- A reference set on an element leaves [an empty attribute](https://html.spec.whatwg.org/multipage/common-dom-interfaces.html#explicitly-set-attr-element) in the HTML, such as `aria-controls=""`. Set through `ElementInternals` it leaves nothing, as above. Read the property, not the attribute.
- One side sets a relation, in one form: ids or references.
- Keep the combobox input and its list in the same tree. Then plain ids work.

## Focus

- `tabindex="-1"` on a shadow host takes everything in its shadow tree and all slotted children out of the Tab order. The specification [leaves out a scope owner with a negative `tabindex`](https://html.spec.whatwg.org/multipage/interaction.html#tabindex-ordered-focus-navigation-scope), and all three engines do so (measured). In light DOM the same attribute on a wrapper removes only the wrapper.
- So a toolbar in shadow DOM that wants no stop of its own has no `tabindex` at all.
- Use `delegatesFocus` when a control inside is the real one. The shadow host is then [not focusable itself](https://html.spec.whatwg.org/multipage/interaction.html#focusable-area), and focusing it [goes to the control](https://html.spec.whatwg.org/multipage/interaction.html#get-the-focusable-area).
- Which element has focus is asked in the tree the component sits in, and presses are resolved inside the component: `shadow.active-element`, `shadow.composed-target`.

## Children in a slot element

- Slotted children stay in the page's tree. Page styles, ids and queries reach them; `querySelector` in the shadow root does not. Read them with [`assignedElements()`](https://html.spec.whatwg.org/multipage/scripting.html#dom-slot-assignedelements).
- They still belong to the page. The component does not remove or replace them.
- Only [children of the shadow host](https://dom.spec.whatwg.org/#find-slotables) are slotted, that is, shown by a `slot` element. A wrapped option is slotted as its wrapper. `assignedElements()` returns the wrapper, so search inside it too.
- Hiding a slotted child and creating the element have their own rules: `shadow.slotted-hidden`, `shadow.create-element`.
