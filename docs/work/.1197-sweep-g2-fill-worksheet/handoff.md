---
id: T-1197
issue: 532
title: "design: G2 Keep worksheet answers consistent from field selection through approval"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1197-t1197
worktree: ../nonoun-work.worktrees/T-1197-t1197
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Ensure each exported decision matches the field and text the reader chose. Apply approvals only while that choice still matches the current worksheet.

## Context
Sources: #428, #429, #430, #431, #440

The page derives control names, text replacements and progress independently from the saved entries. Browser revision checks also end at copy time. Work under `plugins/design/skills/fill-worksheet/` and run commands from the repo root with `PW` pointing to the existing local Playwright project described in `plugins/design/AGENTS.md`.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #428 Repeat #428 Steps to reproduce with the demo Years pattern and again replacing its constraints with `{"minLength":4}`.
- #429 Follow #429 Steps to reproduce with `Client Ti`, ArrowDown, ArrowLeft and Enter. Repeat without ArrowLeft.
- #430 Build the JSON in #430 Steps to reproduce. Select unknown twice and reload. Repeat with `en-title`.
- #431 Repeat #431 Steps to reproduce with Status dropped in the mixed demo and a copy containing only Status. Reload with decided fields hidden.
- #440 Repeat #440 Reproduction. Save the Apply payload, rebuild at the same URL with contract changed from `2019–22` to `2019–23` and validate the old paste.

## Expected
- #428 Keep blank custom answers pending and preserve any note.
- #429 Replace only the matched text when accepting a suggestion.
- #430 Give each field independent controls without changing draft or export keys.
- #431 Count open decisions only and surface proposed changes to settled fields separately.
- #440 After saving the paste, hold mismatched approvals for review before project write-back.

## Actual
- #428 Both untouched and cleared editors copied an empty `own` with no breaks and counted one written. Only `2` showed a violation.
- #429 Moving left copied `ClientTidewater Port Authorityi` with `org-tidewater`. The stationary caret produced `Client Tidewater Port Authority`.
- #430 Both groups used `fw-store--en--title` and duplicate editor IDs. One radio stayed checked against two copied entries, including after reload. The single hyphen kept both checked.
- #431 The hidden drop persisted in the copy and counted as 1 of 7 or 1 of 0 open fields answered.
- #440 The browser held the choice and exported zero entries after reload. The paste gave zero schema errors and the reading instructions still take the option by ID.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #428 Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium`. For both constraints, opening and clearing produce no decision, pass message or progress. A note alone copies with null decision. Check inline, preview and clipboard for a violation on `2`, a pass on `2024` and distinct unknown and drop decisions.
- [ ] #429 Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium`. For Enter after moving left and a click after changing the selection, complete the original `Ti` in `Client Ti today`. Expect `Client Tidewater Port Authority today` and just `org-tidewater` in the copy. Repeat with a stationary caret and verify Escape leaves text and refs untouched.
- [ ] #430 Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium`. Both #430 variants retain two checked groups after reload. ArrowDown on the first unknown changes only that entry to drop. Assert original ID pairs, distinct editor IDs and unique listbox and option IDs with demo dictionaries added.
- [ ] #431 Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium`. Before hiding, after hiding and after reload, show zero open answers and identify Status separately for both fixtures. Repeat with dropped status. Answering open Years adds exactly one to progress. Record flags and notes add none.
- [ ] #440 Run `node --test plugins/design/skills/fill-worksheet/scripts/reconcile.test.mjs`. Pass unchanged contract to a spy. Changing its text, removing it, losing the record or field, or changing worksheet or round must send neither version. Show old and current values or missing status. Keep an unrelated valid approval on field conflicts, preserve edits and notes, and send nothing for null next.

## Implementation plan

### Step 1: Bind controls and completions to the original selection
level: L2

#### Do
In `assets/worksheet.js`, derive radio and editor IDs from the unambiguous `keyOf` pair under a field-specific prefix (#430). Let list and option IDs inherit it. In `combobox.find` save the matched offsets and input value. In `pick` replace only that range if the value still matches and close stale results otherwise (#429). Add strict `CHECKS` in `scripts/check.mjs` using #430 JSON and the demo Client field.

#### Verification
Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium`. Require independent groups and intact completion text. Restoring the old join or current-caret subtraction in control copies must expose the duplicate or corrupted text.

### Step 2: Derive progress from answered open fields
level: L2

#### Do
In `assets/worksheet.js`, let blank custom text fall through to note-only or absent in `entryOf`. Use the decision for answered styling and leave the live check pending (#428). Partition `summary` by current field status with `keyOf` and `isOpen`. Name changed settled fields beside the open total even while hidden (#431). Add demo and Status-only cases to `scripts/check.mjs` comparing preview and stub clipboard.

#### Verification
Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium`. Expect no blank decisions or excess progress. Controls allowing empty writes and counting all statuses must respectively reproduce the empty entry and 1 of 0.

### Step 3: Reconcile pasted approvals before write-back
level: L2

#### Do
For #440 add pure `scripts/reconcile.mjs` and document it in `SKILL.md` under Reading the feedback and Rounds. After saving and validating, compare the current worksheet, round, record, field, candidate or seed ID and exact value. Separate eligible approvals, disputes and authored feedback. Ask only about disputes. Add `scripts/reconcile.test.mjs` using demo clones, the #440 paste and a spy adapter.

#### Verification
Run `node --test plugins/design/skills/fill-worksheet/scripts/reconcile.test.mjs`. Only matching approvals may pass for Apply. Require the stale paste to pass schema validation yet fail reconciliation, with both values in the review result.

## Constraints
Preserve schema v1, saved draft keys, held-answer recovery, note precedence and checks requiring confirmation. Keep project writes outside the skill. Use local pages, stub clipboard and mock adapters only.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: c46034812c1c
- Changed: see commits
- Commits: 2fb3cd4 T-1197: worksheet answers stay consistent from field selection through approval; 52cbfb4 T-1197: record lane T-1197-t1197
- Check: 1 #428 blank custom answers stay pending (both constraints): pass
- Check: 2 #429 completion replaces only the matched text: pass
- Check: 3 #430 independent controls: pass
- Check: 4 #431 open-only progress, settled fields named apart: pass
- Check: 5 #440 reconcile before write-back: pass
- Follow-up: note: redck.py deviations printed nothing, so no red-checkpoint deviation... -> notes.md
- Follow-up: note: plugins/design/skills/fill-worksheet/scripts/reconcile.mjs:17-19... -> notes.md
