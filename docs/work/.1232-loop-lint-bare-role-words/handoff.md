---
id: T-1232
issue: 567
title: "bug: sdlc: the loop lint flags a prompt for naming a role"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1232-t1232
worktree: ../nonoun-work.worktrees/T-1232-t1232
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`plan_check.py loop` flags polling of runs and passes a short, named list of phrases where a role or landing word describes something else. Any other mention of a role, a lane or a driver action is still flagged.

## Context
T-1188 (#503) replaced the status-word match with `STATUS_LOOP_RE` (`plan_check.py` 246), a list of bare nouns such as `builder`, `planner`, `role` and `landing`. The build noted that a prompt which only names one of them, with nothing polled, is flagged too.

Replanned once, 2026-12-20: the second criterion said "prompts such as" and gave no boundary, so four builds were each too wide or too narrow. A list of polling words lost real polls (attempts 1 and 2), so the rule is the base match minus the named phrases.

## Acceptance criteria
- [ ] Prompts that poll lanes, roles or driver actions on a fixed interval still fail: keep every #503 case.
- [ ] A prompt at 1h passes when its only matches are inside these phrases, singular or plural, and fails on the base: `landing` followed by `page`, `hero` or `copy`; `<role> job` followed by `listing`, `posting`, `opening` or `ad`; `job` followed by `listing`, `posting`, `opening` or `ad` and then `for <role>`. `Review the landing page copy` and `Summarize new builder job listings` are two of them.
- [ ] Everything outside that list keeps its base result, `<role> job(s)` alone, `lane positions` and `<role> vacancies` included.
- [ ] `python3 plugins/sdlc/scripts/check.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only, with fixtures in temporary folders. Never contact real GitHub.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 46cfeded7ffd
- Changed: see commits
- Commits: 4efec10 T-1232: two overlapping phrases are both exempt (#567); 8d81cbe T-1232: the accepted phrases are a named list (#567); c59180f T-1232: replan, the accepted phrases are a named list; bed740c T-1232: exempt only landing page and role job listing (#567); 24d8288 T-1232: keep the base match, exempt only a role word that names another noun (#567); 6bc1a71 T-1232: driver prompts need no cue, and a stop clause is not one (#567); 1fc9747 T-1232: the loop lint flags polling, not a role name (#567); 92410e3 T-1232: record lane T-1232-t1232
- Check: 1 Prompts that poll lanes, roles or driver actions on a fixed interval still fail, every #503 case ...: pass
- Check: 2 A prompt at 1h passes when its only matches are inside the named phrases, singular or plural, and...: pass
- Check: 3 Everything outside that list keeps its base result: pass
- Check: 4 `check.py` and `git diff --check` pass, CHANGELOG Unreleased names the change: pass
- Follow-up: note: plugins/sdlc/scripts/plan_check.py:253 <role> is read as the six... -> notes.md
