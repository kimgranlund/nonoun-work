# On-page UI

## Keep the host usable

- Make mounting idempotent. Define whether a second invocation toggles, focuses or replaces the session. If injection fails before a panel exists, use an action badge and title or an extension-owned surface with a recovery step. Test a restricted page and then a supported one.
- Keep the host out of normal flow. Consider a manual popover for the top layer. A closed shadow root limits styling collisions and an isolated world separates scripts. The shared DOM remains under the site's control. Reset inherited direction, font, sizing, foreground and background deliberately. Test inherited custom properties, hostile CSS, page zoom, sticky headers, fullscreen and narrow viewports.
- While picking, shield the page from unintended input. Use `elementsFromPoint` beneath the shield, exclude extension hosts and descend into accessible shadow roots. Keep the shield in place during the click. Confirm the page's underlying button received zero clicks. Treat inaccessible frames and closed roots as explicit boundaries.
- Give each session one disposal path. Remove the shield, listeners, observers, timers, pending messages, temporary URLs and nodes on close, navigation, failed mount or replacement. Restore focus only to a still-connected target. Minimize releases input and retains a reachable restore control. Clamp dragged positions after a resize.

## Keep the next target still

Use the project's tokens for type, geometry, state colors, spacing, elevation and motion. Start with the smallest host width and longest translated label. Let flexible columns shrink (`minmax(0, 1fr)` or `min-width: 0`). Truncate identifiers with a keyboard-accessible way to read the full value. Keep dimensions and the next action visible. Reuse a status line so progress or success cannot move the pointer target.

Give icon buttons accessible names, visible focus and generous targets. Keep a predictable tab order. Scope arrows to selection mode and let text fields, menus and sliders handle their own keys. Escape dismisses the innermost transient UI first. Announce status once without stealing focus. Test contrast, dark and light hosts, disabled controls and reduced motion. Clear a timed confirmation only if it still belongs to the current action.

## Proof at native size

Measure actual button bounds before and after a long label, permission prompt, error and confirmation. Check focus return, cursor hit targets, keyboard-only use, scroll and re-entry. Compare computed tokens to the component reference. Generate optical sizes for the toolbar from vector masters and simplify the smallest drawing. Inspect the loaded icon on the toolbar and extension management card separately at multiple densities. A sharp source image alone cannot prove which asset Chrome chose. See [Element Capture](element-capture.md) for concrete dimensions.
