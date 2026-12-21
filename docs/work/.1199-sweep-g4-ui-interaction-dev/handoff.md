---
id: T-1199
issue: 534
title: "design: G4 Define which control, action and value each interaction owns"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1199-t1199
worktree: ../nonoun-work.worktrees/T-1199-t1199
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Teach how to resolve the intended control and preserve user choices across focus changes, failed delivery and imprecise pointer input.

## Context
Sources: #401, #402, #403, #404, #415

The rules in `plugins/design/skills/ui-interaction-dev` miss cases where the event origin, current selection or rounded coordinates differ from the user's intent. Offline Chromium 159 fixtures exposed each gap. Commands use `PW` set to an existing local Playwright project with Chromium as described in `plugins/design/AGENTS.md`.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #401 Run #401 Steps to reproduce in both root modes. Click the nested icon, then blank host space.
- #402 Follow #402 What would you like to see with a modal and picker. Send Escape down twice, release and press again.
- #403 Use #403 Alternatives you tried with a copy event counter that cancels the clipboard write. Press ControlOrMeta+C on selected textarea text, a selected word and the focused tool after clearing selection.
- #404 Use #404 What would you like to see. Preview `original`, reject the simulated write with NotAllowedError, change live input to `changed` and click Save.
- #415 Repeat #415 Reproduction on the 100 × 96 plane from (54,61), dragging separately to (54,41) and (74,61).

## Expected
- #401 Resolve the owned control within its component and expose only an intentional action to outside consumers.
- #402 One handled physical press dismisses one layer or reverts one draft.
- #403 Take Copy only for an eligible object in an active tool context.
- #404 A delivery failure retains the active reviewed result and format for explicit retry or save.
- #415 Independent axes keep their exact starting values until moved.

## Actual
- #401 `shadow.composed-target` requires the host's first path entry. That gave `icon` for open and `host` for closed. Blank space also gave `host`. Both roots could resolve `save`.
- #402 `overlay.escape-innermost` addresses one event. The second trusted keydown targeted the trigger with repeat=true and the per-event handler closed the parent.
- #403 The spec lacks a Copy ownership rule. The unconditional listener exported three times. Guarding editing and selection gave native, native, tool.
- #404 `support.say-fallback` and `async.*` leave the saved bytes unspecified. Identical fallback messages yielded `changed` on regeneration and `original` on reuse.
- #415 `drag.grab-part` covers grab offset only. Recomputing both axes from pixels changed 850 to 834 or 0.360 to 0.365. Relative movement preserved the untouched value.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #401 `node plugins/design/skills/ui-interaction-dev/scripts/check-inputs.mjs "$PW" shadow` gives one activation per icon click and zero on blank space in both modes. A host checking only path[0] misses both buttons.
- [ ] #402 `node plugins/design/skills/ui-interaction-dev/scripts/check-inputs.mjs "$PW" escape` keeps the modal open and trigger focused after repeat, or the reverted field focused in an open editor. Only a fresh press closes it. Preserve arrow repeats and unrelated defaults. Per-event handling closes both.
- [ ] #403 `node plugins/design/skills/ui-interaction-dev/scripts/check-inputs.mjs "$PW" copy` records exactly native, native, tool. Nested editable content stays native. No eligible object, composition, extra modifiers or a previously claimed event yield no export. An unconditional listener exports three times and a target-only guard steals the word.
- [ ] #404 `node plugins/design/skills/ui-interaction-dev/scripts/check-inputs.mjs "$PW" save` preserves preview and format, reports failure without success and downloads bytes equal to `original`. Regeneration yields `changed`. Replacement, close and failed preparation leave no stale result available.
- [ ] #415 `node plugins/design/skills/ui-interaction-dev/scripts/check-inputs.mjs "$PW" plane` preserves model, displayed and accessible values on the stationary axis for off-centre grabs, straight drags and arrow keys. Diagonals move both, track presses place both. Release commits the pair once, undo restores both if supported, Escape and pointercancel restore both without commit. Pixel recomputation fails both straight drags.

## Implementation plan

### Step 1: Prove each behavior with real browser input
level: L2

#### Do
Create `plugins/design/skills/ui-interaction-dev/scripts/check-inputs.mjs` with named cases and an all-cases default. Load Playwright from its first argument and build offline pages with setContent using #401–#404 and #415 inputs above. Assert each failing variant breaks the same check. Use mouse, keyboard, CDP touch cancel, slider accessibility values and temporary download readback. Register the browser-only reason in `scripts/check-design.sh` SKIPS.

#### Verification
`node plugins/design/skills/ui-interaction-dev/scripts/check-inputs.mjs "$PW"` passes all five cases, identifies the engine and detects every broken variant. A missing browser cannot count as evidence.

### Step 2: Align interaction rules and examples with the measured results
level: L2

#### Do
In `references/spec.json` review the existing composedPath citation and correct `shadow.composed-target` with root-bounded delegation or direct binding (#401). Clarify both overlay Escape rules including handled repeat defaults (#402). Add `mode` guidance on composed editing context and selections (#403), `async` guidance on prepared result lifetime (#404) and `drag` guidance on normalized deltas from exact start values before snapping (#415). Update `SKILL.md` Core rules and commands and `references/drag-and-drop.md` pitfalls and value-control example. Reserve Move menus for destinations and give the plane non-drag controls. Preserve sources and add generic dated validation records with engine, inputs, findings and failing controls. Regenerate with `node scripts/spec.mjs` in the skill.

#### Verification
`(cd plugins/design/skills/ui-interaction-dev && node scripts/spec.mjs --check && node --test)` passes including the spec drift and missing record controls. Compare all five findings with the browser output and confirm the guide no longer prescribes host path[0] or universal Move menus.

## Constraints
Keep fixtures synthetic and offline. Prevent actual clipboard writes, simulate only the delivery error and respect permission boundaries. Preserve existing async invalidation, linked-axis policies and destination alternatives. Keep Playwright optional for Node tests and generate spec.md only from spec.json. G4, G6 and G15 each touch `scripts/check-design.sh`. Limit the change to this skill’s entries and keep the other registrations when integrating.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 77f46194c75a
- Changed: see commits
- Commits: 7ba3cb2 T-1199: interaction guides and fixtures hold under real input; 6e03c12 T-1199: record lane T-1199-t1199
- Check: 1 (#401) `check-inputs.mjs "$PW" shadow` gives one activation per icon click and zero on blank spac...: pass
- Check: 2 (#402) `check-inputs.mjs "$PW" escape` keeps the modal open and trigger focused after repeat, or ...: pass
- Check: 3 (#403) `check-inputs.mjs "$PW" copy` records exactly native, native, tool; unconditional exports ...: pass
- Check: 4 (#404) `check-inputs.mjs "$PW" save` preserves preview and format, reports failure without succes...: pass
- Check: 5 (#415) `check-inputs.mjs "$PW" plane` preserves model, displayed and accessible values on the sta...: pass
- Check: 6 Step 1 verification: `check-inputs.mjs "$PW"` passes all five cases, identifies the engine, detec...: pass
- Check: 7 Step 2 verification: `(cd plugins/design/skills/ui-interaction-dev && node scripts/spec.mjs --che...: pass
- Follow-up: note: plugins/design/skills/ui-interaction-dev/ the builder reports... -> notes.md
- Follow-up: note: the failing-first order for #401 to #415 rests on the... -> notes.md
