# Button

> Use a button to perform an action. Give the main action a solid fill and quieter actions a lighter one. Use a link to take someone to another page.

NOWIND 1.11.0 · Stable · since 0.6.0

- Contract: https://cdn.jsdelivr.net/npm/@nowind-ui/components@1.11.0/components/button.json
- Source: https://github.com/kimgranlund/nowind/blob/main/packages/components/components/button.json

<a id="example"></a>

## Example

```html
<button class="inline-flex items-center justify-center state border cursor-pointer h-8 rounded-sm font-medium px-4 border-transparent bg-neutral-12 fg-neutral-1 text-base" type="button"><span>Save changes</span></button>
```

**Tone**

| Value | Use it for |
|---|---|
| `primary` (default) | For the one main action (charcoal, off-white in dark) |
| `accent` | For that action in the brand colour |
| `secondary` | For the rest |
| `soft` | For a tinted one |
| `ghost` | In toolbars and rows |
| `danger` | For destructive actions |

**Size**

| Value | Use it for |
|---|---|
| `sm` | `h-7 rounded-3.5 font-medium` |
| `md` (default) | `h-8 rounded-sm font-medium` |
| `lg` | `h-9 rounded-4.5 font-medium` |

**Icon**

| Value | Use it for |
|---|---|
| `none` (default) | None |
| `large` | `p-1` in the icon's cell |
| `medium` | `p-1.5` in the icon's cell |
| `small` | `p-2` in the icon's cell |

**State**

| Value | Use it for |
|---|---|
| `default` (default) | Default |
| `pressed` | A toggle that is on: `aria-pressed="true"`. |
| `disabled` | The `disabled` attribute. |

Tone: accent

```html
<button class="inline-flex items-center justify-center state border cursor-pointer h-8 rounded-sm font-medium px-4 border-transparent bg-accent-1-9 fg-accent-1-contrast text-base" type="button"><span>Save changes</span></button>
```

Tone: secondary

```html
<button class="inline-flex items-center justify-center state border cursor-pointer h-8 rounded-sm font-medium px-4 border-transparent bg-neutral-a2 fg-neutral-12 text-base" type="button"><span>Save changes</span></button>
```

Tone: soft

```html
<button class="inline-flex items-center justify-center state border cursor-pointer h-8 rounded-sm font-medium px-4 border-transparent bg-accent-1-3 fg-accent-1-11 hover:fg-neutral-12 text-base" type="button"><span>Save changes</span></button>
```

Tone: ghost

```html
<button class="inline-flex items-center justify-center state border cursor-pointer h-8 rounded-sm font-medium px-4 border-transparent bg-transparent fg-neutral-12 text-base" type="button"><span>Save changes</span></button>
```

Tone: danger

```html
<button class="inline-flex items-center justify-center state border cursor-pointer h-8 rounded-sm font-medium px-4 border-transparent bg-danger-9 fg-danger-contrast text-base" type="button"><span>Delete</span></button>
```

Size: sm

```html
<button class="inline-flex items-center justify-center state border cursor-pointer h-7 rounded-3.5 font-medium px-3.5 border-transparent bg-neutral-12 fg-neutral-1 text-base" type="button"><span>Save changes</span></button>
```

Size: lg

```html
<button class="inline-flex items-center justify-center state border cursor-pointer h-9 rounded-4.5 font-medium px-4.5 border-transparent bg-neutral-12 fg-neutral-1 text-base" type="button"><span>Save changes</span></button>
```

Icon: Large

```html
<button class="inline-flex items-center justify-center state border cursor-pointer h-8 rounded-sm font-medium ps-0 pe-4 border-transparent bg-neutral-12 fg-neutral-1 text-base" type="button"><i class="icon ph ph-floppy-disk -ms-px size-8 p-1"></i><span>Save changes</span></button>
```

Icon: Medium

