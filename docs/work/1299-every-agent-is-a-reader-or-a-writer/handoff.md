---
id: T-1299
issue: 672
title: "plugins: every agent is declared a reader or a writer, and designers get a read-only reviewer"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1298]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-23
claimed_by: nonoun-author 2026-12-23
branch: lane/T-1299-t1299
worktree: ../nonoun-work.wt/T-1299-t1299
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Whether an agent of these plugins may change files is a decision on record that a check compares with the tools it has.

## Context
The seven plugins ship 67 agent files. In `sdlc` the readers have no Edit tool and a hook limits Write to their report. The agents of `brand-design` and `rsi` have only the tools they are given. The 17 designers of `design` declare nothing, so one asked for a critique can also change files. Nothing notices when a new agent leaves its access open.

The designer files are kept identical to their source (`plugins/design/AGENTS.md`, Agents), so the declaration cannot go into them. A read-only copy of each would add 17 entries to every session's agent list; one reviewer that reads the designer's file adds one.

## Acceptance criteria
- [ ] 1. One data file outside the agent files lists every `plugins/*/agents/*.md` once, as `reader` or `writer`, each with a reason of one line. A session agent (factory, live, hybrid, messenger) is listed by what it may do.
- [ ] 2. A check, run by `check.sh --fast`, fails and names the file when: an agent file is not listed; a listed file does not exist; a `reader` can use Edit or NotebookEdit; a `reader` can use Write and is not one of the `sdlc` roles in `SDLC_READONLY_ROLES`, whose Write the hook limits.
- [ ] 3. An `sdlc` role template without a level (`verifier.md`) is judged by its role, since the generated level files carry the tool line. A `reader` of `sdlc` that `SDLC_READONLY_ROLES` leaves out fails, and so does a `writer` it lists.
- [ ] 4. A new agent `design:design-reviewer` has only Read, Grep and Glob. Its caller names one of the 17 designers and the work to look at; it reads that designer's file and returns a critique through that designer's thinking. With no designer named, or an unknown one, it says which exist and stops. It says it cannot open a page in a browser, so it judges files and screenshots it is given.
- [ ] 5. The 17 designer files do not change. They are listed as `writer`.
- [ ] 6. `plugins/design/AGENTS.md` says when to use the reviewer and when a designer.
- [ ] 7. A case plants each failure of 2 and 3 with a clean neighbour, and each fails when its rule is removed.

## Constraints
- Starts after T-1298 has landed.
- Out of scope: what a reader does through a shell command (T-1300), and the modes of `ui-designer`.
- No GitHub writes, no CI, no paid calls, no installs. A live run of the reviewer is reported UNVERIFIED.
- Files: `scripts/agent-access.json`, `scripts/check_agent_access.py`, `scripts/check-packaging.py`, `plugins/design/agents/design-reviewer.md`
- Shared: `changelog.d/**`, `plugins/design/changelog.d/**`, `plugins/design/AGENTS.md`, `docs/references/maintainer-guide.md`
