# Skin

The page's structure is fixed and its look comes from the kit. A skin is one module with a default export; every field is optional. Save this as `skin.mjs` beside your local `kit.css`. Adapt the tokens and load any component scripts in `head`. See [neutral](../examples/neutral/skin.mjs) for a complete button override. Omit `--skin skin.mjs` for native controls and system colors.

```js
export default {
  head: '<link rel="stylesheet" href="kit.css">',
  css: ':root { --docs-bg: var(--ground); --docs-fg: var(--ink); --docs-accent: var(--link); }',
  theme: { attr: 'data-theme', light: 'light', dark: 'dark' },
};
```

| Field | Use |
|---|---|
| `head` | Stylesheets and scripts of the kit |
| `css` | Maps the twelve properties below, and small fixes |
| `scripts` | Runs before the page's own script |
| `bodyClass`, `rootAttrs` | What the kit needs on `<body>` and `<html>` |
| `theme` | The attribute the kit reads for light and dark. Add `class: { light, dark }` if it reads classes |
| `button`, `select`, `range`, `badge`, `details`, `table` | Draw the page's controls with the kit. See `plain` in `scripts/lib/html.mjs` for what each is given |

The twelve: `--docs-bg`, `--docs-fg`, `--docs-quiet`, `--docs-line`, `--docs-raised`, `--docs-accent`, `--docs-font`, `--docs-mono`, `--docs-radius`, `--docs-control` (height of a control), `--docs-gap` (the page's unit of space), `--docs-width`.

## Rules

- **Keep every attribute you are given.** The script finds controls by `data-docs-*`. A control may be a custom element as long as it has a `value` and fires `change` (`input` for the range).
- **Pin the version** in every address.
- **Map to the kit's roles, not its raw colors,** so dark mode follows.
- **A kit that styles bare elements** (`section`, `a`, `h2`) reaches the page's frame. The page undoes the common cases. Fix others in `css` with the `d-` classes.
- **The page's rules never reach into a preview.** Write yours the same way: start from a `d-` class outside `.d-preview`.
- **Load icons as the kit says to.** If a setting picks the icon source, set it before the elements are defined, or the first icons come from the wrong place.
- **Use no part of the kit that is marked experimental** for the page's own controls.

If the kit lacks a control, leave the plain one. Mention the gap; don't build a new component for it.
