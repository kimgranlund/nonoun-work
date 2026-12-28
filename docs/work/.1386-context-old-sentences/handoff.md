---
id: T-1386
issue: 766
title: "context: context-system finds the old sentence after a decision and shows what holds each rule"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1385]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-28
branch: lane/T-1386-t1386
worktree: .worktrees/T-1386-t1386
---

## Goal
Context-system finds the old sentence after a decision and shows what holds each rule.

## Intent
- Do: a search that starts from a changed decision, and a one-page table of rules.
- Non-goals: rewriting the sentences; proving that none is left.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #750. Wanted first by 2 of 10 and second by 5. Every name in such a sentence exists, so a link check stays green. Cases: "without asking" in a release guide after the rule became "only when asked"; "38 icons" where there are 43; two opposite rules in one guide.

## Acceptance criteria
- [ ] 1. The input is the old and the new decision in one sentence each, and words that people use for them. The command lists sentences that may still say the old thing with file, line and why, and leaves out folders of history.
- [ ] 2. Numbers and hand-kept lists that can be counted are counted and compared, from a small list of pairs (sentence, command or folder).
- [ ] 3. Texts outside the repository that hold the same rule can be named and are listed as "look at it by hand".
- [ ] 4. The output calls itself a list of hints, says which texts it read, and gives the agent the step of reading each.
- [ ] 5. A template for the table: rule, what notices a break, an example that must fail, and "trust alone" as an honest answer. The steps say to run each named check with its bad example once.
- [ ] 6. Tests with the three cases from Context and one sentence in quite different words, which must appear under "not found by this method". Each rule is red alone when removed.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/context/skills/context-system/**`
- Shared: `changelog.d/**`, `plugins/context/AGENTS.md`

## Outcome

2026-12-28 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 5c02e980e527
- Changed: see commits
- Commits: b304c53 T-1386: record lane T-1386-t1386
- Check: 1 Input is old and new decision plus words; lists sentences with file, line, why; leaves out history: pass
- Check: 2 Numbers and hand-kept lists are counted and compared from a list of pairs: pass
- Check: 3 Outside texts can be named and are listed to look at by hand: pass
- Check: 4 Output calls itself hints, says which texts it read, gives the agent the step of reading each: pass
- Check: 5 Table template and the step to run each named check with its bad example once: pass
- Check: 6 Tests with the three cases and the different-words sentence; each rule is red alone when removed: pass
- Deviation: loosened check approved: kim: "Advisor decides" (27 Dec); advisor review: the test_check.py of main pins "route replay 11 of 11"; the lane adds two route cases and pins 13 of 13; it was the only failure of 130 jobs; nothing is removed or loosened: gate files: plugins/context/skills/context-system/tests/test_check.py: main's own checks refused the change
- Follow-up: decide: plugins/context/skills/context-system/SKILL.md:3 the skill... -> notes.md
- Follow-up: note: plugins/context/skills/context-system/scripts/old_sentences.py:285... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1386-context-old-sentences/removals.txt the... -> notes.md
- Follow-up: note: the builder's "868 removals, 0 survive" was not repeated in full... -> notes.md
- Follow-up: note: ../../../.local/state/sdlc/gate-lock/receipts/4bef69a77e22018359a19... -> notes.md
