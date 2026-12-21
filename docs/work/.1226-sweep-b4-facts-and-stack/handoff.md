---
id: T-1226
issue: 561
title: "brand-design: B4 Show how to check product claims and cite Brand Stack decisions"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1226-t1226
worktree: ../nonoun-work.worktrees/T-1226-t1226
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Give reviewers concrete examples for judging a silent opening, checking release promises and tracing each Brand Stack decision to its source.

## Context
Sources: #461, #462, #463

Existing tests ask about impact and truth but leave the reviewer to reconstruct which evidence supports a reading. The Stack requires citations without demonstrating how to keep them visible.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #461 Compare test 2 in `plugins/brand-design/skills/brand-advertising-facts/references/canonical-tests.md` with prompts 2–3 in `plugins/brand-design/skills/check-brand-council/references/critics/critic-george-l.md`. Try #461’s browser selection headline over a finished editor view.
- #462 Read tests 3 and 11–13 in `plugins/brand-design/skills/brand-voice-facts/references/canonical-tests.md`. Try #462’s “Export scoped HTML now” when only the candidate note lists the feature.
- #463 Compare Done in `plugins/brand-design/skills/make-brand-stack/SKILL.md` with the output of `python3 -c 'import re,sys; print(re.sub("<!--.*?-->","",sys.stdin.read(),flags=re.S))' < plugins/brand-design/skills/make-brand-stack/references/brand-stack-one-pager.md`.

## Expected
- #461 After uncovering both halves at the intended crop, record the likely app, action and stage with the cue that led to each inference.
- #462 Identify who can do what today, which prerequisite the copy must retain and which supplied record supports it. Missing evidence leaves availability unknown.
- #463 Make each populated tier traceable to the actual document and section in either output. Allow equivalent inline references and mark missing layers honestly.

## Actual
- #461 The 12 tests include a check for feeling with each half covered. The persona asks if both express the same thought, but the pack gives no combined first-frame check.
- #462 The 14 tests cover truth and durable language. The only release mention is a press release. No example compares availability records or importer requirements.
- #463 All six visible tiers have thesis and elaboration tokens only. Removing comments hides every source-layer hint.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #461 Run `cat plugins/brand-design/skills/brand-advertising-facts/references/canonical-tests.md` and trace “Select the total in your browser” over editor handles and then over a visible browser selection. The first suggests editing an outcome and conflicts with the line. The second agrees. Keep the editor image and change the line to “Edit the total in your design file.” It now agrees.
- [ ] #462 Run `cat plugins/brand-design/skills/brand-voice-facts/references/canonical-tests.md`. Trace the public HTML promise against live image-only and candidate HTML notes. Reject it until the live note includes HTML. Accept a candidate-only preview for testers. Remove the notes and expect unknown. Direct image paste needs no importer, while editable-layer copy must name it.
- [ ] #463 Run `python3 -c 'import re,sys; print(re.sub("<!--.*?-->","",sys.stdin.read(),flags=re.S))' < plugins/brand-design/skills/make-brand-stack/references/brand-stack-one-pager.md` and check all six tiers retain space for visible citations. Trace the worked sample in chat and sheet form. Root has one locator, Expression has three, missing Product names layer 06 and has no invented citation. A layer number alone fails for populated tiers.

## Implementation plan

### Step 1: Add paired examples to the advertising and voice tests
level: L1

#### Do
Append distinct `[inferred]` worked examples after the verified prompts in `plugins/brand-design/skills/brand-advertising-facts/references/canonical-tests.md` (#461) and `plugins/brand-design/skills/brand-voice-facts/references/canonical-tests.md` (#462). Use the three silent opening pairs above with no later frames or narration. Supply fictional live, candidate and updated live notes plus an import requirement. Pair each claim with audience, evidence and ruling, including the missing-record control.

#### Verification
Run `cat plugins/brand-design/skills/brand-advertising-facts/references/canonical-tests.md plugins/brand-design/skills/brand-voice-facts/references/canonical-tests.md`. Walk the cases above. Only the mismatched opening and unsupported promises fail. Check that inferred examples remain separate from attributed prompts and make no measured audience claims.

### Step 2: Show compact source citations on the one-page Stack
level: L1

#### Do
For #463 add visible document-and-section slots or inline equivalents to the six tiers in `plugins/brand-design/skills/make-brand-stack/references/brand-stack-one-pager.md`. In `plugins/brand-design/skills/make-brand-stack/SKILL.md` show a fictional example outside the rendered sheet. Supply Root from 01-foundation/origin.md § Lineage and Expression from 03-identity/mark.md § Shape, 04-expression/layout.md § Grid and 05-voice/style.md § Tone, with a brief decision from each. Leave Product undefined. Apply the same convention in both modes.

#### Verification
Run `cat plugins/brand-design/skills/make-brand-stack/SKILL.md` then `python3 -c 'import re,sys; print(re.sub("<!--.*?-->","",sys.stdin.read(),flags=re.S))' < plugins/brand-design/skills/make-brand-stack/references/brand-stack-one-pager.md`. Compare the sample against each visible slot. Keep one text-only sheet, one thesis and at most 50 elaboration words per filled tier. Check the missing tier contains no placeholder or claimed evidence.

## Constraints
Use synthetic examples only. Preserve persona attributions, grounding markers, layer mapping and existing missing-tier language. Record changes under Differs from source in `plugins/brand-design/AGENTS.md`.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 938287e925a3
- Changed: see commits
- Commits: d5ccf67 T-1226: show how to record a fact and read a brand stack; 585fa88 T-1226: record lane T-1226-t1226
- Check: 1 (#461) silent opening pairs in brand-advertising-facts canonical-tests.md: pass
- Check: 2 (#462) product promise against release records in brand-voice-facts canonical-tests.md: pass
- Check: 3 (#463) visible citations on the Brand Stack: pass
- Follow-up: fix-now: plugins/brand-design/skills/brand-advertising-facts/references/cano... -> notes.md
