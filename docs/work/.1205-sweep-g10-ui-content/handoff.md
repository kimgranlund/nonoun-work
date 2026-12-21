---
id: T-1205
issue: 540
title: "design: G10 Preserve sign, pixel space and export meaning in UI copy"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1205-t1205
worktree: ../nonoun-work.worktrees/T-1205-t1205
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Keep signed values intact through display and editing, and make dimensions and action labels describe the actual output.

## Context
Sources: #398, #399, #400, #414

The ui-content checks validate prose and example glyphs. They miss transformations that change a value’s sign or leave stale labels when the output changes. Keep the demonstrations local to `plugins/design/skills/ui-content`.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #398 Run the Node snippet in #398 Steps to reproduce with full ICU, then `node plugins/design/skills/ui-content/scripts/check.mjs`.
- #399 Compare #399 What would you like to see? with Units and Widths that hold using `rg -n 'Units|Widths that hold|CSS px|image px|zoom|crop' plugins/design/skills/ui-content/SKILL.md`.
- #400 Compare #400 What would you like to see? with `rg -n 'one label|sentence case|clipboard|importer|PNG|JSON' plugins/design/skills/ui-content/SKILL.md`.
- #414 Use #414 Reproduction with Playwright Chromium 161, en-US and `keyboard.insertText` on the focused number input. Compare with Signs in `plugins/design/skills/ui-content/SKILL.md`.

## Expected
- #398 Replace only the `minusSign` part for display. Keep other parts, raw numbers and ASCII exports intact.
- #399 Pair numeric dimensions with one explicit space in the displayed text. Zoom changes only the preview.
- #400 Show which actions need a destination, format or visible paste instruction and change the label and supporting text on bitmap fallback.
- #414 Retain raw drafts until full validation. Both signs commit the same negative number, print U+2212 and serialize with ASCII.

## Actual
- #398 Node 26.13 kept U+002D after U+061C in ar-EG and U+200E in he-IL. en-US changed correctly and fa-IR kept U+2212. All six checks and nine controls passed.
- #399 The guide covers unit attachment and sizing for the widest text. It gives no pixel-space distinction or crop and zoom example.
- #400 The guide requires sentence case and consistent names but has no mapping from clipboard or file representation to recipient or editability.
- #414 U+2212 input returned `["6.0",6,false]`, ASCII returned `["-6.0",-6,false]`. Reading the number after insertion cannot recover the discarded sign. The guide requests both signs without an editing example.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #398 Run `node plugins/design/skills/ui-content/scripts/check.mjs`. In en-US, ar-EG, he-IL and fa-IR verify −4.2 prints U+2212 and every other part survives, +4.2 keeps the locale plus, and −0 and −0.01 show unsigned zero at one decimal maximum. The old leading replacement must fail for ar-EG and he-IL.
- [ ] #399 Run `node plugins/design/skills/ui-content/scripts/check-examples-browser.mjs dimensions`. Switch 320 × 180 CSS px → 640 × 360 image px → 301 × 127 image px → layout. Check image values against decoded PNGs and preserve numeric fields. At 50% zoom require the same output label. Detect an incorrect space and a 1px mutation of either axis.
- [ ] #400 Run `node plugins/design/skills/ui-content/scripts/check.mjs`. Validate all four documented rows against independent payload examples, including consistent names on two surfaces, PNG and JSON case and a structured single-image fallback. Reject stale formats, duplicate ambiguous labels and a retained editable-layers claim.
- [ ] #414 Run `node plugins/design/skills/ui-content/scripts/check-examples-browser.mjs draft`. Typing and pasting `−6.0` and `-6.0` must both commit −6, render a true minus and serialize `-6`. Accept 0, +6 and 0.5. Empty text, lone signs, `6abc`, 0.15 and 13 must preserve the last valid value. Reject a sign-stripping implementation even when +6 is valid, and a prefix parser on `6abc`.

## Implementation plan

### Step 1: Demonstrate signed formatting and validated editing
level: L2

#### Do
For #398 and #414 update Signs in `plugins/design/skills/ui-content/SKILL.md`. Link a runnable `scripts/values.mjs` with `formatToParts`, `signDisplay: 'exceptZero'` and a separate en-US decimal draft parser. Keep units outside the text field. Validate the entire draft, normalize either leading minus, check range ±12 and step 0.1 in integer tenths, then commit and serialize. Link the sibling ui-interaction-dev form and focus guidance. Extend `scripts/check.mjs` with the locale and parser cases plus mutations. Add a separate `scripts/check-examples-browser.mjs` using local Playwright Chromium, `setContent`, text input with decimal inputmode, keyboard insertion and browser-local copy/paste in an isolated context. Include the original number field as comparison.

#### Verification
Run `node plugins/design/skills/ui-content/scripts/check.mjs` and `node plugins/design/skills/ui-content/scripts/check-examples-browser.mjs draft`. Require the four locale cases and equal negative commits. The leading replacement, sign stripping and prefix parser must be caught.

### Step 2: Tie dimension and action labels to actual outputs
level: L1

#### Do
For #399 and #400 extend Units, Widths that hold and Labels in `plugins/design/skills/ui-content/SKILL.md`. Show one nonbreaking dimension pair with ×, explicit space, separate zoom and width reserved across modes. Add the four action rows with verb, representation, recipient, editability and visible instructions. In `scripts/values.mjs` format numeric dimensions for display. Extend the browser runner to draw a local 640×360 canvas, crop from (339,233) beyond both ends with bounds clipped before readout, encode PNGs and compare displayed sizes to `createImageBitmap` results. In `scripts/check.mjs` test the documented rows against sample structured text, embedded bitmap, PNG and JSON file data and mutate labels in memory.

#### Verification
Run `node plugins/design/skills/ui-content/scripts/check-examples-browser.mjs dimensions` and `node plugins/design/skills/ui-content/scripts/check.mjs`. Require the 301×127 crop and unchanged output at half zoom. Wrong axes, unit, format and stale fallback wording must trigger the intended checks.

## Constraints
Keep the default checker dependency-free with its existing controls. Document the optional browser commands and require local Playwright Chromium for their evidence. Use only synthetic data and an isolated clipboard. Leave production capture, export, interaction and announcement logic untouched.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 2f6f060ada44
- Changed: see commits
- Commits: 7665bee T-1205: UI content guides print values that read and line up; 88317d3 T-1205: record lane T-1205-t1205
- Check: 398 check.mjs signed formatting across en-US, ar-EG, he-IL, fa-IR: pass
- Check: 399 check-examples-browser.mjs dimensions: pass
- Check: 400 check.mjs actions rows against independent payloads: pass
- Check: 414 check-examples-browser.mjs draft: pass
- Follow-up: note: plugins/design/skills/ui-content/scripts/check-examples-browser.mjs... -> notes.md
- Follow-up: note: Chromium here is 153.0.8010.12, not the 161 the ticket names -> notes.md
- Follow-up: note: no em dashes were added in the diff grep count 0 -> notes.md
