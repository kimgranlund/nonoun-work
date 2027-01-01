---
name: ui-iconographer
description: Draw, audit and document custom UI icon families and Apple app icons. Use for SVG glyphs, optical sizing, grids, uneven weight, Bézier curves, icon spacing against type, proof sheets, registries and Icon Composer layers. Route brand strategy, stock icon lookup and button behaviour alone elsewhere.
---

# UI Iconographer

Start with the reader’s task and the smallest real placement. Use the project’s approved family, then role, size, state and documented exception. For a new family, mark assumptions and propose a reference row before extending the set.

**Draw new UI icons on a [32 × 32 construction grid](references/grid-and-size.md#default-grid).** Start at (0, 0) with a 32-unit square and step 1. Keep that grid across detail tiers. Fit the ink to each actual size. Preserve existing family contracts and platform app icon templates.

## Read one route first

Start with one route. Follow another link for a missing decision. For reviews, report findings without editing the product.

| Task | Start here | Retrieve if needed |
|---|---|---|
| Add or audit a glyph | [Workflow](references/workflow.md) · [Decide before drawing](references/workflow.md#decide-what-to-change) | [Drawing brief](references/brief.template.md) |
| Define a kit, style, projection, angles, motion or axes | [Family and taxonomy](references/family.md) | [Starter record](references/family.template.json) · [Worked record](references/noise-icons/family.example.json) |
| Fit type, curves, [stroke junctions](references/drawing.md#stroke-junctions), counters, weight or pixels | [Drawing](references/drawing.md) | [Size a master](references/drawing.md#size-a-master-for-a-real-slot) |
| Choose detail, grid, keylines or size boundaries | [Grid and optical size](references/grid-and-size.md) | [Eight radio drawings](references/radio.svg) · run `node scripts/grid-study.mjs > /tmp/radio.html` |
| Draw an Apple app icon | [Platform canvas, masks, layers and delivery](references/apple-app-icons.md) | [Native Icon Composer exports](references/apple-app-icons.md#native-exports-from-icon-composer) |
| Proof a new set or compare variants | [Start a catalogue](references/proof.md#catalogue-format-and-construction-guides) · [Proof commands](references/proof.md) | [Teaching drawings](references/noise-icons/catalogue.json) |
| Judge icons beside real type, in a slot or selected | [Type specimen](references/proof.md#put-icons-beside-real-type) | [Worked examples](references/proof.md#worked-examples) |
| Trace sources, check accessibility or ship | [Registry and release](references/registry.md) | Confirm adoption in each consumer |
| Study NOISE Markings | [Size decisions](references/noise-icons/study.md) · [History tangent](references/noise-icons/study.md#history-at-every-size) | Rotor belongs to the identity system. Look up its application manifest separately. |

## Retrieve a section or record

Run scripts from this folder with Node.js 22+. [The reader](scripts/read.mjs) lists references with no arguments, headings or keys with a file alone. Select a unique heading fragment, or walk JSON by key and array ID. Append `--list` for child keys or IDs. Keep large catalogues and generated proofs out of the prompt.

```sh
node scripts/read.mjs drawing curves
node scripts/read.mjs apple-app-icons canvas
node scripts/read.mjs noise-icons/catalogue.json icons caret
```

For artwork, compare the actual size against trusted neighbours before enlarging. Keep proposed changes separate from approved and shipped drawings. Deliver the requested proof, the decision and any checks still open.