```html
<button class="inline-flex items-center justify-center state border cursor-pointer h-8 rounded-sm font-medium ps-0 pe-4 border-transparent bg-neutral-12 fg-neutral-1 text-base" type="button"><i class="icon ph ph-floppy-disk -ms-px size-8 p-1.5"></i><span>Save changes</span></button>
```

Icon: Small

```html
<button class="inline-flex items-center justify-center state border cursor-pointer h-8 rounded-sm font-medium ps-0 pe-4 border-transparent bg-neutral-12 fg-neutral-1 text-base" type="button"><i class="icon ph ph-floppy-disk -ms-px size-8 p-2"></i><span>Save changes</span></button>
```

State: Pressed

```html
<button class="inline-flex items-center justify-center state border cursor-pointer h-8 rounded-sm font-medium px-4 border-transparent bg-neutral-12 fg-neutral-1 text-base" type="button" aria-pressed="true"><span>Save changes</span></button>
```

State: Disabled

```html
<button class="inline-flex items-center justify-center state border cursor-pointer h-8 rounded-sm font-medium px-4 border-transparent bg-neutral-12 fg-neutral-1 text-base" type="button" disabled><span>Save changes</span></button>
```

**Other ways to write it**

Recipe. Also link `nowind.recipes.min.css`, after `nowind.min.css`.

```html
<button class="btn btn-primary btn-sm" type="button"><span>Save changes</span></button>
```

HTML. Takes the element’s own defaults. It looks the same at rest. Not every variant has this form: Plain HTML has no soft or ghost tone, no other size, no icon and no pressed state. Use Utility or Recipe.

```html
<button type="submit"><span>Save changes</span></button>
```

Props. `npm install @nowind-ui/components`. Experimental: pin the version.

```js
import { render } from "@nowind-ui/components/lib/render.mjs";
import button from "@nowind-ui/components/components/button.json" with { type: "json" };

const html = render(button, { label: "Save changes", tone: "primary", size: "sm" });
```

A2UI. One node of a surface, drawn by `@nowind-ui/a2ui`. Experimental: pin the version.

```json
{
  "id": "action",
  "component": "Button",
  "label": "Save changes",
  "tone": "primary",
  "size": "sm"
}
```

**Setup**

