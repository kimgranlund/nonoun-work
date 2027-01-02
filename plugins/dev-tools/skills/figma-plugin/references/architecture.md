# Start with the executable boundary

## Choose the smallest plugin

A one-shot selection command can read the selection, validate the entire target set, apply one intentional change and [close](https://developers.figma.com/docs/plugins/api/properties/figma-closeplugin/). Return immediately after closing. A persistent UI earns its place when a person needs a preview, options, file input or repeated operations. Choose editor types, capabilities, permissions and allowed domains from reachable behavior.

| Boundary | Owner | Common failure |
| --- | --- | --- |
| Registration | Manifest and exact folder loaded by Desktop | A stale development copy shadows new code |
| Main sandbox | Plugin API, page, selection, fonts, node edits and Undo | Browser-only globals or unsupported syntax reach the sandbox |
| UI iframe | Browser APIs, draft, accessible controls, preview and explicit user gesture | A preview silently changes the outgoing values |
| Shared model | Versioned data, message variants, validation, limits and diagnostics | Two builds disagree on fields, asset references or error meanings |

Use the [manifest contract](https://developers.figma.com/docs/plugins/manifest/) and [execution model](https://developers.figma.com/docs/plugins/how-plugins-run/). For new plugins set `documentAccess` to `dynamic-page`. Prefer the current page or explicit scope. Use asynchronous lookups such as `getNodeByIdAsync` and handle missing or removed nodes. Use `setCurrentPageAsync` only for an intended page change. Load additional pages only when necessary. Explain cost and allow cancellation before whole-file work.

For an offline tool declare `networkAccess.allowedDomains` as `["none"]`. For connected features, inventory each request, the data that leaves, its destination, reason and retention. Review development exceptions separately. Keep secrets out of bundles, client storage, diagnostics and support links. Store only necessary preferences. Treat document metadata and client storage as distinct lifetimes. Never upload a design to debug a local issue without authorization.

## Start from Editable Label

1. Copy the entire [starter directory](../templates/editable-label/) to a fresh development folder. It contains a [development manifest](../templates/editable-label/manifest.json), [main code](../templates/editable-label/code.js) and a [self-contained UI](../templates/editable-label/ui.html). No build command, network request or existing Community ID is needed for this example.
2. Inspect the copied manifest. An unassigned ID is expected for this template. For a command without UI, skip to [Rename selected rectangles](#rename-selected-rectangles). Native checks need Figma Desktop, an account and a disposable Design file. Import the manifest from the development plugins menu. If creating through [Figma's new-plugin flow](https://developers.figma.com/docs/plugins/plugin-quickstart-guide/), retain the ID Figma assigns and point the generated manifest to the copied files. Never copy another product's ID.
3. In a disposable Design file, run the plugin, enter a short label and choose **Create label**. Expect one selected horizontal Auto Layout frame with editable Inter text, 12 px horizontal and 8 px vertical padding. Try a longer label. Verify its frame hugs the text. Check Undo immediately after a fresh creation, before editing it. Closing the UI without creating must leave no layers.
4. Replace the sample behavior with the smallest complete user task. The example adds new nodes. It intentionally does not implement a general-purpose rollback for existing nodes, a rich text importer or persistent deduplication across restarts.

## Rename selected rectangles

In the copy, change the manifest name to `Rename tiles`, remove the `ui` field and replace all of `code.js` with this block. Keep `main` and the offline network policy. This command numbers unlocked rectangles in selection array order, without changing text or opening a panel.

```js
function rename() {
  const nodes = figma.currentPage.selection
  if (!nodes.length || nodes.some(n => n.removed || n.locked || n.type !== 'RECTANGLE')) {
    return figma.closePlugin('Select unlocked rectangles')
  }
  const names = nodes.map(n => n.name)
  let i = 0
  try {
    for (; i < nodes.length; i++) nodes[i].name = 'Tile ' + (i + 1)
  } catch (error) {
    let restored = true
    for (; i >= 0; i--) {
      try { nodes[i].name = names[i] } catch (failure) { restored = false }
    }
    return figma.closePlugin(restored ? 'Restored original names' : 'Check layers for partial changes')
  }
  figma.closePlugin('Renamed ' + nodes.length)
}
rename()
```

Run [the offline checks](verification.md#run-the-examples) from the skill folder. The rename test runs this block against mock nodes. Inspect the copied manifest separately and expect only manifest and main entries. In Desktop, register as above, select two rectangles and run once. Expect Tile 1 and Tile 2, an unchanged unselected layer and one Undo restoring both names. Include a text layer in the selection and expect no changes.

## Make the build reproducible

Keep main and UI TypeScript environments separate. Use the project's pinned Plugin API typings for the runtime and DOM types for the iframe. Share plain models. Avoid accidental DOM, Node and bundler globals in the sandbox. Check the emitted JS against the host. Figma's manifest `api` is independent of the installed typings version and Community release identifier.

Bundle the runtime and UI independently with the existing toolchain. Element Capture emits an IIFE for each, inlines the UI script and shared CSS once, and checks generated `code.js` and `ui.html` for drift. Edit the source template. Inspect emitted entries and compare hashes with the registered folder and archive before diagnosing surprising behavior. For multiple named UIs, verify each resource and the command that opens it.
