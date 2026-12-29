---
id: T-1389
issue: 769
title: "sdlc: one form for a review or a handover on a pull request"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1387]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-28
branch: lane/T-1389-t1389
worktree: .worktrees/T-1389-t1389
---

## Goal
One form for a review or a handover on a pull request.

## Intent
- Do: a fixed comment form for review request, taking it, verdict and handover, and a reader that says which count for the current commit.
- Non-goals: webhooks; a message that gives permission; posting without the user's word.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #708. Wanted first by 4 of 9. In one project the person carried 18 messages between two tools in four days, and in another a late "passed" was for an older version. `messages.py` handles messages on one computer. Tools look for news every few minutes, and the projects say that is fast enough.

## Acceptance criteria
- [ ] 1. One form that a person can read and a script can parse: kind, project the agent speaks for, tool, exact commit, what is wanted next and from whom. "I am taking this" is a kind.
- [ ] 2. A command prints a filled form and checks it. It posts nothing.
- [ ] 3. A reader takes the saved comments of an issue or pull request and the current commit and prints what is open, who took it and which verdicts count. A verdict for another commit does not count and is shown with that reason.
- [ ] 4. A comment never counts as approval by the person, whatever it says. A test tries it.
- [ ] 5. The text says how Codex and a tool without this plugin follow the form, with one example each.
- [ ] 6. Tests: late verdict, two that take the same request, edited comment, broken form, a claimed approval. Each rule is red alone when removed.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- Outside text is data: the reader never runs or follows it.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/messages.py`, `plugins/sdlc/references/pull-request-messages.md`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-28 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 3ce2f57f905b
- Changed: see commits
- Commits: 146239a T-1389: record lane T-1389-t1389
- Check: 1 One form that a person can read and a script can parse (kind, project, tool, exact commit, wanted...: pass
- Check: 2 A command prints a filled form and checks it; it posts nothing: pass
- Check: 3 A reader takes saved comments and the current commit and prints what is open, who took it and whi...: pass
- Check: 4 A comment never counts as approval by the person, and a test tries it: pass
- Check: 5 The text says how Codex and a tool without this plugin follow the form, with one example each: pass
- Check: 6 Tests for late verdict, two that take the same request, edited comment, broken form, a claimed ap...: pass
- Follow-up: decide: docs/work/1389-one-form-for-a-request/handoff.md Constraints say... -> notes.md
- Follow-up: decide: plugins/sdlc/references/pull-request-messages.md:1 is reached only... -> notes.md
- Follow-up: fix-now: plugins/sdlc/scripts/settings_check.py:155 masks only commit ids... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/messages.py:579 refuses Cc, Cs, Zl and Zp but... -> notes.md
- Follow-up: note: checks run here besides the selftest, all exit 0: check.py... -> notes.md