head.html:

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/nowind-ui@1.11.0/dist/nowind.min.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@phosphor-icons/web@2.1.2/src/regular/style.css">
```

<a id="variants"></a>

## Variants

Press a button to load it into the example, with its code.

<a id="geometry"></a>

## Geometry

Every length but the border follows the text size. One unit is a quarter of it: 4px at 16px text.

| Length | How it is made | Token | sm, 16px | sm with icon, 16px | md, 16px | md with icon, 16px | lg, 16px | lg with icon, 16px |
|---|---|---|---|---|---|---|---|---|
| Height |  | `h-*` | 28 | 28 | 32 | 32 | 36 | 36 |
| Corner |  | `rounded-*` | 14 | 14 | 16 | 16 | 18 | 18 |
| Side padding |  | `px-*` | 14 | 14 | 16 | 16 | 18 | 18 |
| Icon cell | Covers the border beside it. | `size-*` |  | 28 |  | 32 |  | 36 |
| Label text | The text size itself. |  | 16 | 16 | 16 | 16 | 16 | 16 |
| Border | Fixed. | `border` | 1 | 1 | 1 | 1 | 1 | 1 |

Values are px, worked out from the kit’s own formulas.

<a id="usage"></a>

## Usage

- Use: One primary button per view, for the action most people take.
- Use: Wrap the label in a `<span>`, and put the icon in its own `<i>` beside it.
- Avoid: A button for navigation; use a link styled the same way.
- Avoid: Two primary buttons side by side; make the second secondary.

<a id="props"></a>

## Props

For the component renderers. In plain HTML, use the classes in the example.

- **label** (string; Required): What the button does, shown as its label.
- **icon** (icon): A Phosphor icon before the label. For an icon on its own, use Icon button.
- **iconSize** (large · medium · small; Default medium): The icon's glyph, a step above the label (large), beside it (medium, the default) or at the label's size (small). It is the same size at every control size: the cell follows the control and its padding takes up the difference (p-1, p-1.5, p-2 at md; a step less at sm, a step more at lg).
- **tone** (primary · accent · secondary · soft · ghost · danger; Default secondary): primary for the one main action (charcoal, off-white in dark), accent for that action in the brand colour, secondary for the rest, soft for a tinted one, ghost in toolbars and rows, danger for destructive actions.
- **size** (sm · md · lg; Default md): The control ladder, one spacing unit a step (28, 32, 36px at a 16px base): md beside other controls (a field's height); sm for a compact action (a card header, a toolbar); lg for a call to action. sm and lg are md scaled by their height, so padding, icon box and corner follow it. An icon-only button is an Icon button.
- **inheritSize** (boolean; Default false): Leave out the text size so a scope's size applies (a scope text-sm region).
- **disabled** (boolean; Default false): Cannot be pressed.
- **pressed** (none · true · false; Default none): A toggle button's state, as aria-pressed; none for a plain button.
- **type** (button · submit · reset; Default button): The form behaviour.

<a id="parts"></a>

## Parts

- **root**: `<button>`
- **icon**: `<i>`, when `icon` is set
- **label**: `<span>`

<a id="states"></a>

## States and events

- **hover** (State): :hover (the state layer)
- **press** (State): :active (the state layer deepens)
- **focus** (State): :focus-visible (the reset's ring)
- **pressed** (State): aria-pressed
- **disabled** (State): :disabled
- **press** (Event): Fires on `click`.

<a id="keyboard"></a>

## Keyboard and accessibility

- **Keys**: Enter and Space press it.
- **Role**: `button`
- **Name**: The label.

<a id="instead"></a>

## The button family

- [Icon button](https://nowind.nonoun.io/site/docs/c-icon-button.html): A square or round button holding one icon, named by aria-label.
- [Split button](https://nowind.nonoun.io/site/docs/c-split-button.html): The usual action and, joined to it, a square key that opens the other ways to do it in a menu.
- [Button group](https://nowind.nonoun.io/site/docs/c-button-group.html): Related buttons in one run, a hairline apart: the outer ends keep the control corner and the corners that face each other drop to the small one, so the run reads as one object.
- [Link](https://nowind.nonoun.io/site/docs/c-link.html): When it goes to another page or place instead of doing something here.
- [Action menu](https://nowind.nonoun.io/site/docs/c-action-menu.html): When there are more than three related actions.
- [Segmented control](https://nowind.nonoun.io/site/docs/c-segmented.html): When it picks one of a few options that stay in view.
- [Text trigger](https://nowind.nonoun.io/site/docs/c-text-trigger.html): A label that opens something, with no box: no fill, border or side padding, so its text lines up with the text around it.

<a id="donts"></a>

## Common mistakes

- **A button that only goes to a page**: Screen readers announce a button, so people expect it to act; it can't be opened in a new tab or copied. Use [Link](https://nowind.nonoun.io/site/docs/c-link.html) instead.
- **Two primary buttons side by side**: Nothing says which one matters. Keep one primary and make the others secondary or ghost.
- **An icon button with no name**: A screen reader says only 'button'. Give it an aria-label (the contract's label prop does).

<a id="tokens"></a>

## Theme tokens

| Token | Default | What it changes |
|---|---|---|
| `--fluid` | 1 | Size. The scale grows with the window; 0 keeps it at the root font size, which then sets every control’s size. |
| `--radius-units` | 4 | Corner, in units. |
| `--corner-shape` | superellipse(1.75) | The curve the corner is drawn with. |
| `--border-width` | 1px | Width of the edge. |
| `--font-control` | Paper Mono | Typeface of the label. |
| `--neutral-12` | #13120d | Fill of the primary tone, and the label of the quiet ones. |
| `--accent-1-9` | #f76b15 | Fill of the accent tone. Change all 24 accent steps together. |
| `--danger-9` | #e5484d | Fill of the danger tone. |

<a id="classes"></a>

## Classes

**All 44 classes and their CSS**

| Class | CSS |
|---|---|
| `-ms-px` | `margin-inline-start: -1px` |
| `bg-accent-1-3` | `background-color: var(--accent-1-3)` |
| `bg-accent-1-9` | `background-color: var(--accent-1-9)` |
| `bg-danger-9` | `background-color: var(--danger-9)` |
| `bg-neutral-12` | `background-color: var(--neutral-12)` |
| `bg-neutral-a2` | `background-color: var(--neutral-a2)` |
| `bg-transparent` | `background-color: transparent` |
| `border` | `border-width: var(--border-width)` |
| `border-transparent` | `border-color: transparent` |
| `cursor-pointer` | `cursor: pointer` |
| `fg-accent-1-11` | `color: var(--accent-1-11)` |
| `fg-accent-1-contrast` | `color: var(--accent-1-contrast)` |
| `fg-danger-contrast` | `color: var(--danger-contrast)` |
| `fg-neutral-1` | `color: var(--neutral-1)` |
| `fg-neutral-12` | `color: var(--neutral-12)` |
| `font-medium` | `font-weight: var(--font-weight-medium)` |
| `h-7` | `height: calc(var(--spacing) * 7)` |
| `h-8` | `height: calc(var(--spacing) * 8)` |
| `h-9` | `height: calc(var(--spacing) * 9)` |
| `hover:fg-neutral-12` | `color: var(--neutral-12)` |
| `icon` | `display: inline-flex; align-items: center; justify-content: center; flex: none; box-sizing: border-box; container-type: size; line-height: 1` |
| `inline-flex` | `display: inline-flex` |
| `items-center` | `align-items: center` |
| `justify-center` | `justify-content: center` |
| `p-0.5` | `padding: calc(var(--spacing) * 0.5)` |
| `p-1` | `padding: calc(var(--spacing) * 1)` |
| `p-1.5` | `padding: calc(var(--spacing) * 1.5)` |
| `p-2` | `padding: calc(var(--spacing) * 2)` |
| `p-2.5` | `padding: calc(var(--spacing) * 2.5)` |
| `pe-3.5` | `padding-inline-end: calc(var(--spacing) * 3.5)` |
| `pe-4` | `padding-inline-end: calc(var(--spacing) * 4)` |
| `pe-4.5` | `padding-inline-end: calc(var(--spacing) * 4.5)` |
| `ps-0` | `padding-inline-start: 0` |
| `px-3.5` | `padding-inline: calc(var(--spacing) * 3.5)` |
| `px-4` | `padding-inline: calc(var(--spacing) * 4)` |
| `px-4.5` | `padding-inline: calc(var(--spacing) * 4.5)` |
| `rounded-3.5` | `border-radius: calc(var(--radius-control) * 3.5 / 4); corner-shape: var(--corner-shape)` |
| `rounded-4.5` | `border-radius: calc(var(--radius-control) * 4.5 / 4); corner-shape: var(--corner-shape)` |
| `rounded-sm` | `border-radius: var(--radius-sm); corner-shape: var(--corner-shape)` |
| `size-7` | `width: calc(var(--spacing) * 7); height: calc(var(--spacing) * 7)` |
| `size-8` | `width: calc(var(--spacing) * 8); height: calc(var(--spacing) * 8)` |
| `size-9` | `width: calc(var(--spacing) * 9); height: calc(var(--spacing) * 9)` |
| `state` | `isolation: isolate` |
| `text-base` | `font-size: var(--text-base); line-height: var(--_leading, var(--text-base--line-height))` |
