---
id: T-1109
issue: 300
title: "brand-rubrics: unmeasured recognition apart from failed tests"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1109-t1109
worktree: ../nonoun-work.worktrees/T-1109-t1109
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The visual identity rubric treats missing audience recognition evidence as unmeasured, apart from a failed recognition test (#286).

## Context
- Source: issue #286 (P1). D1 and D3 of `skills/brand-rubrics/references/rubric-visual-identity.md` cap the score on buyer recognition.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/brand-design/AGENTS.md` before editing. A local change from the source is recorded there as earlier tickets did. A skill in another plugin is named, never linked. Never open a `.name-map*` file.
- Examples and fixtures are synthetic. Name no real brand, client or person.
- Targets: that rubric and `skills/brand-rubrics/references/evaluation-posture.md`.

## Do
- Split observable design characteristics, system coherence and acquired audience recognition. Keep the de-label and color recall tests where evidence exists. Mark absent recall evidence unmeasured, with no automatic cap and no unearned credit, and say how that shows in a score or summary. Keep an observed failure under its rule, and keep a reviewer's visual judgment apart from buyer research.
- Add a worked example scoring one identity under no study, a documented negative result and a documented positive result, and a wordmark-removed coherence check naming the evidence still needed.

## Acceptance criteria
- The rubric and evaluation-posture.md state the unmeasured rule, and the worked example shows all three evidence conditions with their scores.
- If calibration fixtures read D1 or D3, `(cd plugins/brand-design && python3 -I scripts/calibration_check_design.py selftest)` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 1dc960ca60ce
- Changed: see commits
- Commits: 0fa51b3 T-1109: brand rubrics score unmeasured recognition apart from failed tests; 37d93c2 T-1109: record lane T-1109-t1109
- Check: 1 The rubric and evaluation-posture.md state the unmeasured rule, and the worked example shows all ...: pass
- Check: 2 Calibration selftest (conditional on fixtures reading D1 or D3): pass
- Check: 3 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: decide: plugins/brand-design/skills/brand-rubrics/references/rubric-visual-... -> notes.md
- Follow-up: decide: plan gate 1 separate craft, coherence, acquired recognition... -> notes.md
- Follow-up: decide: plan gate 2 unmeasured: denominator, summary, no cap, no credit... -> notes.md
- Follow-up: decide: plan gate 3 one synthetic identity, three columns, scores, caps... -> notes.md
- Follow-up: decide: plan gate 4 wordmark removed on two applications, research still... -> notes.md
- Follow-up: decide: plan gate 5 the two wrong readings: met -> notes.md
- Follow-up: decide: plan gate 6 a documented negative still triggers the cap: met -> notes.md
- Follow-up: decide: plan gate 7 calibration fixtures for D1 or D3, selftest: met -> notes.md
- Follow-up: decide: plan gate 8 AGENTS.md divergence recorded; synthetic names... -> notes.md
- Follow-up: decide: plan gate 9 build report with failing control: partly met -> notes.md
- Follow-up: decide: plan gate 10 evidence terms consistent with rollout review #299... -> notes.md
