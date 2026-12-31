# ui-button

> A button. The element is the control; its children are the label and any icons, in the order written.

Affine 0.55.0 · Actions · Stable

- Catalog entry: https://cdn.jsdelivr.net/npm/@affine-ui/catalog@0.55.0/entries/ui-button.json
- Manifest: https://github.com/kimgranlund/affine-ui/blob/main/kit/components/button/button.manifest.ts

<a id="example"></a>

## Example

```html
<ui-button variant="primary">Send invite</ui-button>
```

**Variant**

| Value | Use it for |
|---|---|
| `default` | Any action that is not the main one, beside a primary or alone: the over-1 ground, an edge border and ink text. |
| `primary` (default) | The one main action of a form, card or dialog; at most one per group: the accent ground and border. |
| `quiet` | A secondary action that does not draw the eye, or an icon-only tool: no ground and no border. |
| `text` | A trigger or action that reads as text in a row of text, such as a model picker or "Sort by": the label and its icons with no ground, border, radius or end padding, still one control tall; muted at rest, ink under the pointer and while held. Not for navigation: a native a belongs there. Icon-only it is the bare icon in its square, with no ground. |

**Size**

| Value | Use it for |
|---|---|
| `md` (default) | A button on its own, in a row of controls or a form: one control tall. |
| `sm` | Inside another control or a dense toolbar: a nested control, one slot tall. |

**Icon**

| Value | Use it for |
|---|---|
| `none` (default) | None |
| `start` | A `ui-icon` before the label. |
| `end` | A `ui-icon` after the label. |
| `both` | Both ends |
| `only` | Put an `aria-label` on the button. |

**State**

| Value | Use it for |
|---|---|
| `default` (default) | Default |
| `pressed` | A toggle that is on: `aria-pressed="true"`. |
| `disabled` | Takes no press. |

Variant: default

```html
<ui-button>Export</ui-button>
```

Variant: quiet

```html
<ui-button variant="quiet">Cancel</ui-button>
```

Variant: text

```html
<ui-button variant="text">Sort by</ui-button>
```

Size: sm

```html
<ui-button variant="primary" size="sm">Send invite</ui-button>
```

Icon: At the start

```html
<ui-button variant="primary">
  <ui-icon name="plus"></ui-icon>
  Send invite
</ui-button>
```

Icon: At the end

```html
<ui-button variant="primary">
  Send invite
  <ui-icon name="caret-down"></ui-icon>
</ui-button>
```

Icon: Both ends

```html
<ui-button variant="primary">
  <ui-icon name="plus"></ui-icon>
  Send invite
  <ui-icon name="caret-down" size="sm"></ui-icon>
</ui-button>
```

Icon: Icon only

```html
<ui-button variant="primary" aria-label="Send invite">
  <ui-icon name="plus"></ui-icon>
</ui-button>
```

State: Pressed

```html
<ui-button variant="primary" aria-pressed="true">Send invite</ui-button>
```

State: Disabled

```html
<ui-button variant="primary" disabled>Send invite</ui-button>
```

**Other ways to write it**

React. React 19 or later. Import `@affine-ui/kit/components/button/button.define.js` once.

```jsx
<ui-button onClick={run}>Export</ui-button>
```

Vue. Tell Vue’s compiler that `ui-` tags are custom elements.

```html
<ui-button @click="run">Export</ui-button>
```

Svelte. Svelte 5. Import `button.define.js` once.

```svelte
<ui-button onclick={run}>Export</ui-button>
```

JSX. The kit’s own JSX: set `jsxImportSource` to `@affine-ui/kit`.

```jsx
<ui-button on:click={run}>Export</ui-button>
```

A2UI. Two nodes of a surface, which `@affine-ui/kit/core/a2ui.js` turns into this markup. Not every variant has this form: A2UI has no form for this one: it has no text variant, size, state, or icon beside a label.

```json
[
  {
    "id": "action",
    "component": "Button",
    "child": "label"
  },
  {
    "id": "label",
    "component": "Text",
    "text": "Export"
  }
]
```

