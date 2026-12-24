---
id: T-1299
issue: 672
title: "plugins: every agent is declared a reader or a writer, and designers get a read-only reviewer"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Outcome

2026-12-23 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 722135e28871
- Changed: see commits
- Commits: adb885e T-1299: packaging fails when it stops running the agent access check; 2dfe841 T-1299: every agent is listed as a reader or a writer; design:design-reviewer; c730821 T-1299: record lane T-1299-t1299
- Check: 1 One data file lists every agent once as reader or writer with a one-line reason: pass
- Check: 2 A check run by `check.sh --fast` fails and names the file: pass
- Check: 3 sdlc templates judged by role, list agrees with `SDLC_READONLY_ROLES`: pass
- Check: 4 `design:design-reviewer` has only Read, Grep, Glob and behaves as described: pass
- Check: 5 The 17 designer files do not change and are listed as writer: pass
- Check: 6 `plugins/design/AGENTS.md` says when to use the reviewer and when a designer: pass
- Check: 7 A case plants each failure of 2 and 3 with a clean neighbour and fails when its rule is removed: pass
- Follow-up: decide: .sdlc/config:13 gate_files does not list... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/check.sh:172 --changed does not select the... -> notes.md
- Follow-up: decide: plugins/design/agents/design-reviewer.md:1 has no model: line, so... -> notes.md
- Follow-up: decide: plugins/design/agents/design-reviewer.md:13 a live run of... -> notes.md
- Follow-up: note: plugins/design/.claude-plugin/plugin.json and README.md do not name... -> notes.md
- Follow-up: note: scripts/check_agent_access.py:91 the reader check does not look at... -> notes.md
- Follow-up: note: scripts/check-packaging.py:318 the added AttributeError catch is... -> notes.md
