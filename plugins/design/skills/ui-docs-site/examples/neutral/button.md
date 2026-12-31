# Button

> Starts an action on this page.

Sample kit 1.0.0 · Actions · stable · since 1.0.0

- Contract: contract.json

<a id="example"></a>

## Example

```html
<button class="button" type="button">Save changes</button>
```

**Tone**

| Value | Use it for |
|---|---|
| `plain` (default) | Any action beside the main one. |
| `brand` | The one main action of a form or dialog. |
| `line` | An action that should stay in the background. |

**Size**

| Value | Use it for |
|---|---|
| `medium` (default) | On its own, or beside a field. |
| `small` | Inside a toolbar or a table row. |

**State**

| Value | Use it for |
|---|---|
| `default` (default) | Default |
| `disabled` | Takes no press and no focus. |

Tone: brand

```html
<button class="button button-brand" type="button">Save changes</button>
```

Tone: line

```html
<button class="button button-line" type="button">Save changes</button>
```

Size: small

```html
<button class="button button-small" type="button">Save changes</button>
```

State: Disabled

```html
<button class="button" type="button" disabled>Save changes</button>
```

**Other ways to write it**

Template. Returns the same HTML from a build script.

```js
button({"label":"Save changes"})
```

**Setup**

HTML:

```html
<link rel="stylesheet" href="kit.css">
```

<a id="variants"></a>

## Variants

Press a cell to load it into the example.

<a id="geometry"></a>

## Geometry

Every length but the border follows the text size.

| Length | How it is made | medium, 16px | medium, 20px | small, 16px | small, 20px |
|---|---|---|---|---|---|
| Height |  | 36 | 45 | 28 | 35 |
| Side padding | The border is outside it. | 14 | 17.5 | 10 | 12.5 |
| Gap |  | 8 | 10 | 8 | 10 |
| Icon |  | 18 | 22.5 | 18 | 22.5 |
| Corner |  | 8 | 10 | 8 | 10 |
| Border |  | 1 | 1 | 1 | 1 |

Values are px, worked out from the kit’s own formulas.

<a id="usage"></a>

## Usage

- Use: To save, send, open or delete something on this page.
- Avoid: To go to another page. Use a link.

**An icon with no name.** A screen reader says only “button”.

Don’t:

```html
<button class="button"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M7 2h2v5h5v2H9v5H7V9H2V7h5z"/></svg></button>
```

Do:

```html
<button class="button" aria-label="Add"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M7 2h2v5h5v2H9v5H7V9H2V7h5z"/></svg></button>
```

<a id="props"></a>

## Props

- **tone** (plain · brand · line; Default plain): How much the button stands out.
- **size** (medium · small; Default medium): How tall the button is.
- **disabled** (boolean; Default false): Takes no press and no focus.

<a id="states"></a>

## States and events

- **hover** (State): The pointer is over it.
- **focus** (State): The keyboard is on it.
- **disabled** (State): The disabled attribute is set.
- **click** (Event): A press, Enter or Space.

<a id="keyboard"></a>

## Keyboard

| Key | What it does |
|---|---|
| Enter | Presses the button. |
| Space | Presses the button. |