**Load it from the CDN**

HTML:

```html
<script type="importmap">{ "imports": { "@affine-ui/kit/": "https://cdn.jsdelivr.net/npm/@affine-ui/kit@0.55.0/" } }</script>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@affine-ui/tokens@0.55.0/reset.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@affine-ui/tokens@0.55.0/geometry.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@affine-ui/tokens@0.55.0/color.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@affine-ui/kit@0.55.0/components/button/button.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@affine-ui/kit@0.55.0/components/icon/icon.css">
<script type="module">
  import '@affine-ui/kit/components/icon/icon.define.js';
  import '@affine-ui/kit/components/button/button.define.js';
</script>
```

<a id="variants"></a>

## Variants

Press a button to load it into the example, with its code.

<a id="materials"></a>

## Materials

`data-material` on a region changes how everything in it is drawn. No button changes its markup.

**Flat.**

```html
<div data-material="flat">
  <ui-button variant="primary">Send invite</ui-button>
  <ui-button>Export</ui-button>
</div>
```

**Outline.**

```html
<div data-material="outline">
  <ui-button variant="primary">Send invite</ui-button>
  <ui-button>Export</ui-button>
</div>
```

**Physical.**

```html
<div data-material="physical">
  <ui-button variant="primary">Send invite</ui-button>
  <ui-button>Export</ui-button>
</div>
```

**Frosted glass.**

```html
<div data-material="frosted-glass">
  <ui-button variant="primary">Send invite</ui-button>
  <ui-button>Export</ui-button>
</div>
```

**Liquid glass.**

```html
<div data-material="liquid-glass">
  <ui-button variant="primary">Send invite</ui-button>
  <ui-button>Export</ui-button>
</div>
```

<a id="geometry"></a>

## Geometry

Every length but the border follows the font size, F, and nearly all are a straight line in it. Nothing is rounded.

| Length | How it is made | Token | md, 14px | md, 16px | md with icons, 14px | md with icons, 16px | sm, 14px | sm, 16px | sm with icons, 14px | sm with icons, 16px |
|---|---|---|---|---|---|---|---|---|---|---|
| Height | md 4F − 26, sm 2F − 8 | `--control-height` | 30 | 38 | 30 | 38 | 20 | 24 | 20 | 24 |
| Corner | md F − 6, sm F − 9 | `--radius-control` | 8 | 10 | 8 | 10 | 5 | 7 | 5 | 7 |
| Icon cell | The height less two borders | `--button-cell-width` |  |  | 28 | 36 |  |  | 18 | 22 |
| Icon | md 1.5F − 4; in sm, always the label’s size | `--control-icon-md` |  |  | 17 | 20 |  |  | 12 | 14 |
| Empty end | Two margins less a border; in sm, half the height when that is less | `--button-end-width` | 9 | 13 |  |  | 9 | 11 |  |  |
| Label text | md F, sm F − 2 | `--F` | 14 | 16 | 14 | 16 | 12 | 14 | 12 | 14 |
| Border | Fixed | `--control-border` | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |

Values are px, worked out from the kit’s own formulas.

<a id="use"></a>

## Use

- Use: An action on this page: submit, reset, open, toggle, delete.
- Avoid: Activating it takes the person somewhere: another page, a section, a file. Use a native `<a href>`. It has the button role, and activation does nothing but fire click and, by its type, submit or reset its form: it goes nowhere and is not announced as a link.

**An icon button with no name.**

Don’t:

```html
<ui-button><ui-icon name="trash"></ui-icon></ui-button>
```

Do:

```html
<ui-button aria-label="Delete"><ui-icon name="trash"></ui-icon></ui-button>
```

<a id="settings"></a>

## Settings

