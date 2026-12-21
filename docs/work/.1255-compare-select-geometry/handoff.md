---
id: T-1255
issue: 605
title: "bug: explore-variants: Inset Compare select carets"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1255-t1255
worktree: ../nonoun-work.worktrees/T-1255-t1255
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal

Give the Compare toolbar consistent control geometry. The selected value, the dropdown arrow and the edge of the field should have distinct space at every width. Keep the browser’s native select interaction.

## Context

The reported dark toolbar shows Round · 3, Verdict · All, Fit to width and Width · 390 px. The chevrons nearly touch the trailing corners. This affects the built-in filters and the copies of page controls. Reproduced on `9807f128` in Chromium and WebKit at 2×. The dialog still works, but its selects render inconsistently across engines.

Work under `plugins/design/skills/explore-variants/`. The Compare-specific rules in `assets/feedback.css` and markup in `assets/feedback.js` live outside the generated page-kit blocks. Apply `ui-geometry/references/equations.md` §4, including its native select rule.

## Repro

1. From a clean checkout, run `cd plugins/design/skills/explore-variants`.
2. Run `d=$(mktemp -d) && cp scripts/check.page.html "$d/compare.html"`.
3. Add `<label for="device">Width</label><select id="device" data-fb-control="device"><option>390 px</option><option>768 px</option></select>` inside the fixture’s main element before the existing controls.
4. Run `node scripts/inline.mjs "$d/compare.html"`.
5. Open the resulting file in Chromium or WebKit.
6. Open Compare and inspect Moment, Round, Verdict and the copied Width control beside Fit to width.

## Expected

Keep 13 px type, 28 px controls and the existing 8 px corner radius. Use the standard preset at n = 13 with a borderless control. Reproduce the dimensions with `node ../ui-geometry/scripts/derive.mjs --preset standard --n 13`.

| Measure | Rule | CSS px |
| --- | --- | ---: |
| Inset | I | 5 |
| Icon slot | S | 18 |
| Control height | S + 2I | 28 |
| Text edge | 2I | 10 |
| Caret center from trailing edge | I + S/2 | 14 |
| End padding | caret inset + S + I | 28 |

## Actual

The rule for `.fb-cmp-head select` sets `padding: 0 8px` with native appearance. Chromium computed 8 px end padding, WebKit computed 0 px. Neither reserves a slot for the arrow. Fit to width uses a separate 12 px text inset.

## Acceptance criteria

Run `node scripts/check.mjs "$PW" chromium,webkit` from the skill directory for every criterion. Set `PW` to a local project with Playwright and both browsers.

- [ ] **Geometry.** All three filters and a mirrored Width select have the dimensions above and align with Fit to width. Changing the caret inset from 5 to 8 px moves the caret center from 14 to 17 px and end padding from 28 to 31 px without changing height. Freeze just the padding as a negative control.
- [ ] **Responsive layout.** At 390 px, short and long values clear the caret in both directions. The header wraps without horizontal overflow. A physical right-only offset must fail in RTL.
- [ ] **Native behavior.** Hit testing over the caret reaches the labeled select. Focus, disabled state, mirrored selection, filters and Escape still work. Show one indicator in forced colors on supported engines. A decorative icon intercepting pointer events must fail.
- [ ] **Isolation.** The original controls in the page, variant content, feedback JSON and shared page-kit blocks stay unchanged. The existing checks for mirrored inputs, dialog close and repeat inlining stay green.

## Implementation plan

1. **L1 · Capture the regression.** Extend `scripts/check.mjs` with a local Width fixture and geometry assertions. Confirm the new case fails on the original assets in both engines.
2. **L2 · Apply UI Geometry.** Share header control dimensions. After copying page controls, give each single-choice dropdown a non-interactive, decorative trailing caret. Keep the native select and its event listeners. Derive logical positioning and end padding from the same scoped variable. Restore native appearance in forced colors.
3. **L1 · Verify.** Run both engines and the negative controls. Check light and dark examples, narrow wrapping, keyboard focus and the copied control’s round trip. Include a before/after crop in the review.

## Constraints

Keep the change local to Compare. No replacement listbox, new dependencies, theme changes or edits to previously exported user pages. Verification is local. The candidate patch below is based on `9807f128` and needs review before landing.

## Local verification

The new toolbar case failed on the original assets in both engines. The full suite passed with the patch in Chromium and WebKit (68 positive runs, 60 expected negative runs and the inliner check). Additional local mutations replacing logical positioning with a physical right offset and allowing the icon to intercept pointer events both failed in both engines.

<details>
<summary>Candidate patch for review against 9807f128</summary>

