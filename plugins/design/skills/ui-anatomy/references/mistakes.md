# Seven mistakes, wrong and right

The kinds of mistake that ten projects reported. Each pair shows the smallest markup with the fault. Class names, styles and keys are left out.

1. [A pattern built halfway or twice](#1-a-pattern-built-halfway-or-twice)
2. [A relation or name that is missing or points nowhere](#2-a-relation-or-name-that-is-missing-or-points-nowhere)
3. [Children owned by two sides](#3-children-owned-by-two-sides)
4. [Focus lost or out of reach](#4-focus-lost-or-out-of-reach)
5. [Something interactive inside something interactive](#5-something-interactive-inside-something-interactive)
6. [A part whose allowed content nobody stated](#6-a-part-whose-allowed-content-nobody-stated)
7. [One rule or attribute with two writers](#7-one-rule-or-attribute-with-two-writers)

## 1. A pattern built halfway or twice

Wrong: the input points to an active option, but has no combobox role and does not name the list. The radios have a role, but no keys, and each is a tab stop.

```html
<label for="city">City</label>
<input id="city" aria-activedescendant="city-2">
<div role="listbox" id="cities" aria-label="Cities">
  <div role="option" id="city-1">Bergen</div>
  <div role="option" id="city-2">Oslo</div>
</div>

<div role="radiogroup" aria-label="Size">
  <span role="radio" aria-checked="true" tabindex="0">Small</span>
  <span role="radio" aria-checked="false" tabindex="0">Large</span>
</div>
```

Right: one combobox, on the element with focus, with its list and its state. Radios are native inputs with one `name`; [who then handles keys and tab stop](element.md#focus-and-tab-stops).

```html
<label for="city">City</label>
<input id="city" role="combobox" autocomplete="off" aria-autocomplete="list"
  aria-expanded="true" aria-controls="cities" aria-activedescendant="city-2">
<div role="listbox" id="cities" aria-label="Cities">
  <div role="option" id="city-1" aria-selected="false">Bergen</div>
  <div role="option" id="city-2" aria-selected="true">Oslo</div>
</div>

<fieldset>
  <legend>Size</legend>
  <label><input type="radio" name="size" value="s" checked> Small</label>
  <label><input type="radio" name="size" value="l"> Large</label>
</fieldset>
```

Wrong again. The wrapper and input both claim the same combobox.

```html
<div role="combobox" aria-expanded="false" aria-controls="cities">
  <input role="combobox" aria-label="City" aria-expanded="false" aria-controls="cities">
</div>
<ul id="cities" role="listbox" aria-label="Cities" hidden></ul>
```

Right. Only the input takes focus and owns the combobox state.

```html
<div>
  <input role="combobox" aria-label="City" aria-expanded="false" aria-controls="cities">
</div>
<ul id="cities" role="listbox" aria-label="Cities" hidden></ul>
```

Rules: [which element](element.md#which-element), [relations](element.md#relations).

## 2. A relation or name that is missing or points nowhere

Wrong: `for` points to an element that cannot be labelled, so the input has no name and a click on the label does nothing. The menu has no name.

```html
<label for="quantity">Quantity</label>
<x-stepper id="quantity"><input data-part="input" inputmode="numeric"></x-stepper>

<button id="more" aria-haspopup="menu" aria-expanded="true">More</button>
<div role="menu">
  <div role="menuitem" tabindex="-1">Copy</div>
</div>
```

Right: `for` points to the input itself, and the menu takes its name from its button.

```html
<label for="quantity">Quantity</label>
<x-stepper><input id="quantity" data-part="input" inputmode="numeric"></x-stepper>

<button id="more" aria-haspopup="menu" aria-expanded="true" aria-controls="more-menu">More</button>
<div role="menu" id="more-menu" aria-labelledby="more">
  <div role="menuitem" tabindex="-1">Copy</div>
</div>
```

Rules: [what each element carries](element.md#what-each-element-carries).

## 3. Children owned by two sides

Wrong: the page swaps the options by replacing everything in the root. The trigger, which the component needs, goes with them.

```html
<x-picker id="fruit">
  <button data-part="trigger">Fruit</button>
  <div role="option">Apple</div>
</x-picker>
<script>
  document.querySelector('#fruit').innerHTML = '<div role="option">Pear</div>';
</script>
```

Right: the options have a container. The page replaces what is in it and nothing else.

```html
<x-picker id="fruit">
  <button data-part="trigger">Fruit</button>
  <div data-part="options" role="listbox" aria-label="Fruit">
    <div role="option">Apple</div>
  </div>
</x-picker>
<script>
  document.querySelector('#fruit [data-part="options"]').innerHTML = '<div role="option">Pear</div>';
</script>
```

Rules: [parts](ownership.md#parts), [children](ownership.md#children), with the nested copy.

## 4. Focus lost or out of reach

Wrong: the toolbar should not be a tab stop itself, so its shadow host got `tabindex="-1"`. Now Tab skips the field inside it. The status is updated by replacing the whole row, and the focused field with it.

```html
<x-toolbar tabindex="-1">
  <template shadowrootmode="open"><slot></slot></template>
  <input id="search" aria-label="Search">
</x-toolbar>

<div id="row"><input id="note" aria-label="Note"> <span>Draft</span></div>
<script>
  function save() {
    document.querySelector('#row').innerHTML = '<input id="note" aria-label="Note"> <span>Saved</span>';
  }
</script>
```

Right: the shadow host has no `tabindex`, and only the text that changed is written.

```html
<x-toolbar>
  <template shadowrootmode="open"><slot></slot></template>
  <input id="search" aria-label="Search">
</x-toolbar>

<div id="row"><input id="note" aria-label="Note"> <span>Draft</span></div>
<script>
  function save() {
    document.querySelector('#row span').textContent = 'Saved';
  }
</script>
```

Rules: [focus in shadow DOM](shadow-dom.md#focus), [identity across a redraw](ownership.md#identity-across-a-redraw).

## 5. Something interactive inside something interactive

Wrong: a button inside an option. The option may not contain it, and "Delete" becomes part of the option's name.

```html
<div role="listbox" aria-label="Files" tabindex="0">
  <div role="option" aria-selected="false">Notes.txt <button tabindex="-1">Delete</button></div>
</div>
```

Right: the row is a list item, and its two actions stand side by side.

```html
<ul aria-label="Files">
  <li>
    <button>Notes.txt</button>
    <button aria-label="Delete Notes.txt">Delete</button>
  </li>
</ul>
```

Rules: [what a part may contain](element.md#what-a-part-may-contain), [name from content](element.md#what-each-element-carries).

## 6. A part whose allowed content nobody stated

Wrong: the description is a `p`, and a page puts a list in it. The parser closes the `p` first, so the list ends up outside the part.

```html
<x-notice>
  <p data-part="description">Before you leave: <ul><li>Save</li><li>Sign out</li></ul></p>
</x-notice>
```

Right: a part for free content is a `div`, and its documentation says "flow content".

```html
<x-notice>
  <div data-part="description">Before you leave: <ul><li>Save</li><li>Sign out</li></ul></div>
</x-notice>
```

Rules: [what a part may contain](element.md#what-a-part-may-contain), [server rendering](frameworks.md#server-rendering).

## 7. One rule or attribute with two writers

Wrong: the page describes the input with a hint. The component writes the whole attribute for its error and removes it afterwards, and the hint is gone.

```html
<p id="hint">At least 12 characters</p>
<input id="password" type="password" aria-label="Password" aria-describedby="hint">
<p id="password-error" hidden>Too short</p>
<script>
  function showError(input, invalid) {
    if (invalid) input.setAttribute('aria-describedby', 'password-error');
    else input.removeAttribute('aria-describedby');
  }
</script>
```

Right: the component adds and removes its own id and leaves the others.

```html
<p id="hint">At least 12 characters</p>
<input id="password" type="password" aria-label="Password" aria-describedby="hint">
<p id="password-error" hidden>Too short</p>
<script>
  function showError(input, invalid) {
    const ids = new Set((input.getAttribute('aria-describedby') ?? '').split(/\s+/).filter(Boolean));
    if (invalid) ids.add('password-error');
    else ids.delete('password-error');
    if (ids.size) input.setAttribute('aria-describedby', [...ids].join(' '));
    else input.removeAttribute('aria-describedby');
  }
</script>
```

The same fault without an attribute: a rule such as "at most 5 files" written once in the page and once in the component. Keep one copy and read it from there.

Rules: [attributes](ownership.md#attributes), [state](ownership.md#state).