- **name** (string): The key the value is submitted under.
- **value** (string): Submitted with the name when this button submits the form.
- **disabled** (boolean): The property stays false when a fieldset above is disabled: read isDisabled, which is true in both cases.
- **variant** (default · primary · quiet · text; Default default): `default` Any action that is not the main one, beside a primary or alone: the over-1 ground, an edge border and ink text. `primary` The one main action of a form, card or dialog; at most one per group: the accent ground and border. `quiet` A secondary action that does not draw the eye, or an icon-only tool: no ground and no border. `text` A trigger or action that reads as text in a row of text, such as a model picker or "Sort by": the label and its icons with no ground, border, radius or end padding, still one control tall; muted at rest, ink under the pointer and while held. Not for navigation: a native a belongs there. Icon-only it is the bare icon in its square, with no ground.
- **type** (button · submit · reset; Default button): What activation does to the form. `button` An action a script handles (open, toggle, delete): activation fires click and does nothing to the form. `submit` The action that sends a form: activation submits its form, the one it sits inside or the one its form attribute names, as a native submit button does: an invalid form is not submitted. event.submitter is the hidden native submit part, which carries this button's name and value. The first submit button in a form is the one Enter in a field clicks. `reset` Putting a form back to its starting values: activation resets its form: the one it sits inside, or the one its form attribute names.
- **size** (md · sm; Default md): sm is a nested control, one slot tall, for the inside of an input; its ends are cells of that height. `md` A button on its own, in a row of controls or a form: one control tall. `sm` Inside another control or a dense toolbar: a nested control, one slot tall.

<a id="states"></a>

## States and events

