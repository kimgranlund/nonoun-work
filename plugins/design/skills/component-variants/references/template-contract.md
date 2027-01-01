# Standalone review integration contract

## Author the component; build the shell

The maintained `assets/review.html`, `assets/shell.css` and `assets/review-support.mjs` own the review interface. Create a source directory with `review.mjs` and local preview documents/assets. From the skill folder build to a fresh sibling of the source:

```sh
node scripts/build.mjs SOURCE_DIRECTORY NEW_OUTPUT_DIRECTORY
```

Serve output over local HTTP. The builder copies source files without changing them, supplies `index.html` and the byte-for-byte helper, and supplies `preview.css`. Those three names are reserved at source-root level. Do not copy unrelated project files into the source directory. Keep source/output separate; earlier artifacts are never overwritten.

Save this as `review.mjs`. Keep `context` callable even without shared facts (`context: () => ({})`), or the export reports an unsupported context.

```js
export default {
  id: 'order', revision: 1, title: 'Order button',
  brief: 'How much should the button say?',
  baseline: 'Local demo, one rye loaf at $4, native controls.',
  context: () => ({stateModel: 'independent'}),
  variants: [
    {id: 'A', name: 'Order', rationale: 'Short action.', tradeoff: 'Relies on context.', src: './A.html'},
    {id: 'B', name: 'Order rye', rationale: 'Names the loaf.', tradeoff: 'Price separate.', src: './B.html'},
    {id: 'C', name: 'Order rye for $4', rationale: 'Confirms cost.', tradeoff: 'Needs space.', src: './C.html'}
  ]
};
```

Save this preview as `A.html`, `B.html` and `C.html` beside `review.mjs`, replacing the button text with the matching `name`. The builder supplies both imports. Nested previews need paths back to the output root.

```html
<!doctype html>
<meta charset="utf-8">
<title>Demo bakery</title>
<link rel="stylesheet" href="./preview.css">
<style>:root { color-scheme: light dark }</style>
<p>Rye loaf, $4</p>
<button>Order</button> <output>Simulation only</output>
<script type="module">
import {registerPreview} from './review-support.mjs';
const element = document.querySelector('button');
let orders = 0;
element.onclick = () => document.querySelector('output').textContent = 'Demo orders: ' + (++orders);
registerPreview({element, readState: () => ({orders})});
</script>
```

Use the component's own tokens and assets. Keep `preview.css` for box sizing, hidden elements and hidden scrollbar chrome while preserving scrolling. For overlays use `get element() { return dialog.open ? dialog : triggerSurface; }` and include open state and requested width in `readState()`.

The shell accepts an API already exposed at frame load, or waits up to 10 seconds for `registerPreview`. A timeout reports failed startup; it never invents state. The whole saved draft is on the page before the first preview loads. A variant's notes stay read-only until that preview registers, and the shared direction until all have. After a failure the other variants still work, the draft is kept, and a reload retries. `element` must already exist and `readState` must be synchronous. Static local imports and HTML asset paths are checked at build time; computed URLs still require a browser check.

The helper sets the preview root's `color-scheme` and calls optional `setTheme` with resolved `light` or `dark`. System follows OS changes; manual choices override both shell and frames. A CSS `prefers-color-scheme` query still describes the OS: use scheme-aware tokens or the callback for explicit overrides. Open standalone starts a separate instance using the preview's own defaults; it does not transfer live state or feedback.

Previews fit body content automatically; avoid viewport-relative body heights. An optional finite positive `previewHeight` sets a minimum, not a fixed viewport; inspect scrolling rather than hiding overflow to make it pass. Dialogs stay inside their frame, so also test Open standalone when full-page modality matters. Preview width controls belong to the component document and must change the component being measured. No parent styles or shell kit CSS are injected into previews. Same-origin frames are trusted local code, not a security sandbox.

## Shared behavior and context

One review per shell, initialized once. `initReview` retains legacy `mount(container)` support for same-document hosts; the standalone route uses `src` for isolation. Do not replace generated preference or note controls. Required shell IDs remain `theme`, `variants`, `combine`, `clear`, `copy`, `show`, `status`, `export`.

