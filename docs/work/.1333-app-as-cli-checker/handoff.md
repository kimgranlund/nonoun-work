---
id: T-1333
issue: 706
title: "dev-tools: app-as-cli checks an app: missing commands, undo, direct writes"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-25
claimed_by: nonoun-author 2026-12-25
branch: lane/T-1333-t1333
worktree: ../nonoun-work.wt/T-1333-t1333
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A project can run one program that shows where its ways in, its undo and its writes break the rules of `app-as-cli`.

## Intent
- Do: a checker in the skill, two example apps that prove it, and its place in the audit of the skill.
- Non-goals: reading an unknown app's source to find its commands; a core as code; rules for servers and several users.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/dev-tools/app-as-cli.md`, accepted on 2026-12-25 from two answers on #705. Read "Proposal", part 1, first. The checker cannot read an unknown app, so the project gives it its commands, its ways in and a runner that runs lines in a fresh session and prints a digest of the document after each. `plugins/dev-tools/skills/app-as-cli/references/registry.md` and `the-doors.md` say what a declaration and a surface manifest hold today; use their words and field names where they fit.

## Acceptance criteria
- [ ] 1. The checker takes the commands, the ways in and the runner in one documented format, and refuses a wrong or empty input with a message that names the field. It needs only the standard library.
- [ ] 2. Reach: a command that is missing from a way in without a written reason fails, and so does a reason for a command that is there or does not exist.
- [ ] 3. Undo: for each command that undo covers, its example is run and undone. It fails when the example is refused, changes nothing, or undo does not bring the digest back. A missing declared inverse alone is no failure. A command that undo does not cover must name its protection: ask, refuse or keep a copy.
- [ ] 4. Direct writes: a write call that the project names, found outside the places it allows, fails with file and line. A name that is found nowhere at all is reported, so that a typing error does not pass.
- [ ] 5. Same words: an argument name with another type or another stated meaning in two commands is listed for a person and does not fail.
- [ ] 6. One option plants a fault per check in a copy of the project's input and fails when a check stays green. A refused call, an empty list and an empty digest never count as a pass. The report ends with what was not checked.
- [ ] 7. Two example apps ship with the skill: one passes, and one holds a fault per check, each reported by name. The proof runs as a job in the gate.
- [ ] 8. The audit in `SKILL.md` names the checker, and `SKILL.md` stays under its size limit.

## Constraints
- `SKILL.md` has 101 characters left. Move text to `references/` instead of dropping a rule.
- Each rule has a case that fails without it.
- Files: `plugins/dev-tools/skills/app-as-cli/scripts/**`, `plugins/dev-tools/skills/app-as-cli/examples/**`, `plugins/dev-tools/skills/app-as-cli/references/checker.md`, `plugins/dev-tools/skills/app-as-cli/SKILL.md`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`, `plugins/sdlc/scripts/check.sh`, `scripts/skill-independence.json`

## Outcome

2026-12-25 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: baa2d0856846
- Changed: see commits
- Commits: e003c05 T-1333: each planted fault is caught for its own reason; 51af501 T-1333: a checker for apps built with app-as-cli; e85e5c5 T-1333: record lane T-1333-t1333
- Check: 1 Input in one documented format, a wrong or empty input refused by field, standard library only: pass
- Check: 2 Reach: pass
- Check: 3 Undo: pass
- Check: 4 Direct writes: pass
- Check: 5 Same words: pass
- Check: 6 Planted faults, no false pass, report ends with what was not checked: pass
- Check: 7 Two example apps and a gate job: pass
- Check: 8 The audit names the checker, `SKILL.md` under its limit: pass
- Follow-up: note: plugins/dev-tools/skills/app-as-cli/scripts/check_app.py:321... -> notes.md
- Follow-up: note: docs/references/sdlc-internals.md:272 the list of proofs that judge... -> notes.md
- Follow-up: note: the full check.sh was not run -> notes.md
