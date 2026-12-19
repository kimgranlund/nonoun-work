---
id: T-1096
issue: 271
title: "checks-that-bite: simulated vs native, rollback and retry, harness effects"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1095]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1096-t1096
worktree: ../nonoun-work.worktrees/T-1096-t1096
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`checks-that-bite` has three worked examples: simulated versus native evidence (#257), partial failure, rollback and retry in multi-step writes (#259), and a test harness that changes the behavior under test (#261).

## Context
- Sources: issues #257 (P0), #259 (P0) and #261 (P1).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Put each worked example in a `references/` file of the skill and add one pointer line to SKILL.md, so the skill body and the sdlc skill listing stay inside their caps (`scripts/check-packaging.py`). These skills are preloaded into roles: keep the pointer short.
- Examples are synthetic and project-neutral. Name no real product, person or private project.
- Read `plugins/sdlc/AGENTS.md` (Checks) before editing.
- Target: `plugins/sdlc/skills/checks-that-bite/` (one `references/` file per example, or one file with three sections), with a cross-reference from `checking-rules` for #257.

## Do
- #257: an example verdict across unit, simulated host, integration and native run, each naming its artifact; a stubbed Undo proves invocation only; a native criterion stays unverified with the exact outstanding check named.
- #259: failures injected before the first write, midway and during commit; cleanup removes only the attempt's objects and keeps prior data and selection; cleanup failure reported with a recovery path; retry yields exactly one result; disabled cleanup as the negative control.
- #261: the cache example (server-side request counts, interception that disables the cache), plus short notes on fake clocks, mocked permission prompts and dev-only asset loading, and when an integration check is needed.

## Acceptance criteria
- `plugins/sdlc/skills/checks-that-bite/SKILL.md` links each of the three examples, and each example states its negative control.
- `plugins/sdlc/skills/checking-rules/SKILL.md` or its reference cross-links the simulated-versus-native example.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` passes.
- `python3 plugins/sdlc/scripts/prompt_lint.py` and `python3 scripts/check-packaging.py` pass.