Copy the diff into a file, inspect it and run `git apply --check` from the repository root before applying. Repeat the checks against the integration branch.

```diff
diff --git a/plugins/design/skills/explore-variants/assets/feedback.css b/plugins/design/skills/explore-variants/assets/feedback.css
index 8387bad..9a56de7 100644
--- a/plugins/design/skills/explore-variants/assets/feedback.css
+++ b/plugins/design/skills/explore-variants/assets/feedback.css
@@ -56,11 +56,32 @@
 .fb-cmp-tools { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; min-width: 0; min-height: 28px; }
 .fb-cmp-head h2 { margin: 0; font-size: 17px; }
 .fb-cmp-head label { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; color: var(--fb-muted, var(--muted)); }
-.fb-cmp-head select { font: inherit; font-size: 13px; line-height: 28px; height: 28px; padding: 0 8px; border: 0; border-radius: 8px; background: var(--fb-fill, var(--fill)); color: var(--fb-ink, var(--ink)); }
+/* ui-geometry standard at 13px. A 28px control holds an 18px slot and two 5px insets. */
+.fb-cmp-head { --fb-slot: 18px; --fb-inset: 5px; --fb-control: calc(var(--fb-slot) + 2 * var(--fb-inset)); --fb-text-edge: calc(2 * var(--fb-inset)); }
+.fb-cmp-head button { line-height: var(--fb-control); padding-inline: var(--fb-text-edge); }
+.fb-cmp-tools label { min-width: 0; max-width: 100%; }
+.fb-cmp-select { position: relative; display: inline-grid; min-width: 0; grid-template-columns: minmax(0, 1fr); }
+.fb-cmp-select select {
+  appearance: none; box-sizing: border-box; width: 100%; min-width: 0; text-overflow: ellipsis;
+  font: inherit; font-size: 13px; line-height: var(--fb-slot); height: var(--fb-control);
+  padding: 0; padding-inline-start: var(--fb-text-edge);
+  padding-inline-end: calc(var(--fb-caret-inset, var(--fb-inset)) + var(--fb-slot) + var(--fb-inset));
+  border: 0; border-radius: 8px; background: var(--fb-fill, var(--fill)); color: var(--fb-ink, var(--ink));
+}
+.fb-cmp-select svg {
+  position: absolute; pointer-events: none; inset-block-start: var(--fb-inset);
+  inset-inline-end: var(--fb-caret-inset, var(--fb-inset)); width: var(--fb-slot); height: var(--fb-slot);
+  color: var(--fb-ink, var(--ink));
+}
+.fb-cmp-select select:disabled + svg { opacity: .5; }
+@media (forced-colors: active) {
+  .fb-cmp-select select { appearance: auto; padding-inline-end: var(--fb-inset); }
+  .fb-cmp-select svg { display: none; }
+}
 .fb-cmp-head input[type=range] { width: 140px; accent-color: var(--fb-focus, var(--focus)); }
 .fb-cmp-controls { display: contents; }
 .fb-cmp-group { display: inline-flex; gap: 4px; }
-.fb-cmp-head .fb-cmp-close { grid-column: 2; grid-row: 1; display: grid; place-items: center; width: 28px; height: 28px; padding: 0; }
+.fb-cmp-head .fb-cmp-close { grid-column: 2; grid-row: 1; display: grid; place-items: center; width: var(--fb-control); height: var(--fb-control); padding: 0; }
 .fb-cmp-count { margin: 0; max-width: none; padding: 0 16px 8px; font-size: 13px; color: var(--fb-muted, var(--muted)); }
 .fb-cmp-track { display: flex; align-items: flex-start; gap: 16px; overflow: auto; padding: 4px 16px 16px; scroll-snap-type: x proximity; scroll-padding-inline: 16px; overscroll-behavior: contain; }
 .fb-cmp-card { flex: 0 0 auto; display: grid; gap: 8px; max-width: calc(100vw - 64px); scroll-snap-align: start; }
diff --git a/plugins/design/skills/explore-variants/assets/feedback.js b/plugins/design/skills/explore-variants/assets/feedback.js
index d494643..fb00c6a 100644
--- a/plugins/design/skills/explore-variants/assets/feedback.js
+++ b/plugins/design/skills/explore-variants/assets/feedback.js
@@ -466,6 +466,17 @@
     mirror.appendChild(wrap);
   });
 
+  // Keep the native controls and their listeners, including the mirrored page selects.
+  dlg.querySelectorAll('.fb-cmp-tools select').forEach((select) => {
+    if (select.multiple || select.size > 1) return;
+    const box = document.createElement('span');
+    box.className = 'fb-cmp-select';
+    if (select.dir) box.dir = select.dir;
+    box.innerHTML = '<svg viewBox="0 0 18 18" aria-hidden="true" focusable="false"><path d="M5 7l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';
+    select.replaceWith(box);
+    box.prepend(select);
+  });
+
   let opener = null;
   function openCompare(moment, id) {
     if (dlg.open) return;
diff --git a/plugins/design/skills/explore-variants/scripts/check.mjs b/plugins/design/skills/explore-variants/scripts/check.mjs
index 9deae3f..9c9ea7f 100644
--- a/plugins/design/skills/explore-variants/scripts/check.mjs
+++ b/plugins/design/skills/explore-variants/scripts/check.mjs
@@ -221,6 +221,44 @@ const builtCheck = (p, want, text) => p.waitForFunction(([w, t]) => { const e =
 
 // name, what the control removes, and fn(page, errors) -> true when the behaviour is there
 const CHECKS = [
+  { name: 'Compare selects: native actions and one shared caret inset in both directions',
+    page: (s) => edit(s, '<div class="control">', '<label for="device">Width</label><select id="device" data-fb-control="device"><option>390 px</option><option>768 px</option><option>Very long device preview width</option></select><div class="control">'),
+    control: { css: (s) => edit(s, 'padding-inline-end: calc(var(--fb-caret-inset, var(--fb-inset))', 'padding-inline-end: calc(var(--fb-inset)') },
+    fn: async (p) => {
+      await p.locator('.fb-cmp-open').click()
+      const width = p.locator('.fb-cmp-controls select')
+      await width.selectOption('768 px')
+      if (await p.locator('#device').inputValue() !== '768 px') return false
+      await width.selectOption('Very long device preview width')
+      await p.setViewportSize({ width: 390, height: 844 })
+      const ok = await p.evaluate(() => {
+        const head = document.querySelector('.fb-cmp-head'), fields = [...head.querySelectorAll('select')]
+        if (fields.length !== 4 || head.querySelector('.fb-cmp-fit').offsetHeight !== 28) return false
+        for (const dir of ['ltr', 'rtl']) for (const inset of [5, 8]) {
+          head.dir = dir
+          if (inset === 5) head.style.removeProperty('--fb-caret-inset')
+          else head.style.setProperty('--fb-caret-inset', inset + 'px')
+          for (const s of fields) {
+            const icon = s.nextElementSibling, css = getComputedStyle(s)
+            if (!icon || icon.getAttribute('aria-hidden') !== 'true' || css.appearance !== 'none' || !s.labels.length) return false
+            const a = s.getBoundingClientRect(), b = icon.getBoundingClientRect()
+            const end = dir === 'ltr' ? a.right - b.right : b.left - a.left
+            if (a.height !== 28 || b.width !== 18 || b.height !== 18 || b.top - a.top !== 5 || Math.abs(end - inset) > .1
+              || css.paddingInlineStart !== '10px' || parseFloat(css.paddingInlineEnd) !== inset + 23
+              || document.elementFromPoint(b.x + 9, b.y + 9) !== s || head.scrollWidth > head.clientWidth) return false
+          }
+        }
+        return true
+      })
+      if (!ok) return false
+      await width.focus()
+      if (!await width.evaluate((s) => s === document.activeElement)) return false
+      await width.evaluate((s) => { s.disabled = true })
+      if (!await width.isDisabled()) return false
+      await p.emulateMedia({ forcedColors: 'active' })
+      return width.evaluate((s) => !matchMedia('(forced-colors: active)').matches
+        || (getComputedStyle(s).appearance === 'auto' && getComputedStyle(s.nextElementSibling).display === 'none'))
+    } },
   { name: 'two reviews titled alike on one origin (issue #307): neither shows or exports the other’s draft, and clearing one keeps the other',
     control: { js: (s) => edit(s, "const KEY = 'explore-variants:' + ID + ':' + ROUND;", 'const KEY = OLD_KEY;') },
     fn: async (p, errors, site) => {
```

</details>

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: b0024ca899e1
- Changed: see commits
- Commits: 1d53ea3 T-1255: record lane T-1255-t1255
- Check: 1 Geometry: pass
- Check: 2 Responsive layout: pass
- Check: 3 Native behavior: pass
- Check: 4 Isolation: pass
- Follow-up: note: plugins/design/skills/explore-variants/assets/feedback.css:60... -> notes.md
- Follow-up: note: plugins/design/skills/explore-variants/assets/feedback.js:471 a... -> notes.md
