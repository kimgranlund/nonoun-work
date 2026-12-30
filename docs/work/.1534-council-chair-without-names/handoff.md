---
id: T-1534
issue: 1052
title: "brand-design: the chair of a council does not learn who said what"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
The chair orders the findings by their weight and not by their author.

## Intent
- Do: let a separate step hand the findings to their owners, and give the chair only the findings without names.
- Non-goals: other critics, another vote, a third round.
- Done when: the criteria below hold.

## Context
Decided by the maintainer on 2026-12-30, on the review of the open choices (#1031, `docs/reports/2026-12-30-open-choices.md`, question 1): "Separate the roles (Recommended)". The chair gets the list of who owns which finding, because it hands each critic their own findings (note 1814). On Codex `council_codex.py` keeps `participants_by_handle` in the same package.

## Acceptance criteria
- [ ] 1. What the chair gets holds no name of a critic and no list of owners, on Claude Code and on Codex. A check looks for both in the finished text and fails when one is in it.
- [ ] 2. Each critic still gets exactly their own findings with their own severity.
- [ ] 3. The names come back only after the chair has ended, for the final report.
- [ ] 4. A finding that names its author in its own words is passed on without the name, or the run says that it could not be done.
- [ ] 5. The recorded calibration still passes, and the rules in `council-rules`, `check-brand-council` and the chair agent say the same.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/brand-design/agents/council-chair-agent.md`, `plugins/brand-design/scripts/council_codex.py`, `plugins/brand-design/scripts/council_check.py`, `plugins/brand-design/skills/council-rules/**`, `plugins/brand-design/skills/check-brand-council/**`, `plugins/brand-design/scripts/calibration_check_deliberation.py`, `plugins/brand-design/AGENTS.md`, `plugins/brand-design/scripts/_council/test.py`, `plugins/brand-design/scripts/_council/test_check.py`, `plugins/brand-design/agents/brand-judge.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1534: Read in full. In batch 3 the long check (46 jobs) and the design check passed on the joined commit. My own trial with all eleven critic names also passed on the repaired head. Commit d28e62964cb9515f2a048172c8cf9bbe9dcf532c is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
