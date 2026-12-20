---
id: T-1164
issue: 364
title: "feature: sdlc: ship the emoji anchor examples with the plugin"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1164-t1164
worktree: ../nonoun-work.worktrees/T-1164-t1164
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Plugin users can look up an example line for each of the 20 emoji anchors, not only the set and its meanings.

## Context
The talk block's rule 3 names the closed emoji set with one-word meanings. The example line per anchor lives in `docs/references/visual-anchors.md`, a document of this repository only, so no consumer gets it. A consumer's root `AGENTS.md` cannot link into the versioned plugin cache, so delivery needs a design: for example a plugin reference the session agents and the `sdlc-feed` style read by `${CLAUDE_PLUGIN_ROOT}`, or a file onboard writes into the consumer repo. Follows the talk-block-in-AGENTS.md ticket.

Outcome metric: sessions outside this repository that can read an example line per anchor, before: 0.

Files: `.claude/agents/nonoun-author.md` (its pointer to the moved example table)

## Acceptance criteria
- [ ] The example table has one home inside `plugins/sdlc/`, and `docs/references/visual-anchors.md` points to it or is removed with its links repaired.
- [ ] A session agent and the `sdlc-feed` style in a consumer repo can reach it by a path that resolves on Claude; Codex reach is stated as verified or unverified.
- [ ] A check fails when the table's anchors and the talk block's closed set differ, shown with a negative control.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 033a9cfaaf4b
- Changed: see commits
- Commits: df8a644 T-1164: ship the emoji anchor examples with the sdlc plugin; 22b6588 T-1164: record lane T-1164-t1164
- Check: 1 The example table has one home inside `plugins/sdlc/`, and `docs/references/visual-anchors.md` po...: pass
- Check: 2 A session agent and the `sdlc-feed` style in a consumer repo can reach it by a path that resolves...: pass
- Check: 3 A check fails when the table's anchors and the talk block's closed set differ, shown with a negat...: pass
- Follow-up: note: redck.py deviations printed no process deviation lines. -> notes.md
- Follow-up: note: docs/planning/author-output-block-draft.md:16 and :37 still name... -> notes.md
