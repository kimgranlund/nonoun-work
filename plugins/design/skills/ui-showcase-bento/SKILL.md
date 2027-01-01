---
name: ui-showcase-bento
description: Generate a bento showcase, a fixed canvas of labelled specimens from UI skills, a framework or a brand; NOT deriving the system (ui-geometry, ui-colors, ui-materials). Packs to fit with a layout checker. NOT for a jig (ui-kit-inspector), docs pages (ui-docs-site), component-variants, wireframes (wireframe-review) or brand sheets (brand-system-sheets).
---

# UI showcase bento

A bento is one fixed canvas (1280 × 960 unless a source sets another) of labelled **groups**, each holding labelled **specimens**, on tiles ruled as grid paper that the page's bar can switch off. This skill owns the showcase canvas: the source contract, the packing, the page and its texture, the switches and the checks. It chooses no colour, length, typeface or paint; those come from **sources**. Each UI skill keeps its own showcase brief and can still be shown alone. Terms are defined once in `references/terms.json`.

Contents: [Route](#route) · [Sources](#sources) · [Procedure](#procedure) · [Rules](#rules) · [Commands](#commands)

## Route

| Question | Read | Load when |
|---|---|---|
| Make a sheet from existing sources | [Procedure](#procedure) below | Always, for a new sheet |
| Which spec keys, values and merge rules exist; what the page and checker guarantee | `references/contract.md` | Writing or reading a source, a layout or a page by hand |
| Show a new skill, framework or brand | `references/sources.md` | No shipped source covers it |
| Draw specimens, fit the canvas, check by eye, publish | `references/authoring.md` | Writing specimen fragments, or the sheet fails its check |
| What a word means here (`theme`, mode, tile, part, owner …) | `references/terms.json` | A term is ambiguous or shared with a sibling skill |
| How a part is painted (relief, face, lines, shadows) | ui-materials | Writing the material tokens; never here |

## Sources

| Source | Owns | Content | Adds |
|---|---|---|---|
| `ui-geometry` | lengths: canvas 1280 × 1600, margin, gutter, tile depth and radius, gaps, grid ruling | Geometry 28: ARIA 24 plus a Type group and a Space group | the geometry acceptance |
| `ui-colors` | colours: chrome mapped to its role variables | Colour 24 | its `system.css` and the mode switch (light, dark, dim) |
| `ui-materials` | paint (informational) | ARIA 24 | the material switch (flat, physical, frosted, glass, outline) with each preset's settings as caption, and the anatomy switch (off, layer, relief, face) |
| `sources/templates/framework.json` | the framework's tokens | ARIA 24 | its stylesheet; the specimens are its own components |
| `sources/templates/brand.json` | the brand's tokens | identity and voice | its stylesheet |

Sources layer in the order given. Merge rules: `references/contract.md` › Merging.

## Procedure

Use Node.js 22+ from this folder. Keep generated tokens and the page in a separate work folder (`--work <dir>`).

Pass source names or JSON paths in order. See [a small brand](references/sources.md#a-brand).

1. **Choose sources.** Read each source’s `brief` for required depictions. It takes precedence. Use `sources/<id>.json` for a named skill or adapt a framework or brand template. Add the matching layout (`geometry-28-1280` for full ui-geometry, `aria-24-1280` for ARIA 24 alone), then local title or canvas overrides.
2. **Produce the tokens.** Run each source's `tokens.commands`. With ui-materials among the sources, run its request command first: it writes the colours request, with the paint roles lit materials need, that ui-colors' generator then reads. The scaffold refuses a missing stylesheet and names the command.
3. **Pack.** `node scripts/pack.mjs <sources…>` prints areas, tracks and tile sizes. For a full board avoid `.` cells. On `does not fit` (exit 1), use the px shortfall to rearrange areas, shorten labels or change a parameter. Never scale.
4. **Draw** with a generator that writes each slot’s contents to `<dir>/specimens/<specimen-id>.html` and styles to `<dir>/specimens.css`. Mark parts with `data-part`, deliberate insets with `data-inset`, empty states with `data-empty`. Nothing operable.
5. **Scaffold.** `node scripts/scaffold.mjs <sources…> --work <dir> --specimens <dir>/specimens --style <dir>/specimens.css --out <dir>/showcase.html`. Add `--standalone` for local HTTP.
6. **Check in a browser** at the canvas size: `await document.fonts.ready`, then `uiBentoCheck({ final: true })`. It checks every axis combination up to 256 (`references/contract.md` › Checks).
7. **Refit.** Try one line for tall groups. On overflow save `needs` as JSON. Pass `--mins needs.json` to both pack and scaffold, then recheck. [Squeeze a row](references/authoring.md#checking) to verify failure.
8. **Report.** Capture two modes and three materials (include dark Outline) or all available if fewer. Report absent axes, source ownership, tracks, canvas increases, summary, warnings and each remaining acceptance item as checked by eye or unchecked.

## Rules

| Rule | Why | Check |
|---|---|---|
| Never scale a specimen; give it room, shorten labels or change a parameter | A scaled specimen misstates every length | `uiBentoCheck` scaled error, both axes, every combination; fixtures `scaled`, `scaleY`, `dark-only transform` |
| Every box stays inside its tile's content box | Content in the padding breaks the tile's depth | `uiBentoCheck` clipped and overflow errors; fixtures `overflow`, `padding` |
| Every group and specimen has a label; a feature that is off keeps its specimen and names the key that turns it on | A reader identifies every entry by name | `uiBentoCheck` label and empty-state errors; fixture `label` |
| Every specimen has one slot, filled with its example or an explained empty state | A name without its example shows nothing | `uiBentoCheck` slot check: a warning in a draft, an error with `final: true`; fixtures `slot missing`, `slot doubled`, `slot of a comment` |
| No box moves along an invariant axis | Switching mode or material must repaint only | `uiBentoCheck` invariance error; fixtures `moves`, `data-face moves` |
| Comparisons are identical: state and mode variants sit in one specimen with the same content and dimensions | A difference must come from the state alone | Judgement, by eye |
| Captions and first-line content start on the specimen's edge | One left edge per specimen | `uiBentoCheck` edge warning |
| Whatever a source reports as failing, the sheet shows, and nothing else is flagged | The sheet is evidence, not decoration | Judgement, against the source's report |
| No app chrome, invented metrics or placeholder text; labels come from the brief | Filler hides what the system does | Judgement, by eye |

## Commands

- `node --test`: packer, merge, scaffold, closed sets, terms closure, brief and catalogue agreement, and the checker fixtures in headless Chromium (skipped when none is found).
- `node scripts/check-fixtures.mjs`: the checker fixtures alone, one line per case. It reads the headless Chrome dump rather than its exit status, and retries a case once, saying so in its line, only when Chrome timed out or printed nothing; a broken fixture fails on its first attempt. It adds `--no-sandbox` when `CI` is set, `BENTO_NO_SANDBOX=1` is set or it runs as root.
- `node scripts/terms.mjs`: `references/terms.json` against every name the skill emits.

Files: `scripts/lib.mjs` (load, validate, merge, pack), `scripts/pack.mjs` and `scripts/scaffold.mjs` (command lines), `scripts/check.js` (the in-page checker), `catalogues/` (shared group sets), `layouts/` (tested layout sources), `sources/` (the three skill sources, templates, the anatomy overlay), `evals/triggers.json` (trigger cases for the description; rerun them when the description or scope changes).
