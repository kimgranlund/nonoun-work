---
id: T-1383
issue: 763
title: "dev-tools: repo-organization lists every mention of a path and who is in the way"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1350]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1383-t1383
worktree: ../nonoun-work.wt/T-1383-t1383
---

## Goal
Repo-organization lists every mention of a path and who is in the way.

## Intent
- Do: one read-only script that prints the mentions of the paths that will move, sorted by kind, and who else works there.
- Non-goals: moving files; rewriting history or public addresses.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #748. Phase 0 of the skill already asks for a table of consumers, made by hand. Projects reported mentions that fail without a sound: a rule against editing built files still named the old folder after each of three moves. `check_move.py` in the skill `context-system` checks a planned move of documents. Read it, but do not depend on it: each skill has to work alone.

## Acceptance criteria
- [ ] 1. Kinds: import, path in settings or scripts, text for agents, rule that forbids or ignores, search pattern, old record, public address, file outside Git. Each kind says what would notice a break, and "nothing" is a possible answer.
- [ ] 2. Patterns are resolved: an ignore rule or a glob that matches a moved file counts, although it does not contain the name.
- [ ] 3. The output ends with what it did not read (binary files, paths put together at run time) and marks common words as uncertain.
- [ ] 4. A second part lists branches, worktrees and changed files that touch the folder and the commit each stands on. On a second run it says which moved on since the first. It never calls a folder unused because nobody claimed it.
- [ ] 5. It writes nothing in the repository.
- [ ] 6. Fixture repository and tests: one mention of every kind, a glob, a common word, a second worktree. Each kind is red alone when its rule is removed.
- [ ] 7. Phase 0 uses the script and says what to do by hand. For a small repository it says that a plain search is enough.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- Python standard library or plain Node only.
- Name the tests in the file for test commands that T-1350 introduced, in this skill's folder.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/dev-tools/skills/repo-organization/**`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`

## Outcome

2026-12-27 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 9473ca6ad18d
- Changed: see commits
- Commits: c84b5ad T-1383: no written-out path goes missing from the list, and places put together at run time are marked unsure; b6e6887 T-1383: repo-organization lists every mention of a path that will move, and who else works there; 02bdb76 T-1383: record lane T-1383-t1383
- Check: 1 Kinds, each saying what would notice a break: pass
- Check: 2 Patterns are resolved: pass
- Check: 3 The output ends with what it did not read and marks common words as uncertain: pass
- Check: 4 Branches, worktrees, changed files, what moved on, never "unused": pass
- Check: 5 It writes nothing in the repository: pass
- Check: 6 Fixture repository and tests, each kind red alone: pass
- Check: 7 Phase 0 uses the script, says what to do by hand, and a plain search for a small repository: pass
- Follow-up: fix-now: plugins/dev-tools/skills/repo-organization/scripts/path_mentions.py... -> notes.md
- Follow-up: note: rule proofs sampled: removing the net gave 40 failures, in_front 9... -> notes.md