The component owns selection, keyboard behavior, focus and reset. `element` is the actual measurable component or open overlay, never the iframe. Width is the border box, including padding and borders, clamped to its viewport. `readState()` is synchronous and returns current facts in the [portable representation](#portable-facts). An open export rereads them in the animation frame after a user event. For state that changes later than that, or without a user event, dispatch `reviewstatechange` on the preview document so an open export refreshes. Live facts are always reread when exporting or editing notes.

The helper owns preferences, feedback persistence and snapshots. Notes retain their edit-time context; export separately includes current context. A dismissed overlay is closed by the time a note is typed. Use Part or state to describe an earlier view; do not substitute historical facts for live state. Component state is not persisted by the shell.

## Portable facts

The helper converts what `context()` and `readState()` return once, before it stores or exports it, so a note's context, the draft and the exported text hold the same data. Strings, booleans, finite numbers, null, arrays and plain objects stay as they are, at any depth.

| Returned value | Exported as |
|---|---|
| `Set` | array of its items |
| `Map` | array of `[key, value]` pairs |
| valid `Date` | ISO 8601 text |
| function, `undefined`, symbol, `BigInt`, `NaN`, infinity, DOM node, other object type, circular reference | `{"unsupported": reason, "at": "B: state.tree.parent"}` |
| `readState()` or `context()` that throws | the same shape, with the error as the reason |

`at` names the variant and the field (`review: context` for shared facts). Nothing is dropped silently and the reviewer's text is saved either way; fix the preview when a diagnostic appears. A `Set` and an array export alike, so when the difference matters, name the field for it. Returning an array of IDs yourself keeps the export plain:

```js
const sends = new Set(['noise/1']);
registerPreview({element, readState: () => ({sends: [...sends]})}); // "state":{"sends":["noise/1"]}
```

## Kit and geometry

The shell's kit ships inside this skill. `scripts/kit.mjs` embeds `assets/kit/` (colour and type tokens, one hash-checked IBM Plex Mono face) and compiles `review.html` (class normalization and the native select wrapper). `scripts/geometry.mjs` generates the shell's geometry custom properties at build time from `scripts/derive.mjs --json` (a generated copy of ui-geometry's calculator) with pinned dials; run it alone to print them. Lengths are never hand-typed. `build.mjs` rejects any `var(--name)` in `shell.css` that the kit does not declare. Review feedback semantics and shell-specific styling remain owned here.

Run `node scripts/check-build.mjs` for build/dependency/preservation guards; it also fails the build with `scripts/derive.mjs` or the vendored kit removed. With a local Playwright project that has Chromium, `node scripts/check-build.mjs <project> [419|420|421|437|1406]...` also runs the helper's browser cases offline (all of them by default): draft restoration, open export freshness, popup visibility, portable facts and the button example’s copied feedback, each with a negative control. They test the helper, not your review; its rendered checks remain separate. Generation never installs packages or copies compatibility files.

## Integration proof

Check each frame loads and exposes its API, then exercise actual component actions and Show feedback text by pointer and keyboard. Check both themes, narrow component and browser widths, note retention, snapshot versus current context, and clipboard success or selectable fallback. Compare preview computed styles with its standalone page to verify isolation. Inspect actual renders; source parity and kit identity do not prove usability. Report failed prerequisites and unexecuted checks separately.

For native modal focus order or ambiguous native-select keyboard results, use the targeted [native-control checks](native-control-checks.md). Classify programmatic value setters, `selectOption`, and dispatched events as **synchronization probes**, excluded from operability measurements; keep their narrower state-sync results.

## Popup visibility smoke

Execute `checkPopupVisibility` from the supplied helper against the actual generated popup during browser verification, and save its results for the exercised actions. Importing it, testing a separate fixture, or inspecting state flags is not evidence that the component passed. A verification-only observer may record results after real events without changing component state. After real pointer activation and a rendering frame, call `checkPopupVisibility({trigger, popup, open: true})`. After Escape, call it with `open: false` and verify focus returned to the trigger. Repeat with a no-results query, then reopen. It measures rendering (geometry and the CSS of the popup and its ancestors), not the `hidden` flag, so a menu that a stronger `display` rule still paints after Escape fails. It throws if the expected state, `aria-expanded` and rendering disagree, or an open surface is entirely outside the viewport. Also inspect clipping and usable controls; this small assertion does not prove accessibility or unobscured hit targets. Do not call component show/hide functions to simulate activation.

`previewHeight` is a minimum. The shared shell grows to fit document content and the registered component surface, avoiding a fixed-height iframe scrollbar. Keep preview body height content-driven (no `100vh` or percentage-height dependency on the growing frame). For ordinary pickers, only the results list should have a bounded scrolling region; chips and preview cards grow naturally. Explicit viewport-dependent modal behavior should be tested through Open standalone.