- **click** (Event): On activation by pointer, Enter or Space. A disabled button fires none.
- **disabled** (State): Takes no activation and fires no click; it is dimmed, and draws no hover or press ground. Set by the disabled attribute, or a disabled fieldset above.
- **icon-start** (State): The first child in its row (text that is not white space, a non-breaking space counting as text, or an element neither hidden nor placed out of flow) is a ui-icon: that end is a cell, square at its own height (H at md, one slot at sm), holding the first ui-icon. Set by a ui-icon written before the label, or alone.
- **icon-end** (State): The last child in its row, the submit part aside, is a ui-icon: that end is a cell, square at its own height (H at md, one slot at sm), holding the last ui-icon. With icon-start and one ui-icon, that icon is one square, H less two borders, centred. Set by a ui-icon written after the label, or alone.
- **icon-only** (State): The row is exactly one ui-icon and nothing else: a second ui-icon that is hidden (an attribute, a style, a class, an ancestor's rule) or out of flow does not count, and no selector can see that, so the class says it. That icon is one square, H less two borders (one slot less two at sm), centred, with no end padding. A block that rounds an icon-only button reads this state. Set by one ui-icon alone, or beside a second one a rule hides.

<a id="keyboard"></a>

## Keyboard and accessibility

- **Keys**: Enter and Space activate.
- **Role**: button (on the element)
- **Name**: Its text, or aria-label on the element. aria-pressed, aria-expanded and aria-haspopup go on the element too.

<a id="parts"></a>

## Parts

- **children** (Written by the page): The label text, and ui-icon elements before or after it. An icon and no text makes an icon button: give it aria-label.
- **submit** (Written by the element): While type is submit: a hidden native submit button, so the form has a default button for Enter and a real submitter. It carries the element's form attribute and follows it, so a button outside its form submits it.

<a id="related"></a>

## Related

- [ui-toggle-group](https://kimgranlund.github.io/affine-ui/#/components/toggle-group): One choice, or several on and off, among a few that act at once, and nothing else.
- [ui-toolbar](https://kimgranlund.github.io/affine-ui/#/components/toolbar): Three or more commands or settings for one thing, such as an editor's formatting or a table's actions.
- [ui-join](https://kimgranlund.github.io/affine-ui/#/components/join): One control in parts: an input and the button that sends it, a quantity and its unit.
- [ui-menu](https://kimgranlund.github.io/affine-ui/#/components/menu): It runs an action or changes a setting, and no value of a form is kept.
- [ui-select](https://kimgranlund.github.io/affine-ui/#/components/select): It sets one value of a form, and the box then shows the chosen option.
- [ui-popover](https://kimgranlund.github.io/affine-ui/#/components/popover): Works in place with content and controls opened from a button, without leaving the page.

<a id="properties"></a>

## Style properties

**Size and shape (10)**

- **--button-height**: `var(--control-height, 2.375em)`
- **--button-cell-width**: `calc(var(--control-end-cell-share, 1) * var(--_button-height) - 2 * var(--_button-border-width))` Size md: An end cell, `--control-end-cell-share` × H less two borders (by default H less two borders), a square inside the border: the width of an end that holds an icon, which the icon's box fills; one icon alone is the same square, centred. The text beside it starts at H − B; the glyph sits exactly on H / 2.
- **--button-end-width**: `calc(max(var(--control-end-empty-share, 0) * var(--_button-height), var(--control-text-edge, 0.875em)) - var(--_button-border-width))` Size md: an end that holds nothing: two margins less the border, on every corner (pill, rounded or square), so the label starts 2M from the outer edge, where a text control's text does. A theme widens it with `--control-end-empty-share`, a share of H, when that is more.
- **--button-min-width**: `var(--_button-height)` Size md: the least width, the height, so a label of one letter still makes a square and not a box narrower than it is tall. The variant text and one icon alone, already a square, have none.
- **--button-radius**: `var(--radius-control, 0.625em)` In a ui-join an md button takes every corner from --radius-start and --radius-end, so this has no effect at any corner there; a small button reads --button-sm-radius, which a join does not override.
- **--button-corner-shape**: `var(--radius-corner-style, round)` round or squircle; an engine without corner-shape draws round
- **--button-border-width**: `var(--control-border, 1px)`
- **--button-font-weight**: `500`
- **--button-line-height**: `1` The label text's own line height. At size md the line is the content box, H less two borders, held by the two ends as struts, so the text and a badge, a key, a spinner or an avatar in the label sit centred on H / 2 (a badge, a key or an avatar is moved half the line down and half its height up, which moves no other box).
- **--button-letter-spacing**: `var(--type-label-tracking, 0em)` The label's tracking, from --type-label-tracking in the type group (an uppercase label, say). The button sets it as letter-spacing and as the label's text-indent, since the spacing also follows the last letter: the letters stay centred between the ends. One icon alone has no label, so its indent is 0 and it stays the same square. Set this, not letter-spacing on the tag, which leaves the label off centre by one spacing.

**Small size (9)**

- **--button-sm-min-width**: `var(--small-nested-height, calc(24em / 14))` The least width of size sm.
- **--button-sm-font-size**: `var(--type-label, 0.875em)` The text size of size sm.
- **--button-sm-height**: `var(--small-nested-height, calc(24em / 14))` Size sm: its height and corner radius; its ends are cells of its height.
- **--button-sm-cell-width**: `calc(var(--control-end-cell-share, 1) * var(--_button-sm-height) - 2 * var(--_button-border-width))` Size sm: an end cell, `--control-end-cell-share` × its height less two borders (by default its height less two borders), a square inside the border, as --button-cell-width is at md.
- **--button-sm-end-width**: `calc(max(var(--control-end-empty-share, 0) * var(--_button-sm-height), min(0.5 * var(--_button-sm-height), var(--control-text-edge, 1em))) - var(--_button-border-width))` Size sm: an end that holds nothing: half its height, or the md button's two margins when that is less (under 14px text), less the border, so it is never wider than an md button's. `--control-end-empty-share`, a share of its own height, widens it when that is more.
- **--button-sm-radius**: `var(--radius-nested, calc(7em / 14))`
- **--button-sm-icon-glyph-size**: `var(--type-label, 1em)`
- **--button-sm-rim**: `linear-gradient(to bottom right, var(--materials-relief-lifted-lit) calc(50% - var(--materials-relief-lifted-blend) * min(calc(var(--_button-sm-radius) + var(--control-height, 2.375em) / 2 * (1 - sign(var(--_button-sm-radius)))), var(--_button-sm-height) / 2)), var(--materials-relief-lifted-shade) calc(50% + var(--materials-relief-lifted-blend) * min(calc(var(--_button-sm-radius) + var(--control-height, 2.375em) / 2 * (1 - sign(var(--_button-sm-radius)))), var(--_button-sm-height) / 2))) border-box border-area no-repeat,`
- **--button-sm-primary-rim**: `linear-gradient(to bottom right, var(--materials-relief-lifted-solid-lit) calc(50% - var(--materials-relief-lifted-blend) * min(calc(var(--_button-sm-radius) + var(--control-height, 2.375em) / 2 * (1 - sign(var(--_button-sm-radius)))), var(--_button-sm-height) / 2)), var(--materials-relief-lifted-solid-shade) calc(50% + var(--materials-relief-lifted-blend) * min(calc(var(--_button-sm-radius) + var(--control-height, 2.375em) / 2 * (1 - sign(var(--_button-sm-radius)))), var(--_button-sm-height) / 2))) border-box border-area no-repeat,`

**Primary (9)**

- **--button-primary-bg**: `var(--color-accent, cornflowerblue)` The variant primary: its ground, edge and text; the edge takes its ground, so a solid button has no visible border, or is its rim under a lit material. --button-bg restyles the default state only.
- **--button-primary-border-color**: `var(--materials-relief-lifted-solid-edge, var(--_button-primary-bg))`
- **--button-primary-fg**: `var(--color-on-accent, black)`
- **--button-primary-hover-bg**: `var(--color-accent-hover, cadetblue)` The primary variant under the pointer and while held: its ground and border, the accent's hover step; the scale names no pressed solid, so a press keeps it.
- **--button-primary-hover-border-color**: `var(--materials-relief-lifted-solid-edge, var(--_button-primary-hover-bg))`
- **--button-primary-press-bg**: `var(--color-accent-hover, cadetblue)`
- **--button-primary-press-border-color**: `var(--materials-relief-lifted-solid-edge, var(--_button-primary-press-bg))`
- **--button-primary-shadow**: `var(--materials-relief-lifted-solid-shadow, var(--_button-shadow))` The primary variant's: a solid part's under a lit material (the light inside its lit edges and the cast, with no glow), its own shadow under Flat.
- **--button-primary-rim**: `linear-gradient(to bottom right, var(--materials-relief-lifted-solid-lit) calc(50% - var(--materials-relief-lifted-blend) * min(var(--radius-start, calc(var(--_button-radius) + var(--control-height, 2.375em) / 2 * (1 - sign(var(--_button-radius))))), var(--radius-end, calc(var(--_button-radius) + var(--control-height, 2.375em) / 2 * (1 - sign(var(--_button-radius))))), var(--_button-height) / 2)), var(--materials-relief-lifted-solid-shade) calc(50% + var(--materials-relief-lifted-blend) * min(var(--radius-start, calc(var(--_button-radius) + var(--control-height, 2.375em) / 2 * (1 - sign(var(--_button-radius))))), var(--radius-end, calc(var(--_button-radius) + var(--control-height, 2.375em) / 2 * (1 - sign(var(--_button-radius))))), var(--_button-height) / 2))) border-box border-area no-repeat,`

**Quiet (7)**

- **--button-quiet-bg**: `transparent`
- **--button-quiet-border-color**: `transparent`
- **--button-quiet-pressed-bg**: `transparent` A quiet button while pressed: its ground, text and edge; it has no fill, so its edge shows it is on.
- **--button-quiet-pressed-fg**: `var(--color-ink, black)`
- **--button-quiet-pressed-border-color**: `var(--color-ink, black)`
- **--button-quiet-hover-bg**: `var(--color-hover, gainsboro)` The quiet variant under the pointer and while held.
- **--button-quiet-press-bg**: `var(--color-press, silver)`

**Text (7)**

- **--button-text-bg**: `transparent` The variant text: its ground, at rest, under the pointer, held and while pressed: none, and it never changes.
- **--button-text-border-color**: `transparent`
- **--button-text-border-width**: `0px` The variant text has no border: its box is its label and icons, so a text-only label starts on the box's start. Its lines and cells keep the lengths they have under a border, centred in the box.
- **--button-text-end-width**: `0px` An end of the variant text that holds nothing: no padding.
- **--button-text-radius**: `0px` The variant text has no corner; its focus ring follows the box.
- **--button-text-fg**: `var(--color-muted, dimgray)` The variant text at rest: muted, so that the turn to ink under the pointer and while held is the one feedback it has; the ground never changes. A page that wants it at ink at rest sets this.
- **--button-text-hover-fg**: `var(--color-ink, black)` The variant text under the pointer (where a pointer can hover), while held and while aria-pressed is true.

**Pressed (2)**

- **--button-pressed-bg**: `var(--color-tint, paleturquoise)` While aria-pressed is true: its ground and its edge, which takes the ground. A pressed primary keeps its text.
- **--button-pressed-border-color**: `var(--materials-relief-lifted-edge, var(--_button-pressed-bg))`

**Color, focus and effects (13)**

- **--button-border-color**: `var(--materials-relief-lifted-edge, var(--color-edge, lightgray))`
- **--button-up-bg**: `light-dark(color-mix(in oklab, var(--color-fill-up, var(--color-over-1, white)) var(--materials-relief-lifted-face), transparent), color-mix(in oklab, var(--color-fill-up, var(--color-over-1, white)) var(--materials-relief-lifted-face-dark), transparent))` Its ground under a lit material: the rung above what it sits on (the surface's --color-fill-up, held at the ladder's end), at the material's share; unset under Flat and Outline.
- **--button-bg**: `var(--_button-up-bg, var(--materials-relief-lifted-ground, var(--color-over-1, white)))`
- **--button-fg**: `var(--color-ink, black)`
- **--button-focus-ring**: `var(--color-focus-ring, 2px solid steelblue)`
- **--button-hover-bg**: `var(--color-hover, gainsboro)` The ground under the pointer, where a pointer can hover (`@media (hover: hover)`); not while disabled or aria-pressed.
- **--button-press-bg**: `var(--color-press, silver)` The ground while a pointer holds it (`:active`); not while disabled or aria-pressed.
- **--button-text-transform**: `var(--type-label-case, none)` The label's case, none or uppercase; set by a theme or a scope through --type-label-case.
- **--button-focus-offset**: `0px`
- **--button-disabled-opacity**: `var(--control-disabled-opacity, 0.45)` While disabled.
- **--button-shadow**: `var(--materials-relief-lifted-shadow, none)` Its shadow: the lifted relief's under a material (Physical and the glass materials draw one), none under Flat.
- **--button-filter**: `var(--materials-relief-lifted-filter, none)` Its backdrop filter: the lifted relief's under a glass material, none otherwise.
- **--button-rim**: `linear-gradient(to bottom right, var(--materials-relief-lifted-lit) calc(50% - var(--materials-relief-lifted-blend) * min(var(--radius-start, calc(var(--_button-radius) + var(--control-height, 2.375em) / 2 * (1 - sign(var(--_button-radius))))), var(--radius-end, calc(var(--_button-radius) + var(--control-height, 2.375em) / 2 * (1 - sign(var(--_button-radius))))), var(--_button-height) / 2)), var(--materials-relief-lifted-shade) calc(50% + var(--materials-relief-lifted-blend) * min(var(--radius-start, calc(var(--_button-radius) + var(--control-height, 2.375em) / 2 * (1 - sign(var(--_button-radius))))), var(--radius-end, calc(var(--_button-radius) + var(--control-height, 2.375em) / 2 * (1 - sign(var(--_button-radius))))), var(--_button-height) / 2))) border-box border-area no-repeat,` The rim, a background layer with its comma, over the ground: its whole border painted as one layer under a lit material, lit along the top and left and shaded along the bottom and right; none under Flat and Outline. The blend follows the smaller corner, so in a join (a square corner) the two meet without fading along the joint. Where an engine has no border-area, the border's own two tones. Then for the primary variant, for size sm and for both.
