# Variants and geometry

## Show every variant without printing every variant

A button with six tones, three sizes, four icon settings and three states has 216 renderings. Use three tools together:

1. **One live example with pickers.** Any combination is one or two choices away, with its code.
2. **A matrix of the two options that change the look most,** usually tone by size. Press a cell to load it into the example. Say when to use each row.
3. **Separate examples** for what no picker shows: a whole surface, a group, a theme.

In Markdown, print each option as a table with its uses, then the default and each single change from it. Printing every combination makes the file long and teaches nothing more.

## Ways to write it

A kit often has several forms for one component: utility classes, a recipe class, plain HTML, a framework component, a JSON node for generated UI. Show them as a switch over the same example, so a reader compares like with like.

Prove they are equal before saying so:

```json
{ "head": "<link rel=\"stylesheet\" href=\"https://cdn.example/kit.css\">", "body": "class=\"app\"",
  "record": "record.json", "base": "utilities", "forms": ["recipe", "html"], "ignore": ["^inset"] }
```

`compare-forms.mjs` draws each form in light and dark and gives one of three answers: the same in every style, the same in a picture only, or different, with the first four differences. Give the head every stylesheet that any form needs. It compares forms at rest, so hover, focus and pressed are not covered. If a plain form matches only at rest, write that in its `note`.

A framework's form must become HTML first. Use the project's own versions:

| Framework | Render with |
|---|---|
| React | `renderToStaticMarkup` from `react-dom/server` |
| Vue | `createSSRApp({ template })`, then `renderToString` from `vue/server-renderer`. Say which tags are custom elements |
| Svelte 5 | `compile(source, { generate: 'server' })`, then `render` from `svelte/server` |

JSX needs a bundler such as esbuild first. `examples/affine/forms.mjs` does all three. When every form renders one custom element, comparing the tags and attributes is enough.

A form that can't write a variant gets `null` for it and one sentence in `missing`. The page then shows that sentence and turns Copy off.

## The drawing

A geometry block enlarges the real component and reads its lengths back. It shows the border, each part, and the space around them.

```json
{ "type": "geometry", "text": "Every length but the border follows the text size.",
  "root": ".button", "axis": "x",
  "parts": [{ "name": "icon", "select": ".button svg" }, { "name": "label", "select": "text(.button span)" }],
  "scale": { "label": "Text size", "unit": "px", "min": 12, "max": 24, "default": 16, "show": [16, 20] },
  "contexts": [{ "id": "medium", "label": "medium", "html": "<button class=\"button\">…</button>" }],
  "lengths": [{ "name": "Height", "how": "2.25 × text size", "token": "--control-height", "measure": "height", "values": { "medium": { "12": 27, "16": 36 } } }] }
```

- **Selectors** start inside the preview. `>>>` steps into a shadow root: `my-button>>>[part~=base]`. `text(…)` is the text inside an element, without its box. A part may have an `inner`, such as the drawn icon inside its cell.
- **`axis`** is `x`, `y` or `both`.
- **`measure`** names what the drawing reports: `width`, `height`, `border`, `corner`, `text`, `<part> width`, `<part> height`, `<part> inner`, `start space`, `end space`, `space after <part>`, and for `y`, `top space`, `bottom space`, `space under <part>`.
- **`scale`** sets the font size of the preview. Leave it out when the component doesn't follow the font size. With it, `values` need every step from `min` to `max`.
- **`tolerance`** is 0.06px unless the block sets it.

Two ways to fill `values`:

1. **From the kit's formulas or tokens.** The check then holds the live component to them at every size, which also finds faults in the kit. This is the better way.
2. **Measured,** when the kit publishes no lengths: leave `values` out, run `check-page.mjs … --measure measured.json`, then build and check with `--measured measured.json`. The page says that they were measured and in which browser. Later runs catch drift.

Draw what is hard to guess: which side of an icon has less padding, what the border adds, what stays fixed while the rest grows. A component with one plain box doesn't need a drawing.

## Compare current and linked spacing

Keep published defaults in their own section. State the icon box and measurement origin before comparing values. A cell can touch a label even when its glyph does not. Normalize the text, height, border, icon and end treatment in the second section. Keep any deliberate override visible, such as thirds on a pill's text end.

The [paired example](../examples/linked/index.md) uses two versioned records for both outputs. Run `node examples/linked/build.mjs --refresh <geometry-references-directory>` with the three measured and example files described in the geometry skill's linked kit parity guide. Then `node examples/linked/build.mjs --check` reproduces both outputs offline. The records preserve source versions and digests separately from the archived single-kit pages.
