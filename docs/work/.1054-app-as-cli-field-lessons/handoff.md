---
id: T-1054
issue: 194
title: "app-as-cli carries the lessons from building Stemma and NOISE"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []
created: 2026-12-17
claimed_by: claude-cloud-thread 2026-12-17
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`dev-tools:app-as-cli` carries what two apps built from it (Stemma, a browser type editor, and NOISE, a browser modular synth) learned the hard way, filed as the field-notes log #194 and the gap issues #195, #197, #198, #199 and #201.

## Context
- Scope: `plugins/dev-tools/skills/app-as-cli/` only.
- SKILL.md is at 17,287 of the 18,000 characters `scripts/check-packaging.py` allows, so new material goes in `references/`, with short pointers in SKILL.md (`plugins/dev-tools/AGENTS.md`: move whole sections into references instead of trimming).
- app-as-cli is a general-purpose knowledge skill (Kim, 2026-12-17): the references state each lesson as a pattern for any app, with neutral examples, and name neither source app. No dated evidence tree ships: the evidence stays in the issues, and the reference links the log.
- Protocol facts (MCP, WebMCP) are second-hand from the two apps' records; the reference gives each its date and says to read the live spec again before relying on it.

## Acceptance criteria
- A reference covers the policy gate's side doors, caller versus surface, marks that only tighten, proposals that outlive the process, and concurrent person and agent edits (#195).
- `references/the-doors.md` covers file-backed and long-lived hosts, shell-binary hygiene, host-only code, and a cross-adapter parity test as D2's main check (#197).
- A dated protocol reference covers MCP's two eras and WebMCP's two shapes (#198).
- The language lessons (#199) and the plan, script, pipe and describe lessons (#201) are in a reference with a check or negative control where one applies.
- SKILL.md points at each new reference from the part it extends, and stays under the size limit.
- `python3 scripts/check-packaging.py` passes and `git diff --check` is clean.

## Outcome

2026-12-17 · lane: cloud project thread (PR #202), merged locally by the factory · verifier: verifier-L2 (opus), independent of the thread's own Sonnet verifier · base: f35f07988
- Changed: `app-as-cli` gains references `policy-gate.md`, `protocols.md`, `language.md`, `replay.md` and a longer `the-doors.md`, with pointers from SKILL.md (17,714 characters).
- Commits: 3ed602046, 03a89564c, d247072e7 (PR #202)
- Check: criteria 1 to 6: pass (`.sdlc/runtime/tasks/1054-app-as-cli-field-lessons/verifier-L2.md` in the PR worktree records)
- Closed by hand: the ticket was made in a cloud thread with no ticket issue, so `tickets.py close` and `push` refuse it; id ref `refs/sdlc/ids/T-1054` reserved by the factory.
