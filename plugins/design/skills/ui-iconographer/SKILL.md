---
name: ui-iconographer
description: Draw, audit and document custom UI icon families and Apple app icons. Use for SVG glyphs, optical sizing, grids, uneven weight, Bézier curves, icon spacing against type, proof sheets, registries and Icon Composer layers. Route brand strategy, stock icon lookup and button behaviour alone elsewhere.
---

# UI Iconographer

Start with the reader’s task and the smallest real placement. Use the project’s approved family, then role, size, state and documented exception. For a new family, mark assumptions and propose a reference row before extending the set.

**Draw new UI icons on a [32 × 32 construction grid](references/grid-and-size.md#default-grid).** Start at (0, 0) with a 32-unit square and step 1. Keep that grid across detail tiers. Fit the ink to each actual size. Preserve existing family contracts and platform app icon templates.

## Read one route first

Choose the narrowest match. Follow another link only for a missing decision. Stop when you can answer or verify the request. For a review, report findings without editing the product.

| Task | Start here | Retrieve if needed |
|---|---|---|
| Add or audit a glyph | [Workflow](references/workflow.md) · [Decide what to change](references/workflow.md#decide-what-to-change) before drawing | [Drawing brief](references/brief.template.md) |
| Define a kit, style, projection, angles, motion or axes | [Family and taxonomy](references/family.md) | [Starter record](references/family.template.json) · [Worked record](references/noise-icons/family.example.json) |
| Fit type, curves, [stroke junctions](references/drawing.md#stroke-junctions), counters, weight or pixels | [Drawing](references/drawing.md) | [Size a master](references/drawing.md#size-a-master-for-a-real-slot) |
| Choose detail, grid, keylines or size boundaries | [Grid and optical size](references/grid-and-size.md) | [Eight radio drawings](references/radio.svg) · run `node scripts/grid-study.mjs > /tmp/radio.html` |
| Draw an Apple app icon | [Platform canvas, masks, layers and delivery](references/apple-app-icons.md) | [Native Icon Composer exports](references/apple-app-icons.md#native-exports-from-icon-composer) |
| Compare variants, overlays or reused sizes | [Proof commands and input format](references/proof.md) | [Teaching drawings](references/noise-icons/catalogue.json) |
| Judge icons beside real type, in a slot or selected | [Type specimen](references/proof.md#put-icons-beside-real-type) | [Worked examples](references/proof.md#worked-examples) |
| Trace sources, check accessibility or ship | [Registry and release](references/registry.md) | Confirm adoption in each consumer |
| Study NOISE Markings | [Size decisions](references/noise-icons/study.md) · [History tangent](references/noise-icons/study.md#history-at-every-size) | Rotor belongs to the identity system. Look up its application manifest separately. |

## Retrieve a section or record

Read directly by heading or run [the reader](scripts/read.mjs) from this folder with Node.js 20+. No arguments lists available references. A file alone lists headings or keys. Select a unique heading fragment, or walk JSON by key and array ID. Append `--list` to a JSON path to see only its child keys or IDs. Keep large catalogues and generated proofs out of the prompt.

```sh
node scripts/read.mjs drawing curves
node scripts/read.mjs apple-app-icons canvas
node scripts/read.mjs noise-icons/catalogue.json icons caret
```

For artwork, compare the actual size against trusted neighbours before enlarging. Keep proposed changes separate from approved and shipped drawings. Deliver the requested proof, the decision and any checks still open.
