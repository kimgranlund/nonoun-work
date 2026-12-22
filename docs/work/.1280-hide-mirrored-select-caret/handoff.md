---
id: T-1280
issue: 649
title: "bug: design: Hide the Compare caret when its select is hidden"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1280-t1280
worktree: ../nonoun-work.wt/T-1280-t1280
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal

Keep the mirrored Compare label, native select and decorative caret visible or hidden as one unit. Preserve the geometry and native interactions shipped in #605.

## Context

Follow-up to #605 (T-1255), reproduced in Chromium and WebKit on v1.0.84, reviewed against ed3a48b. Work in `plugins/design/skills/explore-variants/`. In `assets/feedback.js` the mirror clones the select, then `.fb-cmp-select` adds a sibling SVG. Hiding the select does not hide that sibling. See also `assets/feedback.css`. Use the ui-geometry native-select guidance.

## Repro

1. From the skill directory copy `scripts/check.page.html` to a disposable `compare.html`. Insert the following before the first control in the fixture.

```html
<label for="device">Width</label>
<select id="device" data-fb-control="device" hidden><option>390 px</option></select>
```

2. Run `node scripts/inline.mjs "$tmp/compare.html"` with `tmp` pointing to the disposable folder. Open Compare in each engine. Inspect the mirrored Width control, its label, wrapper and SVG.
3. Repeat with `style="display:none"` in place of `hidden`. Show the source control and reopen Compare, then hide it again.

## Expected

A hidden control contributes no label, caret, gap or tab stop. Revealing it restores one working mirror and one caret.

## Actual

The select has zero width but the 18 × 18 SVG still paints over empty toolbar space in both engines.

## Acceptance criteria

From the skill directory run `node scripts/check.mjs "$PW" chromium,webkit` with PW pointing to a local project supplying Playwright and installed browsers.

- [ ] Hidden attribute and inline display-none cases leave no rendered label, slot, SVG or extra spacing and no focus target. The original mirror implementation must fail the new geometry check in both engines.
- [ ] A hide/show cycle and reopening Compare restore exactly one labeled native control with one decoration. A change updates the source once and synchronization still works. A permanently suppressed mirror or duplicate handler must fail.
- [ ] Visible controls retain 28 px height, a caret centered 14 px from the trailing edge and 28 px end padding at default settings. Keep existing RTL, focus, forced-colors where available, listbox and inline-build checks green. Removing the decoration must fail the visible control test.

## Implementation plan

1. **L1 · Add a failing mirror fixture.** Extend the select checks in `scripts/check.mjs` with both hiding methods and an adjacent visible control. Measure rendered boxes and keyboard order in the dialog. Add a negative control that bypasses visibility synchronization.
2. **L2 · Synchronize the complete mirror.** Update the existing mirror creation and refresh paths to hide or restore the containing label and slot together with the native select. Handle source visibility changes without cloning listeners or affecting unrelated toolbar controls. Keep the caret decorative and pointer-transparent.
3. **L1 · Prove restoration and isolation.** Run the two-engine suite on the local fixture, confirm the negative control fails for the intended reason and check a freshly inlined page at narrow width. Preserve the existing native select sizing rules.

Use local fixtures only. No hosted page or external account is required.

## Outcome

2026-12-22 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 83bfafa5f4cd
- Changed: see commits
- Commits: e9dbd77 T-1280: hide the Compare label, slot and caret with their select; 90492d7 T-1280: record lane T-1280-t1280
- Check: 1 Hidden attribute and inline display-none leave no label, slot, SVG, spacing or focus target; the ...: pass
- Check: 2 Hide/show and reopen restore one labeled native control with one decoration; one change updates t...: pass
- Check: 3 Visible controls keep 28px height, caret 14px from the trailing edge, 28px end padding; existing ...: pass
- Follow-up: decide: plugins/design/skills/explore-variants/assets/feedback.js:455 only... -> notes.md
- Follow-up: note: plugins/design/skills/explore-variants/assets/feedback.js:457 a... -> notes.md
- Follow-up: note: plugins/design/skills/explore-variants/SKILL.md:106 the edited line... -> notes.md
