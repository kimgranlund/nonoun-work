# Examples

Three Button pages from the same record shape and the same build. Start with neutral offline. Read the other two as source until you have checked their external requests.

| | [neutral](neutral/) | [nowind](nowind/) | [affine](affine/) |
|---|---|---|---|
| Kind of kit | One stylesheet and a small JSON contract, made for this skill | CSS: tokens, utility classes, JSON component contracts | Web components: manifests, element catalog, length formulas |
| Copy it for | A first page, or a kit with a simple contract | A class-based kit with several ways to write one thing | Custom elements, framework wrappers, themes set by an attribute |
| Sections | 7 | 12 | 11 |
| Renderings × forms | 12 × 2 | 216 × 5 | 120 × 6 |
| Lengths come from | The contract | The class registry and the spacing token | The kit's formulas |
| What it teaches | The least a page needs | Facts in four places, one source per section; keeping old links; a plain form that covers only some variants | Removing internal ids at the source; a form with no equivalent for most variants; grouping a long list of style properties |
| Built from | This folder | [NOWIND](https://github.com/kimgranlund/nowind) 1.11.0, [source at `d5a8eb6`](https://codeload.github.com/kimgranlund/nowind/tar.gz/d5a8eb6fdd9bc1025429bdb4cc0d324d9025212a) | [Affine UI](https://github.com/kimgranlund/affine-ui) 0.55.0, [source at `49d88833`](https://codeload.github.com/kimgranlund/affine-ui/tar.gz/49d8883314bf54771ee813bf2768113551782b5e) |

The nowind and affine pages show those kits at that commit. They are examples of the method, not those kits' documentation, and they age.

## Rebuild

Work in a disposable copy of this skill. Start in `examples/neutral`, `examples/nowind` or `examples/affine`. The build replaces `record.json`, `button.html` and `button.md` in that copy.

For neutral, skip the kit build. For NOWIND and Affine UI, use Node 24 with npm. Affine UI imports a TypeScript manifest directly. Unpack the linked source archive into a fresh folder and set `KIT` to the absolute path of the extracted folder with `package.json`. Run only the line for your kit.

```sh
# NOWIND
(cd "$KIT" && npm run build)
# Affine UI needs its icon data and bundler
(cd "$KIT" && npm ci --ignore-scripts && npm run build)
```

Build the page in the same shell. For neutral, omit `"$KIT"`. Leave `NOWIND_VERSION` and `AFFINE_VERSION` unset so the skins use the versions above.

```sh
S=../../scripts
node adapter.mjs "$KIT" > record.json && node "$S/build.mjs" record.json --skin skin.mjs
```

The check needs Playwright and Chromium. Set `PLAYWRIGHT_FROM` to a project with Playwright installed and export it. Use `npx playwright install chromium` in that project or export `CHROME_PATH` with the path to an installed Chromium browser.

```sh
# neutral
node "$S/check-page.mjs" button.html --record record.json
# NOWIND and Affine UI only after reviewing every external request
node "$S/check-page.mjs" button.html --record record.json --open
```

To check the local kit instead, add these `--serve` options to the command for your kit. Drop `--open` and map Google Fonts and NOWIND’s Phosphor icons too, or report the missing requests.

- NOWIND uses `--serve "https://cdn.jsdelivr.net/npm/nowind-ui@1.11.0/=$KIT/packages/nowind-ui"`.
- Affine UI uses `--serve "https://cdn.jsdelivr.net/npm/@affine-ui/kit@0.55.0/=$KIT/dist/packages/kit"`. Repeat that option twice more, replacing `kit` on both sides with `tokens` and then `icons`.

Extra files:

- `nowind/forms.json` is a job for `compare-forms.mjs`. With the kit at the version above, the recipe form matched the utility form in every style for all 216 variants in light and dark, and plain HTML matched in a picture for the 8 variants it can write.
- `affine/forms.mjs` renders the React, Vue, Svelte, JSX and A2UI forms with the kit's own versions and compares them with the HTML: `node forms.mjs "$KIT" record.json`.

## What stayed the same

All three use the core unchanged. The differences are in `adapter.mjs` (what the kit's files look like) and `skin.mjs` (what its controls look like). If a new kit seems to need a change in the core, first check whether it belongs in one of those.

[Compare Affine and Nowind side by side](linked/index.html) or [read the same numbers in Markdown](linked/index.md). The linked example is self-contained. It uses the two spacing.json files in affine/ and nowind/. See [variants and geometry](../references/variants-and-geometry.md) for the update procedure.
