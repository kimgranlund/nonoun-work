---
name: ui-frameworks
description: Create or extend a UI kit of accessible components (custom elements, React or Svelte 5, WAI-ARIA APG patterns); NOT colours (ui-colors). Plain CSS recipes, manifests, overridable tokens, every state styled. NOT for lengths (ui-geometry), one-off interaction code (ui-interaction-dev) or another system's kit.
---

# UI frameworks

A kit is a folder of components that load alone: a shared `reset.css` and `tokens.css`, then per component one class, one defining module, one recipe (CSS), one manifest and one parts record. Nothing is bundled and nothing needs a build step. The kit in `kit/` is complete and tested; creating a kit means copying the parts a project needs and regenerating its tokens.

Contents: [Route](#route) · [Create a kit](#create-a-kit) · [Use a component](#use-a-component) · [Restyle](#restyle) · [Extend](#extend) · [Commands](#commands) · [Files](#files)

## Route

| The request | Read | Then |
|---|---|---|
| Create a kit, or add components to one | `kit/registry.json` | [Create a kit](#create-a-kit) |
| How one component is used: markup, attributes, keys, tokens | `kit/components/<id>/<id>.manifest.json`, `<id>.parts.json` | [Use a component](#use-a-component) |
| Change colours, density, font size or icons | `kit/styles/kit.config.json` | [Restyle](#restyle) |
| Override one component's look | The `tokens` list of its manifest | Set the public token on any ancestor: `--button-face: …` |
| Integrate a kit with host resets, utilities, nested materials or narrow panels | [Host CSS checks](references/hosts.md) | Compare matched controls, state styles and token bindings in the host |
| A new component or recipe | `docs/specs/css-contract.md`, `docs/specs/foundation.md`, `docs/specs/manifest.md` | [Extend](#extend) |
| React | `docs/specs/targets.md` | `create-kit.mjs --target react`; [Use a component](#use-a-component) |
| Svelte 5 | `docs/specs/targets.md`, Svelte | `create-kit.mjs --target svelte`; [Use a component](#use-a-component) |
| Panda CSS | `kit/panda/preset.js` | Add it to `presets`, and load `styles/kit.css` as it is |
| A guide or component sheet whose examples stay true to the kit | `docs/specs/component-sheet.md` | Copy `examples/`, then `verify-kit.py sheet` |
| Why something is the way it is | `docs/decisions.md` (D1 onwards) | |

## Create a kit

Use Node.js 22 or newer for the bundled scripts.

1. Read `kit/registry.json`: every component with its family, role, summary and the targets it is built for. Choose ids. A component brings its family.
2. Copy: `node scripts/create-kit.mjs <project>/kit --components button,tabs,dialog` (omit `--components` for all; `--target react` for React). Add `--tokens used` to trim `tokens.css` to the custom properties the copied components reach (about a quarter of the file), and `--keep --colors-bg,--colors-fg*` for names the project's own CSS reads; leave it out when the project will style its own parts with the kit's colour ramps. The copy keeps this folder's layout, so imports resolve as they are. Without Node, copy this skill's whole `kit/` folder into the project instead: it is the same kit with every component and target, and loads as it is.
3. In the page, link `kit/styles/kit.css` ahead of any script, then load each component's defining module: `<script type="module" src="kit/components/button/button.js">`. A component is styled before its script runs, and moves nothing when it does. Two rules for a project with CSS of its own: the kit's sheet comes before any other sheet that names cascade layers (Tailwind 4's among them), and a reset of the project's goes in a layer, `@import url(reset.css) layer(base);`, because an unlayered rule beats every recipe. A bundler tree-shakes the kit as it is (esbuild, Rollup, Rolldown and webpack were measured). If the project puts the kit in a package with a `sideEffects` field, it must be `["./components/*/*.js", "**/*.css"]` and never `false`, which drops every element's definition. `tokens.css` is required: the recipes read its tokens without fallbacks. `reset.css` is not: each recipe makes its own boxes border boxes.
4. If the project has its own palette, density or font size, [restyle](#restyle).

To render the kit inside a shadow root, with nothing loaded in the host page, put the stylesheet and two wrappers in the root:

```html
<div id="panel"></div>
<script type="module">
  const root = document.querySelector('#panel').attachShadow({ mode: 'open' });
  root.innerHTML = `
    <link rel="stylesheet" href="kit/styles/kit.css">
    <div class="light" data-density="default">
      <div data-density="compact">
        <ui-button variant="primary">Test</ui-button>
      </div>
    </div>`;
</script>
```

`:root` matches nothing inside a shadow tree, so the outer wrapper supplies what it would have: `.light` or `.dark` the whole palette, `data-density="default"` the whole base geometry. `compact` and `loose` hold only the lengths that differ, so they go on a descendant; `compact` alone leaves `--unit-scale-f` empty and the type at 16px. Keep the `<link>`, or build constructed sheets from the text of `tokens.css` and each recipe: `replaceSync` ignores `@import`, so `kit.css` adopted as it is brings no rules. This covers rendering only: the typeface still inherits from the host, and the example loads no component script and says nothing about focus, id references or popovers across the shadow boundary.

Markup is the API: `<ui-button variant="primary">Save</ui-button>`. State is an attribute (`checked`, `open`, `disabled`), and the component keeps the ARIA attribute in step. Text entry is always the author's own `<input data-part="input">` inside the component.

## Use a component

Open its manifest and the parts record beside it, `<id>.parts.json`. In the manifest `attributes` are its API, `keys` its keyboard, `events` what it dispatches, `tokens` what can be overridden, `guidance` and `notYet` its limits. In the record `parts` are the children it expects (`owner` is `page`) or creates (`component`), with their roles and names. Style-only items (link, card, badge, table) have `kind: "recipe"`: a native element carrying `data-ui="<id>"`.

In React the same manifest holds: `import { Tabs } from './kit/react/tabs/tabs.js'`, attributes are props in camel case, a held value is `value` with `onChange(value, event)` or `defaultValue`, and events are `on<Name>` props. Link `kit/styles/kit.css` of the React kit, which adds `native.css`. A component with parts is composed as in its manifest, each `ui-<id>` child being that id's component and an author part staying a native element: `<Select name="plan" defaultValue="b"><div data-part="popup"><Listbox><Option value="a">Free</Option></Listbox></div></Select>`. A style-only recipe has no React component: write the native element with `data-ui`. In Svelte 5: `import Tabs from './kit/svelte/tabs/tabs.svelte'`, a held value is bound (`bind:value`) or given plain to start it, events are lower-case callback props (`onchange(value, event)`), and children are markup inside the component. The selected tab is `value` on the tabs element; a tab has no `selected`. A select's chosen text appears at hydration. A control with no native input (listbox, select, slider, calendar) submits through a hidden input and has no `required` validity; the targets spec lists what else differs.

## Restyle

For linked control spacing in the copied kit set `"profile":"linked"` and optionally `"linked":{"heightSteps":10}`. Keep the existing profile for an established project unless the user opts in. [The CSS contract](docs/specs/css-contract.md#linked-control-profile) covers migration of a single region, text wrappers and grouped controls. [The foundation example](docs/specs/foundation.md#a-linked-spacing-example) shows height and layout as independent choices.

Restyle the project's copy, never this skill's own kit: copy this skill's `scripts/` and `references/` beside the project's `kit/`, edit the project's `kit/styles/kit.config.json` (font size `n`, densities, the ui-colors request, the icon folder and names), then run `node scripts/tokens.mjs` and `node scripts/icons.mjs` from the kit's parent folder. The copied kit has the finished `icons.css` but not the SVG files it was made from, so a kit that keeps its icons needs nothing more. To run `icons.mjs` with the default library, first copy its sources and their `LICENSE` (MIT; it stays with the files) from this skill's folder, with `$out` the project: `mkdir -p "$out/kit/icons" && cp -R kit/icons/phosphor "$out/kit/icons/"`. With a library of your own, skip that and point `icons.source` at its folder; a file it names and lacks is reported by path. The shape of the colour request is ui-colors' own; `scripts/peers/ui-colors/scripts/system.mjs` checks it and names a bad key. Everything the two scripts need ships in `scripts/peers/`, generated from ui-colors, ui-geometry and ui-materials; set `SKILLS_DIR` to a folder that holds those skills to use other versions. They rewrite `tokens.css` and `icons.css`. Never edit those two files by hand. Dark mode, contrast modes and density are attributes or media queries the tokens already answer; a recipe never changes for them.

## Extend

A new component starts as a manifest (schema: `references/manifest.schema.json`) and a parts record ([its fields](scripts/peers/ui-anatomy/references/structure.md)), then its files beside them. The rules it must follow are the specs in `docs/specs/`: the CSS contract for the recipe, the foundation for the class, the state matrix (`references/states.json`) for every state selector, copied unchanged. Then run the commands below until they pass. Copy from a family that is close: tabs for a coordinating element, menu button for an overlay, checkbox for a form control, meter for a value shown as a share. Motion that repeats is a `@keyframes <id>-<word>` block after the recipe's scope, used only inside the reduced-motion query.

## Commands

Run from the kit's parent folder (this folder, or a project that copied `scripts/` and `references/` too).

- `node scripts/manifests.mjs`: checks every manifest, writes `kit/registry.json` and `kit/styles/kit.css`. `--check` writes nothing. In a kit made with `create-kit.mjs`, `kit/kit.json` names its one target, and only that target's files are asked for: keep the file.
- `node scripts/move-structure.mjs`: for a kit made before the parts records, prints what would move out of its manifests. `--write` moves it.
- `node scripts/check-structure.mjs <scratch>` (optional, from this skill): compares every component of this kit with its parts record in Chromium. Without `<scratch>` it needs no browser and checks the rules only.
- `node scripts/lint-recipes.mjs`: holds every recipe to the CSS contract and names the rule it finds broken.
- `node scripts/probe-hosts.mjs <scratch>` (optional, from this skill): checks the shipped button in Chromium against host CSS conflicts and broken controls. See [host fixtures and API](references/hosts.md).
- `node scripts/props.mjs`: writes each `<id>.props.js` from its manifest and parts record.
- `node scripts/tokens.mjs`, `node scripts/icons.mjs`: write `tokens.css` and `icons.css`.
- `node scripts/targets.mjs`: writes the React and Svelte recipes (in a one-target kit, only those of components added there); `node scripts/panda.mjs`: writes the Panda preset.
- `python3 scripts/verify-kit.py commands|escape|geometry|icons|shadow|sheet`, from this skill's folder: checks a disposable copied kit, regenerated and rendered. All but `commands` and `icons` need `PW`, a folder whose `node_modules` has playwright and its Chromium.

## Files

- `kit/registry.json`: the index of every component. Generated.
- `kit/foundation/`: the signals kernel, `UIElement`, `UIFormElement`. `kit/behaviours/`: roving focus, grid focus, typeahead, dismiss, press, active descendant, as plain functions any framework can mount.
- `kit/components/<id>/`: class, defining module, generated props, recipe, manifest, parts record.
- `kit/react/<id>/`: the React component of every component, as a plain module with no build step. `kit/svelte/<id>/`: the Svelte 5 component of every component, as `.svelte` source for the project's compiler. `kit/panda/preset.js`: the Panda preset.
- `kit/styles/`: `reset.css`, `tokens.css`, `icons.css`, `kit.css`, `kit.config.json`.
- `docs/specs/`: vocabulary, state matrix, foundation, CSS contract, manifest, component sheet, icons, patterns (the rules of every component, J1 onwards), targets. `docs/decisions.md`: why.
- `examples/component-sheet.mjs`: an optional guide and sheet over one shared composition.
- `references/`: `manifest.schema.json`, `states.json`, `terms.json`, `hosts.md`.

Browser floor: Chrome 129, Firefox 147, Safari 26.4.
