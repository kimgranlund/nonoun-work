---
id: T-1170
issue: 370
title: "sdlc: digest.py collects a period of releases as JSON"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1170-t1170
worktree: ../nonoun-work.worktrees/T-1170-t1170
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`digest.py collect` prints one JSON object describing a period of releases: releases, CI runs, tickets, costs and links, with every unread field listed as unknown.

## Context
Wave 1 of the ship digest plan (`docs/planning/ship-digest.md`, "The JSON contract"). The contract table there names each field and its source: tags, release reports (`Marketplace release:` line, Contents and Verification tables), `gh run view --json`, ticket handoffs (title segment gives the plugin), the `T-<n>: record lane` commit time, merge commits, and `runs.jsonl` (`cost_usd`, `cost_estimated`). Learnings are a separate ticket; this one emits `learnings: []`.

Schema home (maintainer, 2026-12-19): the JSON Schema lives with the design `ship-digest` skill as the page's input contract, and sdlc keeps a generated copy for its selftest. The schema and its copy land with the `ship-digest` skill ticket; this ticket follows the plan's contract table and its selftest checks the field names and types the table gives.

## Acceptance criteria
- [ ] `python3 plugins/sdlc/scripts/digest.py collect --since 2026-12-19 --until 2026-12-19` prints JSON with every field of the plan's contract table; the six releases 1.0.59 to 1.0.64 are present with their CI runs, tickets and costs.
- [ ] A field the collector cannot read appears in `unknown` and never as a guessed value; shown by a selftest case with `gh` unavailable.
- [ ] `digest.py selftest` runs on a synthetic repo; a committed sample of 2026-12-19 output (`plugins/sdlc/scripts/fixtures/digest-2026-12-19.json` or the repository's fixture home) exists for the page skill.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: e8f04af1d38f
- Changed: see commits
- Commits: c035c15 T-1170: digest.py collects a period of releases as JSON; 2d1a463 T-1170: record lane T-1170-t1170
- Check: 1 `collect --since 2026-12-19 --until 2026-12-19` prints every contract field; releases 1.0.59 to 1...: pass
- Check: 2 an unreadable field is in `unknown`, never a guessed value; selftest case with gh unavailable: pass
- Check: 3 `digest.py selftest` on a synthetic repo; a committed 2026-12-19 sample exists: pass
- Follow-up: decide: the plugin rule goes past the plan's contract row second segment... -> notes.md
- Follow-up: note: the output lists 41 unknown paths, mostly local_checksn.seconds or... -> notes.md
- Follow-up: note: the builder's 76-job check.sh --changed run was not repeated by me... -> notes.md
