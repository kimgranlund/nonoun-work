# UI and messages

## Trace a complete round trip

Read Figma's [UI messaging instructions](https://developers.figma.com/docs/plugins/creating-ui/) and [showUI options](https://developers.figma.com/docs/plugins/api/properties/figma-showui/). Confirm the editor, actual frame tree, origin, sandbox flags and event source with the loaded build. Distinguish the API bridge from ordinary web messaging.

| Direction | Sender | Receiver |
| --- | --- | --- |
| Bundled UI → plugin | `parent.postMessage({ pluginMessage: request }, '*')` using the bundled host convention | `figma.ui.onmessage` receives the unwrapped request |
| Plugin → UI | `figma.ui.postMessage(reply)` | Read `event.data.pluginMessage` after checking source and origin |

For externally hosted UI, follow Figma's separate plugin-ID and target-origin guidance. Use exact target origins where addressable. The wildcard above is scoped to the bundled bridge. Do not copy it into arbitrary web messaging. A sibling, lookalike domain or arbitrary ancestor is never sufficient authority. An opaque origin alone proves nothing.

**Reproduce both frame trees.** A direct preview can reply from the parent. Element Capture Desktop received a reply from the top editor above an intermediate sandbox. Its parent-only check left Review waiting. The starter accepts the parent or top only at the observed exact Figma origin. Validate the real host relationship for your target before adding any other sender. For generic origin, replay and teardown fixtures, see `dev-tools:chrome-extension` → `references/embedded-frames.md` if installed.

## Make requests recoverable

- Discriminate request and reply variants at runtime, including the success and failure payloads. Cap input before parsing. Validate numeric limits, array sizes, asset references and operation-specific fields. Only clear pending state after a valid matching terminal response.
- Prefer one outstanding mutation with a request ID. Treat selection, resize and theme changes as separate events. Reject duplicates, wrong variants and stale replies. Release busy state on known failure. Preserve drafts and return focus. A timeout after dispatch can mean a committed write. Check the document before replaying it.
- Limit logging to synthetic IDs, phases and stable error categories. Handle errors across JavaScript realms. Extract safe properties, then translate to actionable text without echoing arbitrary document data.

## Design for a small host

Map `themeColors: true` and Figma color variables onto shared semantic roles. Set background and foreground together and check the real light and dark host. Leave the native title bar to Figma. A development glyph can differ from the published icon. Give instruction popovers an accessible name, Escape dismissal and focus return. Make resize keyboard-operable. Reject non-finite sizes and clamp at the runtime boundary.

Keep the next action stationary at the narrowest size, with long names and localized errors. Scroll content separately from the action row. Support keyboard tab navigation and a visible focus indicator. Keep the presentation state independent of imported values.

For importers, offer a sample only in an empty state. Send sample, paste and file through the same validation path. Show a preview, layer hierarchy, inclusion controls and conversion notes when useful. Preserve the root, source order and all referenced assets for the chosen subset. Disable an empty import. Resizing, panning, zoom and preview backgrounds must leave the serialized selection unchanged. Clear sensitive input on replacement or success. Show contextual commands only when the current selection qualifies. Recheck eligibility before writing.
