# Component sheet

Optional. A guide or a component sheet shows a kit's components on a page: working examples, an anatomy drawing, the states. This spec keeps such a page on the shipped implementation. A kit without one needs no change, and no manifest gains a field.

The worked example is [examples/component-sheet.mjs](../../examples/component-sheet.mjs). To use it, copy `examples/` beside the project's `kit/`, with `references/` beside both, and call `guide(host)` or `sheet(host)` in a page that links `kit/styles/kit.css`. Then replace the composition and the rows with the project's own.

## The example map

`examples` is keyed by the component's id in `kit/registry.json`, then by target. `documented` lists the rows the page promises, as `<id>/<target>`, so a removed example is an error and not a shorter page. The guide and the sheet mount the same `composition`: the kit's own modules, with stub data, and with every effect handed to a `calls` object. The markup, the accessible names, the focus and the keys stay the component's.

| Status | Use it for | The row gives | Mounted |
|---|---|---|---|
| `live` | A component of the Web Components target, operated by the check | `mount`, `select`, `name`, `parts`, `states`, `key`, `event`, `call` | Yes |
| `frozen` | A style-only recipe, or a picture of anything else nobody operates here | `mount`, `select`, `reason` | Yes, to be looked at |
| `proposed` | A target the manifest marks `planned` | `reason` | No |
| `exempt` | A built target or component this page cannot run, such as React or Svelte without its runtime or compiler | `reason`, naming the host that can run it | No |

Test an exempt row where its host is, in the project's own suite.

A live row's `parts` are the manifest's parts that apply to the example. The button lists `submit` because its type is submit; a plain button would leave it out. Its `states` are those the page shows. The check prints the manifest's other states as not shown.

## Anatomy and states

- Measure each part on the live control at its own size, then enlarge a copy. A size read after the enlargement is the drawing's, not the control's.
- Take the labels from the kit: the parts by name from the parts record, the tokens from the manifest's `tokens` list.
- Make the enlarged copy and every state picture `inert`, and call a picture frozen. A picture uses the state's `forced` attribute from [references/states.json](../../references/states.json), such as `data-hover`; the live control shows the real state.

## The check

From this skill's folder, with `PW` naming a folder whose `node_modules` has playwright and its Chromium:

- `python3 scripts/verify-kit.py sheet` checks the worked example, then breaks it in each way below and requires the break to be reported.
- `python3 scripts/verify-kit.py sheet --kit <project>/kit --examples <project>/examples/component-sheet.mjs` checks a project's map. The file keeps the name `component-sheet.mjs` and the exports `guide`, `sheet`, `examples` and `documented`; the two functions take `(host, calls)` and give the rows with their elements, as the example's do. The runner's stub has `save` and `notify`; change it in the script for other calls.

Each problem is one line, `<id>/<target>: <mismatch>`. Only a row without a problem counts under its status.

| Held | How |
|---|---|
| Every documented row has an example, and every example is documented | The two lists |
| A live mount is the kit's shipped class, and has a size | The element's constructor against `<id>.class.js` |
| Name and role | The browser's accessibility tree, against the row's `name` and the role in the parts record |
| Parts, states, key and event | Each is in the manifest or its parts record; each part is in the DOM or drawn |
| Hover, focus, momentary press, persistent selection, disabled | A real pointer and real keys, the state's condition from the matrix, and a change in what is painted. A press ends when the key comes up; a selection outlasts focus |
| Independent actions | The row's key gives one event on that row, none on another, and its own call alone |
| A disabled control | A click, Enter and Space give no event and no call |
| Status | `live` and `frozen` need a built target, `proposed` a planned one; a row called `live` with nothing to operate fails |
