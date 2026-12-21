---
id: T-1253
issue: 593
title: "fill-worksheet: Prevent duplicate autocomplete text, keep index titles readable and fix WebKit labels"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1253-t1253
worktree: ../nonoun-work.worktrees/T-1253-t1253
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal

Accepting a multiline suggestion replaces the complete typed prefix exactly once. Readers can see the entire index title after a resize and when the title is one long word. Field labels sit inside their panels in all three browser engines.

## Context

Sources: #582, #583, #584, #585, #586. Follow-up to T-1243 through T-1247. The factory and verifiers identified items 1–5 while checking 1.0.82 and the subsequent fixes. The final acceptance review at [9807f12](https://github.com/kimgranlund/nonoun-work/tree/9807f128e79b52ed8d0b9b5deae8ddbea6da2b35/plugins/design/skills/fill-worksheet) confirmed four defects, including item 6, and two gaps in regression coverage. Keep the existing editor, scroll, focus and selected-heading tests.

## Repro

Use synthetic records in `plugins/design/skills/fill-worksheet/scripts/check.mjs`. Run locally in Chromium, WebKit and Firefox. In the examples below, `\r` and `\n` denote actual line breaks. For index tests, reuse the existing `listed(18, 14)` fixture with eight fields per record, one Projects group and the long title on item 15 (`p14`).

1. **WebKit legend** — Open flat and by-item worksheets at 1440 and 390 px. Compare the painted panel top to the position of the visible Year label.
2. **Multiline autocomplete** — Use a long fact field backed by a dictionary entry named `Harbor\r\nHill`, alias `Port\r\nSide`. Type Harbor, Enter, H, then i, ArrowDown and Enter. Repeat with Port, Enter, S, then i. Also run with LF and lone CR in the dictionary.
3. **Resize** — Focus item 15 at 1440 × 900. Reduce the height to 768 while its title is open. Wait for layout without scrolling, moving the pointer or refocusing.
4. **Lone CR coverage** — Edit a referenced candidate `Harbor\rHill`, use Add it with first mention `old\rport`, then approve the original candidate. Inspect the preview and copied JSON after each action.
5. **Horizontal clamp coverage** — At 960 × 900, put the index on the right using fixture-only CSS `.fw-layout { direction: rtl } .fw-layout > * { direction: ltr }`. Focus item 15. Confirm that placing the tip directly at the button’s right edge would overflow.
6. **Unbroken tooltip text** — On the default layout at 800 × 900, set item 15’s label to `'HarborWaterfrontRestorationAndRedevelopment'.repeat(2)`. Focus the item and measure all text lines with a DOM Range as well as the tooltip box.

## Expected

A complete prefix matches the name or alias across line endings. Editable values use LF while approval and reference text preserve the source. Each label sits inside its painted panel. The open title and all its text stay readable while the anchor is visible.

## Actual

- **1** WebKit places the label at zero top inset and the panel edge cuts through it. Chromium and Firefox show 14 px of inset.
- **2** In all three engines the CRLF and lone CR cases miss the full prefix. Only the last word matches. Accepting the suggestion copies `Harbor\nHarbor\nHill` or leaves `Port\n` before the name. Searching normalized keys fixed both in a diagnostic copy.
- **3** In all three engines the tip still ends near y=787 in a 768 px viewport. A scroll or a diagnostic resize listener restores its bottom to y=760.
- **4 and 5** Both behaviors work on the reviewed commit. Removing lone CR handling still passed the existing Chromium suite. Removing the horizontal clamp moved the test tip’s right edge to x=1040 in a 960 px viewport.
- **6** In all three engines the tip box ends at x=588 while the text reaches about x=903. Wrapping the tip text in a diagnostic copy brought the rightmost line inside x=572. #586 covers the selected record heading, a separate element.

## Acceptance criteria

- [ ] **1** At both widths in both views, the visible label and any kind or limit badge sit inside the panel with the intended top padding and an accessible group name. The original floated legend fails in WebKit. A zero-inset check alone is insufficient.
- [ ] **2** For each line ending, the first typed character after Enter offers the match. Accepting either prefix yields exactly `Harbor\nHill` in the editor, preview and copied answer. Reference ID and raw source text survive. Restoring raw search keys reproduces the duplicated prefix.
- [ ] **3** After shrinking the viewport, the focused item retains focus, selection stays unchanged and all title lines fit immediately after layout. Escape followed by another resize leaves the title closed. Removing resize handling clips the last line.
- [ ] **4** Lone CR Edit and Add it export LF, including `Harbor\nHill, old\nport`. Approval and references retain the original CR. Restricting normalization to CRLF alone leaks CR in edited JSON and fails the case.
- [ ] **5** The right-column fixture keeps the full tip and every text line inside the viewport. Bypassing horizontal clamping clips the title and fails the case.
- [ ] **6** The unbroken label retains its exact text, wraps to multiple lines and keeps every nonempty line rectangle inside both tip and viewport. Removing the tooltip wrap rule overflows the text even when the box fits.
- [ ] The local browser suite, reconciliation tests and whitespace check below pass. The Design changelog names these fixes under Unreleased.

