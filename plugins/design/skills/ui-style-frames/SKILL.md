---
name: ui-style-frames
description: Compose standalone portfolio visuals, still and animated 1:1 tiles, and motion style frames from existing UI and brand artwork, or direct how those boards come to life. Use ui-showcase-bento for a single specimen sheet, explore-variants for competing directions and ui-interaction-dev for live UI behavior.
---

# UI style frames

Choose what the viewer should remember when the sequence ends. Give every frame one visual claim that can be understood with the captions hidden.

Match the deliverable to the brief. For a request about how existing frames could move, start with [Thinking in motion](references/motion.md#thinking-in-motion). A prose treatment can be the whole answer. For new visuals, work from the sources below.

## Choose the outputs

The tile exporter needs Node.js 22 or newer.

Honor the requested formats and count. For a portfolio series with open formats, pair each wide 16:9 composition with a 1:1 tile, both a still and a rendered loop. For square tiles alone, deliver the still and animation unless the user requests only one. A subject counts once across formats. For square work, read [Square tiles](references/tiles.md) for composition, export and review.

## Work from evidence

- Read the project's design guidance and inspect the actual marks, tokens, type, artwork masters and UI states available. Map each planned claim to a source. Preserve asset IDs and plate numbers independently of sequence order.
- Determine delivery surface, ratio, count and intended reading size from the request. If unspecified, choose and state practical defaults. Keep exploration, production and publication distinct. Deliver locally unless asked to publish.
- A UI frame needs a real state or a clearly identified simulation. Use public sample data. Respect platform themes, geometry and shipped behavior. Never manufacture a feature for a better composition.

## Plan the edit

If a worked example helps, choose the closest reference. Start with its contact sheet and inspect only the relevant boards. The stills and loops are for study. Build the result from the current project's own artwork, voice and interface.

- [Element Capture](references/element-capture/index.md) for [12 portfolio studies](references/element-capture/index.md#portfolio-sequence) and [six visual territories](references/element-capture/index.md#six-visual-territories), each with stills and loops in both ratios.
- [Maison](references/maison/index.md) for editorial type, narrative illustration and service journeys in four wide and square pairs.
- [NOISE](references/noise/index.md) for expressive marks, instrument controls and sound-inspired motion in twelve wide and square pairs.

Write a compact shot list. For each frame record the subject, source, job in the sequence, dominant silhouette, crop, shared anchor and intended transition. Pick one throughline, such as a selection moving from artwork to real UI, and vary scale, density or point of view. Avoid a run of interchangeable centered screens.

Choose a lead and its most different neighbor. Proof those two at thumbnail size before propagating a grid. Fix any rule that makes either one weak. A series may share a palette, edge rhythm or a repeated point of attention without repeating the layout.

- An artwork plate can bleed to the edge. Extend its pattern or recompose the source primitives to change ratios. Preserve circles, stroke weights and protected logo shapes.
- A product plate should show the decisive action and its consequence. Crop to keep the relevant control legible. Use a separate detail view when shrinking the whole screen would lose it.
- For a titled edition, place metadata beside the art at a stable alignment. Preserve a clean edition if requested. Keep navigation, timing and proof labels outside exported art.
- For motion-ready work, read [Motion handoff](references/motion.md) before deciding which elements need separate layers. A finished still must work without playback.

## Make and inspect

Use the highest-fidelity local source available. Preserve named vector groups or layered source where practical. Keep type editable when possible and document font dependencies. Reuse source controls and icons. Capture after fonts, images and intentional app states have settled.

Review the contact sheet in sequence and each export alone at its intended size. Check silhouettes, legibility, accidental tangencies, edge crops, contrast, geometry, hidden controls and inconsistent data. Compare adjacent frames in grayscale. Confirm that one meaningful change distinguishes each pair. Recompose failures in the source, render again and decode the actual exported files.

Deliver individual numbered files at the requested aspect ratio, an overview and the requested source formats. Include short alt text for public-facing frames. Report dimensions, assumptions, any simulated content and anything you could not verify. Preserve the user's existing masters.
