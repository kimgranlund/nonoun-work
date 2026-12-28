---
id: T-1386
issue: 766
title: "context: context-system finds the old sentence after a decision and shows what holds each rule"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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