## Implementation plan

Run commands from the repository root with `PW` set to a local Playwright project containing all three browser engines. Paths below are relative to `plugins/design/skills/fill-worksheet/` unless stated otherwise. Add named cases before editing each behavior. Use strict negative controls in generated copies. Assert the stated failure reason. A timeout, page error or mutation that changed nothing cannot satisfy a control.

### Step 1: Match the complete multiline prefix
level: L2

#### Read first
- `plugins/design/AGENTS.md`
- `plugins/design/skills/fill-worksheet/assets/worksheet.js`
- `plugins/design/skills/fill-worksheet/scripts/check.mjs`

#### Do
In `combobox`, apply the existing `lf` helper to the search keys for names and aliases. Keep original dictionary entries, IDs and source values intact. Use textarea offsets for replacement. Extend the CRLF fixtures to type through a line break, inspect the first suggestion, accept it and compare the preview with the clipboard stub. Exercise lone CR on the separate Edit, Add it and Approve paths.

#### Verification
- `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit,firefox` passes criterion 2 and rejects raw keys. Retain the existing caret, reference, reload and stale-revision checks.
- The same run passes criterion 4 and detects a stray CR in the edited JSON when the lone CR rule is removed.

### Step 2: Reposition open titles and wrap their text
level: L2

#### Read first
- `plugins/design/skills/fill-worksheet/assets/worksheet.js`
- `plugins/design/skills/fill-worksheet/assets/worksheet.css`
- `plugins/design/skills/fill-worksheet/scripts/check.mjs`

#### Do
Use the existing `placeTips` path on window resize for open titles. Preserve dismissal and the existing scroll behavior. Scope wrapping to `.fw-index-tip`. Reuse the title visibility helper with arbitrary label text so the unbroken case does not depend on a specific final phrase. Test each of resize, horizontal clamping and wrapping independently. Check the exact text, the box and all rendered lines after layout.

#### Verification
- `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit,firefox` passes criterion 3 and rejects a stale position after resizing. Retain hover, focus, Escape, keyboard scroll and 360 px heading checks.
- The same run passes criteria 5 and 6. Confirm that the clamp control fails on viewport clipping and the wrap control fails on text outside a correctly placed box.

### Step 3: Keep the label inside the field panel
level: L2

#### Read first
- `plugins/design/skills/fill-worksheet/assets/worksheet.css`
- `plugins/design/skills/fill-worksheet/assets/worksheet.js`
- `plugins/design/skills/fill-worksheet/scripts/check.mjs`
- `plugins/design/CHANGELOG.md`

#### Do
Correct the interaction between the floated legend and the painted panel. Prefer a scoped CSS change. If a wrapper is necessary, preserve native fieldset and legend semantics and a single accessible name. Measure the visible label against the panel padding, verify badge placement and inspect both widths. Record the user-visible changes under Unreleased in the Design changelog.

#### Verification
- `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit,firefox` passes all six cases and existing checks. Confirm the old layout fails criterion 1 in WebKit.
- `node --test plugins/design/skills/fill-worksheet/scripts/reconcile.test.mjs` passes.
- `git diff --check` exits 0. Confirm the Unreleased entry in `plugins/design/CHANGELOG.md` covers autocomplete, title visibility and labels.

## Constraints

Keep the worksheet JSON contract unchanged. Use synthetic data, the local clipboard stub and local checks only. No external account, paid call, CI run, tag or release is required.

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 68b8c9abdbdd
- Changed: see commits
- Commits: fedad61 T-1253: record lane T-1253-t1253
- Check: 1 labels and badges inside the panel, accessible group name: pass
- Check: 2 multiline autocomplete for CRLF, LF and lone CR: pass
- Check: 3 resize keeps the open title whole, Escape stays closed: pass
- Check: 4 lone CR Edit and Add it export LF, approval keeps CR: pass
- Check: 5 right-column fixture keeps the tip inside the viewport: pass
- Check: 6 unbroken label wraps inside tip and viewport: pass
- Check: 7 browser suite, reconciliation tests, whitespace check, changelog: pass
- Follow-up: note: plugins/design/skills/fill-worksheet/assets/worksheet.js:503 an... -> notes.md
- Follow-up: note: plugins/design/skills/fill-worksheet/scripts/check.mjs:30 the... -> notes.md
- Follow-up: note: plugins/design/skills/fill-worksheet/scripts/check.mjs an extra... -> notes.md
