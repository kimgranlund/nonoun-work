---
id: T-1379
issue: 759
title: "design: fill-worksheet asks 'is this right?' and has a short way in the chat"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1378]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-28
branch: lane/T-1379-t1379
worktree: .worktrees/T-1379-t1379
---

## Goal
Fill-worksheet asks "is this right?" and has a short way in the chat.

## Intent
- Do: a kind of field for what agents assumed, and written steps for few values in the chat.
- Non-goals: finding assumptions by script.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #732. One project judged 148 assumed choices in one evening: 53 were wrong for the person, and all had green tests. Another approved 402 guesses. In three projects the recommended answer was taken in most cases. Below about 10 to 20 values projects used the chat.

## Acceptance criteria
- [ ] 1. A third kind of field holds one plain sentence about the product as it is, how sure the agent is, and likely alternatives. Keep is one click, change opens the alternatives and a free text, and "wrong question" with a reason is an answer of its own.
- [ ] 2. The copied answers say for each whether it was confirmed, changed, or a question that was wrong. A guess that was confirmed is recorded as "confirmed from a guess".
- [ ] 3. The steps say how an agent collects assumptions, which come first (hard to undo, seen by many) and that a "change" is a piece of work and not a value to write back.
- [ ] 4. The person can see how many they kept without opening the alternatives. Nothing is chosen in advance.
- [ ] 5. The short way: up to about 15 values, in rounds of at most four, each with its source, and one record in the same form as the copied answers, which `reconcile.mjs` accepts.
- [ ] 6. Tests for the new kind in schema, page data and `reconcile.mjs`, each red alone when its rule is removed.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- `SKILL.md` has 15,337 of at most 18,000 characters: longer parts go into a file under `references/`. The gate runs `node --test scripts/reconcile.test.mjs` for this skill.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/fill-worksheet/**`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`
