# Make native edits predictable

## Separate inspection from writing

1. Validate the input version, types, names, finite geometry, byte and pixel limits, nesting, asset references and supported content. Reject unusable data before creating a shell. Preserve intentionally transparent designs when valid. Keep legacy files and unknown diagnostic categories readable.
2. Inspect without touching the document. A preview is a projection. When the user changes parts or a name, validate the exact final payload again. Do not assume every valid draft is still valid after expansion.
3. Resolve fonts and assets once per distinct request. Retain the initiating page and relevant selection IDs. After awaits, verify the page, existence, selection and structural assumptions again. Recheck after reparenting where it matters. Target the original entity or cancel. Re-reading “whatever is selected now” can edit unrelated work.
4. Decide how to recover **before** writing. Newly created nodes can attach to the page immediately. Track each one before setting properties or appending it. Remove failed creations in reverse order, skip already removed nodes, and restore the valid prior selection when safe. Report incomplete recovery. For edits to existing nodes, retain original values, order and parent relationships or constrain the action to a safe subset. Removing new nodes cannot repair an overwritten layer.
5. Keep writes together. Select or reveal the result only when intended. Use [commitUndo](https://developers.figma.com/docs/plugins/api/properties/figma-commitundo/) to separate completed actions in a long-lived plugin. It creates a history boundary. It cannot undo a partial operation or guarantee atomicity. Check Undo in Desktop, including what happens to neighboring work.

## Preserve the next edit

**Names.** Prefer explicit names, accessible labels, visible headings and semantic roles, then a concise type fallback. Keep repeated names distinguishable in context. Use stable identity for targeting. Limit repair to structures the command recognizes. Avoid broad edits based on a matching name.

**Text.** Resolve available faces by family, weight and slant. Distinguish unavailable fonts from unloaded ones. Load the actual faces before changing characters or typography. For mixed text, check `figma.mixed` and use range font queries before changing runs. Deduplicate loads and disclose substitutions. Preserve line height, tracking, paragraph alignment and decoration. See [Working with Text](https://developers.figma.com/docs/plugins/working-with-text/).

**Sizing.** Decide which dimensions are fixed, measured or content-driven. Configure layout on the frame first. Attach children before applying parent-dependent sizing. Appending or resizing can override a previous decision. For natural one-line labels, set `textAutoResize = 'WIDTH_AND_HEIGHT'` after attachment. For wrapped paragraphs preserve width and use `'HEIGHT'`. Check overflow at actual font metrics.

**Auto Layout.** Convert only when direction, padding, spacing, alignment and resizing can represent the source. Keep irregular or overlapping elements positioned explicitly. Decide whether insets already include the stroke. A border already counted in padding must not expand the frame again. Hug small badges, preserve fixed peers, and use Fill only when the parent can resolve that axis. Avoid a Hug parent depending solely on a Fill child. In regular frames use constraints for genuinely anchored children. Resize the parent and delete a child to test behavior.

**Paint and media.** Resize before applying individual corners. Preserve fill alpha independently from whole-node opacity. Carry clipping deliberately. Represent a background as a paint under editable children. Reuse decoded assets. Check SVG safety and limits before preview and creation. When importing with `createNodeFromSvg`, inspect the resulting hierarchy, reject unusable results and include created descendants in final counts. Preserve useful editable parts when an effect cannot transfer. Report substitutions, rasterization and omissions separately.

## Apply a variables export

For `design:ui-colors`, check `references/system.md` under Figma for the authoritative JSON shape. Treat its stable keys as source identifiers. Map collections, modes and variables to their actual Figma IDs. Resolve aliases only after indexing their targets. Detect missing references, cycles, wrong types and name collisions before writing. Preserve aliases when possible and disclose flattening. Preview the diff and repeat the import to check that existing variables update without duplicates. A generated JSON file alone does not establish that a document changed.

## Report what actually changed

Count the built hierarchy after creation. A frame can contribute to both the image-fill count and Auto Layout count. Distinguish overlapping property counts from a total number of nodes. Keep source diagnostics separate from conversion results. Group similar notes with the affected layer and the remedy. Include unfamiliar notes in a fallback group. Keep the next action available without scrolling through every warning.
