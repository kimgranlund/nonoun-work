---
id: T-1385
issue: 765
title: "context: context-system repeats trials with a fresh agent and scores the conclusion"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1385-t1385
worktree: ../nonoun-work.wt/T-1385-t1385
---

## Goal
Context-system repeats trials with a fresh agent and scores the conclusion.

## Intent
- Do: a small form for tasks, a way to run them with a fresh agent and a kept result that can be compared.
- Non-goals: automatic runs; paid runs without a yes.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #750. Wanted first by 6 of 10. `references/review/` already describes trials, and `scripts/replay.py` replays written routes without an agent. What is missing is a repeatable form for real tasks. Cases: "Can a customer use it today?", where the agent read the right text and answered yes because it was approved; "make a small page for X", where the agent built its own buttons. In 48 runs of one project 9 went astray.

## Acceptance criteria
- [ ] 1. A task file holds the task in the person's own words, the right conclusion, the text that supports it and what must not happen. A check refuses a task that contains its own answer, or names the file that holds it.
- [ ] 2. The result scores three things apart: found the text, right conclusion, evidence given. A right answer without the text is not counted as found.
- [ ] 3. Steps for Claude Code and Codex: a fresh agent gets only the task and the repository, and the number of runs and the cost are named before the start and need a yes.
- [ ] 4. Results are kept with the commit and the host. A comparison names what got better, worse or varies between runs, and never reads one run as proof.
- [ ] 5. A command says that the entry files changed since the last trial.
- [ ] 6. When nothing is prepared, the steps propose five tasks from past mistakes. For a small repository, three are enough.
- [ ] 7. Tests for the file check and the comparison, each rule red alone. One real trial with at most three runs of a read-only agent on this repository stands in the report.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/context/skills/context-system/**`
- Shared: `changelog.d/**`, `plugins/context/AGENTS.md`
