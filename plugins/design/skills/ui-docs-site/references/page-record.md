# Page record

One JSON object holds everything a page says and nothing about how it looks. `scripts/lib/record.mjs` checks it, and a build stops with a plain sentence for each fault.

## Fields

| Field | Holds |
|---|---|
| `kit` | `name`, `version`; optional `home`, `llms` (address of the kit's `llms.txt`), `summary` |
| `page` | `id`, `title`, `summary`; optional `group`, `kind`, `status`, `since`, `lang`, `order`, `contract`, `previousIds` |
| `links`, `site`, `nav`, `next` | Links under the title, in the header, in the side list, and at the end. `build-site.mjs` makes `nav` and `next` |
| `options` | What a reader can change: `{ id, label, default, values: [{ value, label, use }] }`. `use` says when to pick the value |
| `forms` | The ways to write it: `{ id, label, lang, note, missing }`. `missing` is one sentence for the variants a form can't write |
| `renderings` | For every combination of options, keyed by the values joined with `/`: `{ preview, code: { <form>: text or null } }` |
| `sections` | `{ id, title, source, aliases, blocks }`. `source` names the file or field; it is required and never shown |
| `private` | Patterns that must not reach a reader, such as `"\\bADR-\\d+"` |

Text fields take `` `code` ``, `**strong**` and `[links](https://address)`. Everything else is shown as typed. `preview`, `html` and `code` shown as a preview are put into the page as HTML, so they must come from the kit's own sources.

## Blocks

| Type | Fields |
|---|---|
| `text` | `text` |
| `playground` | None. Draws the pickers, the live example, the form switch and the code from `options`, `forms` and `renderings` |
| `matrix` | `rows`, `columns` (option ids), `fixed` (values for the other options). Each cell loads the example |
| `examples` | `items: [{ title, text, code, preview, label, lang, id }]` |
| `geometry` | See [Variants and geometry](variants-and-geometry.md) |
| `usage` | `use`, `avoid`: lists of sentences |
| `pairs` | `items: [{ title, why, bad, good, show }]`. `show` draws both |
| `rows` | `items: [{ name, meta: [], text }]`. For props, events, states, parts |
| `table` | `columns`, `rows` |
| `code` | `label`, `lang`, `code` |
| `links` | `items: [{ label, href, text, preview }]` |
| `details` | `summary`, `blocks`. For long reference lists |

Up to 600 combinations of options are allowed. Above that, show fewer options in the picker and give the rest as `examples`: a reader never tries thousands.

## Write an adapter

An adapter is a short script that reads the kit and prints a record. It is the only file that knows the kit's file formats.

1. Read the version from the package, not from memory.
2. Derive `options` from the kit's own list of values. Leave out options that change nothing a reader can see.
3. Make each code form by the kit's own rules or its own renderer. Never write a form's markup by guessing.
4. Fill each section from one source. Leave out a section with no facts. For a state found only in code, add a `rows` item such as `{"name":"loading","text":"Undocumented state."}` and cite the code in the section’s `source`.
5. Take today's section ids from the live page into `page.previousIds`, and give each a home with `aliases`.

What the kit has decides where to start:

| The kit has | Do this |
|---|---|
| JSON or TypeScript contracts | Import them. Most sections come straight across |
| A Custom Elements Manifest | Run `scripts/adapters/custom-elements.mjs`. It gives attributes, events, slots, parts and style properties. Use `--options tone,loading` for the full picker list including flags. Omit it for up to three non-flag lists. Replace any `TODO` before shipping. It can't give when to use it, the keyboard or lengths: the format has no place for them |
| React, Vue or Svelte props in types | Read them with the project's own type tooling (its docgen, or the TypeScript compiler). Import the component and render it on the server for the previews |
| Storybook | Read each story's `args` and `argTypes` for options and defaults. Treat the stories' text as a draft: it is often thin |
| Only CSS classes | Read the class names from the built stylesheet and write the record by hand. Get the lengths with `--measure` |
| Only a website | Use it as a source of text, and confirm each name against the shipped package |

For an overlay such as a dialog or a menu, make the preview the control that opens it followed by the closed overlay. A component that needs content (tabs, a select, a table) needs real content in the preview: a blank preview fails the check.
