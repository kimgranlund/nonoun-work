---
id: T-1198
issue: 533
title: "design: G3 Protect wireframe feedback and verify menu dismissal and visible contrast"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1198-t1198
worktree: ../nonoun-work.worktrees/T-1198-t1198
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Keep review feedback tied to real proposals and saved comment IDs. Require browser evidence of menu dismissal, focus return and readable controls before verifying delivery.

## Context
Sources: #422, #423, #424, #425, #439

Work in `plugins/design/skills/wireframe-review`. Run the checks there with `PW` set to the absolute path of an existing Playwright package with local Chromium, Firefox and WebKit. Chromium 151 reproduced all five defects. The shell assumes fixed proposal counts or shared draft identity, and its acceptance checks can miss what the reviewer actually experiences.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #422 Follow #422 Steps to reproduce with A only and then A/B. In the exported unit note change A to B and C respectively, validate against its manifest, import, Locate and reload.
- #423 Build the one- and two-variant hero fixtures per #423 Steps to reproduce. Compare #revision with .proposal and #preview option in Compare view.
- #424 Run #424 Steps to reproduce with the two supplied files. Compare the report with page.keyboard.press on the autofocused input, then remove onkeydown.
- #425 Use the #425 Steps to reproduce HTML and spec. Substitute filter:opacity(0.1) as an additional wrapper style.
- #439 Follow #439 Steps to reproduce on the minimal draft. Repeat using Cancel and compare two uninterrupted adds. Inspect both downloads and #comment-count.

## Expected
- #422 Reject unknown variants on the referenced unit before loading or replacing a review, identifying the comment and variant.
- #423 Keep project and revision visible with no misleading proposal count.
- #424 Send Escape at current focus and independently verify dismissal and focus return.
- #425 Exclude hidden or unsupported compositing from verified contrast even above an opaque button.
- #439 Add appends a distinct note. Edit alone can resume and update its saved ID.

## Actual
- #422 Both absent variants passed CLI validation, imported and survived reload. Locate showed A. A passed and a null unit variant failed.
- #423 Both headers said “Three proposals per decision” with one and two cards and matching option counts.
- #424 The checker returned exit 0 and delivery-verified even though real Escape kept the panel open with focus in the filter. Removing the handler restored dismissal and trigger focus.
- #425 Wrapper opacity, filter and hidden visibility each got 21:1 and delivery-verified, identical to the visible control. Hidden failed isVisible(). Direct opacity was unsupported.
- #439 After either dismissal Add feedback restored the pending edit. Saving showed 1 / 1 and exported only the original ID with replacement text. Two ordinary adds exported two IDs.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #422 `node scripts/check-proposal-count.mjs "$PW" "$(mktemp -d)/out"` checks B on A-only and C on A/B, including mixed counts. The CLI exits 1 with ID and variant, saved load rejects the note and import preserves current work without a confirmation. A and decision notes with null variant pass.
- [ ] #423 `node scripts/check-proposal-count.mjs "$PW" "$(mktemp -d)/out"` checks that #revision shows just project ID and revision for 1, 2, 3 and mixed manifests while card and option counts still follow each unit. A fixed three-proposal suffix fails.
- [ ] #424 `node scripts/check-acceptance.mjs "$PW" "$(mktemp -d)/out"` checks v2 prevented Escape and a separate handler closing the popover then focusing a sibling. Both reports exit 1 with assertion-failure and delivery-incomplete. Native dismissal with focus return and working outside dismissal pass.
- [ ] #425 `node scripts/check-acceptance.mjs "$PW" "$(mktemp -d)/out"` requires v2 unsupported, exit 1 and delivery-incomplete with no passing ratio for ancestor opacity, filter, inherited hidden visibility and direct opacity. Visible opaque black on white remains 21:1.
- [ ] #439 `node scripts/check-shell.mjs "$PW"` asserts 2 / 2 and two distinct IDs with both original saved texts after Escape or Cancel. Two same-target edits and a new draft resume independently. Deletion removes the edit, confirmed import clears stale drafts, and cancelled or rejected imports retain them.

## Implementation plan

### Step 1: Use manifest proposals for validation and header text
level: L1

#### Do
For #422 validate unit targets with findVariant in assets/model.mjs before proceeding to element lookup. In assets/app.mjs remove the fixed count from #revision for #423. Extend scripts/check-proposal-count.mjs with CLI validation, seeded localStorage reloads, browser imports over existing feedback and rendered header assertions on its existing fixtures.

#### Verification
`node scripts/check-proposal-count.mjs "$PW" "$(mktemp -d)/out"` passes valid round trips and rejects missing proposal references even when another unit contains that ID. A header claiming three on the single fixture fails.

### Step 2: Separate new drafts from edits
level: L2

#### Do
In assets/app.mjs key new drafts by target and edits by saved ID for #439. Track editor mode explicitly, append fresh IDs on Add and require a matching ID on Edit. Clear only the applicable draft on save or deletion and reset drafts only after validated, confirmed replacement. Build assets/minimal.manifest.json in scripts/check-shell.mjs and compare downloaded JSON and visible cards across dismissals and imports.

#### Verification
`node scripts/check-shell.mjs "$PW"` proves two adds survive interrupted editing, editing one preserves the other and rejected imports leave pending work intact. A reused ID fails.

### Step 3: Exercise real focus and inspect the full contrast context
level: L2

#### Do
In scripts/lib/acceptance.mjs use trigger.page().keyboard.press for #424 so document and iframe checks keep current focus. Assert dismissal and focus separately. For #425 check rendered bounds and computed visibility, scan all ancestors for opacity and filters, and resolve background layers separately up to the nearest opaque ground. Extend scripts/check-acceptance.mjs with the v2 fixtures from both issues, checking runner exit and report fields alongside existing v1 cases.

#### Verification
`node scripts/check-acceptance.mjs "$PW" "$(mktemp -d)/out"` passes ordinary controls, catches blocked Escape and lost focus separately, flags hidden or composited targets as unsupported and still detects broken outside dismissal.

## Constraints
Keep the feedback format, choice and override rules, tab-local drafts and existing v1/v2 evidence semantics. Use fresh local outputs and installed browser engines only.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 375ea37682c8
- Changed: see commits
- Commits: 848c550 T-1198: wireframe feedback survives rebuilds; menu dismissal and visible contrast are checked; 349b1bd T-1198: record lane T-1198-t1198
- Check: 1 #422 check-proposal-count.mjs rejects absent variants (B on A-only, C on A/B, mixed), CLI exit 1 ...: pass
- Check: 2 #423 #revision shows only project ID and revision for 1, 2, 3 and mixed manifests while card and ...: pass
- Check: 3 #424 check-acceptance.mjs v2 prevented Escape and separate handler closing popover then focusing ...: pass
- Check: 4 #425 v2 unsupported, exit 1, delivery-incomplete, no passing ratio for ancestor opacity, filter, ...: pass
- Check: 5 #439 check-shell.mjs asserts 2 / 2 and two distinct IDs with both original texts after Escape or ...: pass
- Follow-up: note: plugins/design/skills/wireframe-review/assets/app.mjs all-pages... -> notes.md
- Follow-up: note: a saved review refused on load is overwritten in localStorage by... -> notes.md
- Follow-up: note: check-shell.mjs runs the draft case in Chromium only the script's... -> notes.md
