# Examples

Three Button pages from the same record shape and the same build. Open the `.html` in a browser and the `.md` beside it.

| | [neutral](neutral/) | [nowind](nowind/) | [affine](affine/) |
|---|---|---|---|
| Kind of kit | One stylesheet and a small JSON contract, made for this skill | CSS: tokens, utility classes, JSON component contracts | Web components: manifests, element catalog, length formulas |
| Copy it for | A first page, or a kit with a simple contract | A class-based kit with several ways to write one thing | Custom elements, framework wrappers, themes set by an attribute |
| Sections | 7 | 12 | 11 |
| Renderings × forms | 12 × 2 | 216 × 5 | 120 × 6 |
| Lengths come from | The contract | The class registry and the spacing token | The kit's formulas |
| What it teaches | The least a page needs | Facts in four places, one source per section; keeping old links; a plain form that covers only some variants | Removing internal ids at the source; a form with no equivalent for most variants; grouping a long list of style properties |
| Built from | This folder | [NOWIND](https://github.com/kimgranlund/nowind) 1.11.0, commit `d5a8eb6` | [Affine UI](https://github.com/kimgranlund/affine-ui) 0.55.0, commit `49d88833` |

The nowind and affine pages show those kits at that commit. They are examples of the method, not those kits' documentation, and they age.

## Rebuild

`S` is this skill's `scripts` folder. Run each in its own example folder.

```sh
# neutral: needs nothing else
node adapter.mjs > record.json && node $S/build.mjs record.json --skin skin.mjs
node $S/check-page.mjs button.html --record record.json

# nowind and affine: need a built checkout of the kit
node adapter.mjs PATH/TO/KIT > record.json && node $S/build.mjs record.json --skin skin.mjs
node $S/check-page.mjs button.html --record record.json --open     # loads the kit from its CDN
```

Extra files:

- `nowind/forms.json` is a job for `compare-forms.mjs`. With the kit at the version above, the recipe form matched the utility form in every style for all 216 variants in light and dark, and plain HTML matched in a picture for the 8 variants it can write.
- `affine/forms.mjs` renders the React, Vue, Svelte, JSX and A2UI forms with the kit's own versions and compares them with the HTML: `node forms.mjs PATH/TO/KIT record.json`.

## What stayed the same

All three use the core unchanged. The differences are in `adapter.mjs` (what the kit's files look like) and `skin.mjs` (what its controls look like). If a new kit seems to need a change in the core, first check whether it belongs in one of those.
