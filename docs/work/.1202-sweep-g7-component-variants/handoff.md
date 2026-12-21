---
id: T-1202
issue: 537
title: "design: G7 Preserve component review drafts and verify live preview state"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1202-t1202
worktree: ../nonoun-work.worktrees/T-1202-t1202
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Keep feedback intact during startup, report what the preview actually shows and preserve the state at each edit.

## Context
Sources: #419, #420, #421, #437

Chromium 161 reproduced all four failures in local reviews built with the supplied helper. Partial form reads, early event reads and lossy JSON conversion each misrepresent the reviewer’s actions. The popup assertion also trusts a DOM flag over layout.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #419 Follow #419 Steps to reproduce with A, B and C. Hold B’s response while editing A, then release it and reload again.
- #420 Use #420’s fixed 80×32 button with an incrementing onclick. Add a note at zero, Show, click, wait two frames and compare with Show again. Repeat with Enter.
- #421 Run #421 Steps to reproduce with the supplied preview.css. Check after pointer open and Escape, with and without the ID-level important display rule.
- #437 Run #437 Steps to reproduce, adding a nested Map from each selected ID to 1. Click before entering Keep and Combine. Read first Show, storage and the reloaded snapshot.

## Expected
- #419 Saving A preserves all other draft fields, including their original snapshots.
- #420 An open export reflects completed actions without rewriting earlier snapshots.
- #421 Dismissal fails if the popup still renders, even with hidden set and aria-expanded false.
- #437 Keep collection contents across serialization, and identify unsupported fields without losing reviewer text.

## Actual
- #419 Normal reload restored C and “B then C”. During the delay, storage retained only A’s note and emptied preference and direction. The UI showed both notes after B loaded, but the next reload lost C and the direction.
- #420 Both actions left current and note counts at 0 in the open text. The preview read 1 and fresh Show reported current 1, note 0.
- #421 After Escape the helper passed with visible=false both times. Only the override left checkVisibility() true and the menu hit by elementFromPoint.
- #437 The iframe Set held noise/1. Set and Map became `{}` in current, note and direction contexts, including saved snapshots after reload. The parallel array kept noise/1, false and 0 also survived.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #419 `node plugins/design/skills/component-variants/scripts/check-build.mjs "$PW" 419` must restore A and C with their edit contexts, preference C and “B then C” with its context after two reloads. Repeat with a failed B and recover on retry. Clearing must persist and revision 2 must start empty.
- [ ] #420 `node plugins/design/skills/component-variants/scripts/check-build.mjs "$PW" 420` must match open text to fresh Show after repeated clicks and Enter at fixed size and after asynchronous `reviewstatechange`. The note must remain at 0 as current state increments.
- [ ] #421 `node plugins/design/skills/component-variants/scripts/check-build.mjs "$PW" 421` must throw for the painted menu after Escape and for mismatched aria-expanded. Real dismissal, restored trigger focus, reopening and a CSS-hidden ancestor in the closed state must pass.
- [ ] #437 `node plugins/design/skills/component-variants/scripts/check-build.mjs "$PW" 437` must preserve nested iframe Set values and Map entries in edit snapshots, Combine, storage, reload, fresh Show and forced clipboard fallback. Live changes leave old snapshots intact. Cover empty collections, arrays, false, zero and a cycle that names its variant and field while notes remain editable.

## Implementation plan

### Step 1: Restore every draft field before enabling writes
level: L2

#### Do
For #419 split `initReview` in `assets/review-support.mjs` into form restoration and preview mounting. Restore all notes, preference, Combine and contexts first. Enable each note after its preview registers and Combine after all register. Add optional Chromium cases to `scripts/check-build.mjs` using the explore-variants Playwright loader pattern, temporary built pages and intercepted same-origin routes. Gate B deterministically and test retry after failed registration.

#### Verification
`node plugins/design/skills/component-variants/scripts/check-build.mjs "$PW" 419` passes the second reload, failure and revision checks. Reverting restoration order loses C. `node plugins/design/skills/component-variants/scripts/check-build.mjs` still passes without Playwright.

### Step 2: Capture and serialize preview facts consistently
level: L2

#### Do
For #420 defer the `mountFrame` export refresh until the next animation frame after activation, retaining async notifications. For #437 normalize both review and preview facts once in `context` before saving or exporting. Convert Set to arrays and Map to entry pairs recursively across realms. Report unsupported values by variant and path with a serializable diagnostic. Document the representation and an array-of-IDs example in `references/template-contract.md`. Add fixed-button and collection cases to the same runner.

#### Verification
`node plugins/design/skills/component-variants/scripts/check-build.mjs "$PW" 420 437` passes. Restoring capture-phase microtask timing must fail the current count check. Plain JSON serialization must fail the collection check.

### Step 3: Measure popup rendering independently of hidden
level: L1

#### Do
For #421 remove the `node.hidden` shortcut in `checkPopupVisibility`. Keep geometry, ancestor CSS, aria-expanded and open viewport checks. Add the real pointer and Escape fixture with the overriding rule and hit test to the runner.

#### Verification
`node plugins/design/skills/component-variants/scripts/check-build.mjs "$PW" 421` passes only when the painted dismissal throws and removing the override restores a valid close and reopen.

## Constraints
Work under `plugins/design/skills/component-variants`. Set `PW` to an existing local Playwright project with Chromium. Keep browser cases opt-in and offline. Preserve draft keys, same-document mounts, legacy JSON drafts and the builder’s unchanged helper copy.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 13479d8dcd0d
- Changed: see commits
- Commits: 435894c T-1202: component variants keep saved feedback with the variant it judged; b0f6e9d T-1202: record lane T-1202-t1202
- Check: 1 #419 `check-build.mjs "$PW" 419`: pass
- Check: 2 #420 `check-build.mjs "$PW" 420`: pass
- Check: 3 #421 `check-build.mjs "$PW" 421`: pass
- Check: 4 #437 `check-build.mjs "$PW" 437`: pass
- Check: 5 Step checks `check-build.mjs "$PW" 420 437` and `check-build.mjs` without Playwright: pass
- Follow-up: note: the red-checkpoint deviation check redck.py deviations printed no... -> notes.md
- Follow-up: note: the browser half is not in check-design-browser.sh AGENTS.md says... -> notes.md
