---
id: T-1204
issue: 539
title: "design: G9 Verify jig imports, view choices and live consumers in the inspector"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1204-t1204
worktree: ../nonoun-work.worktrees/T-1204-t1204
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Catch lost edits and stale canvas output while accepting properties calculated from tokens.

## Context
Sources: #405, #406, #407, #416

Both inspector checkers can pass without observing the required state transition. Reproduced locally in Chromium 161. From the repository root set `K=plugins/design/skills/ui-kit-inspector` and `export NODE_PATH="$PW/node_modules"` with PW pointing to an existing Playwright project with Chromium. Skill paths below are relative to K.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #405 Follow #405 Steps to reproduce. Insert `return []` after validation in a copy of the minimal jig. Save the ArrowUp export and import it on a fresh page.
- #406 Apply the proof selector from #406 Steps to reproduce. Compare the checker with selecting Gray, Black and White after ArrowUp.
- #407 Use the four .chip padding-left overrides in #407 Steps to reproduce. Check both themes and measure with --gap set to 37px and 18px.
- #416 Follow #416 Reproduction. Also freeze only .button-primary with min-height 32px. Read both buttons before and after ArrowUp on /unit.

## Expected
- #405 Require a clean base and restoration of the complete stable export.
- #406 Test every enabled alternative and the return to the original selection against the edited export.
- #407 Compare observed property values under distinct token inputs and restore the original declaration.
- #416 Report the observed result for each declared canvas consumer independently of export validity.

## Actual
- #405 Both versions exited 0 because round-trip read the edited page. Fresh import returned no refusals and restored zero changes in the faulty copy versus one in the original.
- #406 The checker exited 0 after trying only Gray. Black painted black and exports fell from one change to zero. Moving the defect to Gray gave exit 1.
- #407 The single 37px comparison passed fixed 37px and direct use, failed fixed 36px and reported calculated padding as stuck at 74px. Calculated padding measured 74px then 36px in both themes.
- #416 All eight checks passed in every copy. Exports claimed 32 to 40px. Buttons measured 40/40px after the edit in the original, 32/32px when frozen and 40/32px when only the primary was frozen.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #405 `node "$K/scripts/check-jig.mjs" --fixtures round-trip` exits 0 only if the no-op and an import that changes only note fail round-trip, both refusal checks pass and the original restores /unit from 4 to 5.
- [ ] #406 `node "$K/scripts/check-jig.mjs" --fixtures view` must catch loss at proof=Black and on return to White. A working selector visits Gray, Black and White, skips disabled options and groups, and preserves the edit.
- [ ] #407 `node "$K/scripts/check-token-inventory.mjs" --fixtures` exits 0 with fixed 37px and 36px failing only usage in light and dark, direct and doubled values passing, and absent or important inline tokens restored.
- [ ] #416 `node "$K/scripts/check-jig.mjs" --fixtures effects` verifies both original buttons at 32 to 40px, fails the frozen targets by name while edit passes, and fails a missing required target. A declared clamp and an independent fixed element pass. Absent and out-of-context probes remain explicitly unchecked.

## Implementation plan

### Step 1: Prove restoration and exercise each selectable view
level: L2

#### Do
In scripts/check-jig.mjs keep refusals and view on the edited page. For #405 load a fresh isolated page, validate its empty matching base, import, settle and compare with moved(), excluding only createdAt and context. Close it in finally. For #406 replace find() with act() for each enabled option by index and the enabled original last, respecting disabled controls and groups. Add --fixtures with named groups in scripts/fixtures/jig.json using the token fixture pattern. Copy examples/minimal-system-jig per case, apply exact single replacements and assert result IDs and details, including a return-only fault armed by the first switch.

#### Verification
Run `node "$K/scripts/check-jig.mjs" --fixtures round-trip` and `node "$K/scripts/check-jig.mjs" --fixtures view`. Require the controls and isolated failures above, with unknown or empty groups rejected.

### Step 2: Measure each declared consumer around the real edit
level: L2

#### Do
For #416 document optional window.jig.probes by path in SKILL.md. Include canvas-relative selector, computed property or box dimension, expected before and after values including clamp or rounding, and optional context filter. In check-jig.mjs settle and measure around ArrowUp. Report path, target, context, expected and observed separately from edit. Preserve existing completion rules for legacy jigs with an unchecked detail. Declare both buttons in examples/minimal-system-jig/jig.html. Add the #416 copies, a 32px maximum clamp, missing, independent and out-of-context cases to the effects group.

#### Verification
Run `node "$K/scripts/check-jig.mjs" --fixtures effects`. Expect only the missing or mismatched consumers to fail. Run `node "$K/scripts/check-jig.mjs" "$K/examples/minimal-system-jig/jig.html"` and require exit 0 with verified heights.

### Step 3: Test token dependency with two distinct inputs
level: L1

#### Do
For #407 change the usage loop in scripts/check-token-inventory.mjs to apply two valid values per supported kind and compare computed outputs per theme. Report unchanged values and distinguish ineffective inputs. Restore inline presence, value and priority in finally and check restoration. Extend scripts/fixtures/token-inventory.json with the four overrides and an inline important case. Update the contract and fixture references in SKILL.md, examples/README.md and plugins/design/AGENTS.md.

#### Verification
Run `node "$K/scripts/check-token-inventory.mjs" --fixtures`. Require zero unexpected cases, both themes in the fixed-length diagnostics and all seven original cases intact.

## Constraints
Keep jig.changeset/1, --save, exit codes and the existing checks compatible. Keep host-specific measurements in the example. Use local copies and installed Playwright only. Separate synthetic token probing from the real jig edit.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 5ac4b8fc18ad
- Changed: see commits
- Commits: efa8f91 T-1204: Verify jig imports, view choices and live consumers in the inspector; a48045e T-1204: record lane T-1204-t1204
- Check: 405 `node "$K/scripts/check-jig.mjs" --fixtures round-trip`: pass
- Check: 406 `node "$K/scripts/check-jig.mjs" --fixtures view`: pass
- Check: 407 `node "$K/scripts/check-token-inventory.mjs" --fixtures`: pass
- Check: 416 `node "$K/scripts/check-jig.mjs" --fixtures effects`: pass
- Follow-up: note: redck.py deviations printed no process deviation: line -> notes.md
- Follow-up: note: check-jig.mjs --fixtures is not wired into check-design-browser.sh... -> notes.md
