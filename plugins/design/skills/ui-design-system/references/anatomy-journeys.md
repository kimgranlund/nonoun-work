# From one part to a complete journey

Start with the project's own browser checks. Add only missing cases. With an existing Playwright page import `anatomy`, `gutter` and `journey` from `scripts/journey.mjs` in this skill. The helpers need no peer skill or browser installation of their own.

## Show the boundary

1. Render the actual component and an inert, non-focusable enlargement of the same state. Make the single source of content and tokens explicit. Wait for fonts and layout. Measure the untransformed original. Scale the overlay coordinates, keep labels in original CSS pixels and include a text equivalent.
2. For an inline icon followed by text, call `await anatomy(button)`. Pass selectors if the children differ from `svg` and `span`. Inspect glyph, edge-to-edge gap, logical padding, component margin, alignment, type and corners separately. With the icon hidden, `gap` is the space it left behind. This assumes horizontal writing and an unscaled control. Check default, hover, focus, pressed and disabled states where supported. Switch to a longer label. Hide the icon, verify zero gap and unchanged padding, restore and repeat.
3. Place the control in a two-item layout beside real content. Compare `await gutter(grid)` with the label. Measure stretching grid wrappers without margins or transforms, keeping the button margin inside its wrapper. At the stacking breakpoint change from inline to block measurement. With non-stretch alignment, compare the actual track edges and computed row or column gap separately. Check a narrow screen and enlarged text.
4. Change one token. Follow its consumers through component, row, product and brand application. Then switch a whole customer identity, including type and artwork when allowed. Record the expected fixed surfaces (e.g. global navigation) and verify they stay fixed. Compare preview, displayed rule and a fresh download for default and full themes. Load the download in a clean consumer with declared dependencies. Restore defaults and repeat. Describe excerpts and simulations accurately.

## Follow the same person across pages

Run in fresh narrow and wide contexts for both input modes. Restrict navigation to authorized test destinations. Map every entry, alternate route and return link. Define what persists, what is local and what reset clears. Keep a second query parameter as a witness. Use a concrete rendered effect, such as the selected edition's actual button color, in addition to URL and control assertions.

```js
const keep = { edition: 'blue', day: 'sat' }
const pressed = ['[data-choice=blue]']
await journey(page, 'keyboard', [
  { action: '[data-choice=blue]', pressed, query: keep },
  { action: '#inspect', path: '/parts', hash: '#row', query: keep, pressed,
    rendered: [{ selector: '#sample', property: 'background-color', value: 'rgb(71, 101, 238)' }] },
  { action: '#back', path: '/poster', hash: '#idea', query: keep, pressed, check: verifyPoster },
  { action: 'reload', query: keep, pressed, check: verifyPoster },
  { action: '#reset', query: { ...keep, edition: null }, check: verifyDefault }
])
```

Take expected values from a known reference. A URL can change before the component repaints. Each optional `rendered` assertion checks a visible element for the expected computed CSS value on two consecutive animation frames (default timeout 3000 ms per check). Use a CSS property name such as `background-color`. This samples the result. A value that was already right before the action, or a URL that already matched, proves nothing about that action: choose an edition whose value changes, and start a link's step from another page. Name every query parameter that must survive, since one you leave out is not checked. `pressed` checks only the choices you name, so use `check` to confirm that no other one is pressed. To judge a transition or flash, inspect the intervening frames separately.

To repeat a journey on a running site, put its steps in a file and run `node scripts/run-journey.mjs <project with Playwright> <plan.json> [chromium|firefox|webkit]` from this skill folder. The plan has `url`, `steps` as above without `check`, and optional `widths`. It runs both input modes and refuses to leave the site's origin. Run it only where you are allowed to test.

Use `ready` for a destination selector when navigation is asynchronous. Focus plus Enter (or `key`) checks activation. Test sequential Tab order separately. List routes and engines actually run, missing or omitted paths and any new failures. For a negative control, remove the edition from just one return link. Confirm that step fails and passes after repair.

## Change one relationship at a time

Hold the label and icon constant. Compare the same button at two heights, then change layout density alone. Measure the inline distance from the icon box to the label and the distance to the next button separately. Check both reading directions. Clear a local override and change the parent again to prove inheritance.
