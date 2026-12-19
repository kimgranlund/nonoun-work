---
id: T-1113
issue: 304
title: "port-zombie-sweep: owned lifecycle for disposable servers"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1113-t1113
worktree: ../nonoun-work.worktrees/T-1113-t1113
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`port-zombie-sweep` shows how a disposable server avoids becoming an orphan: loopback on port zero, readiness, the assigned address, and an owned teardown (#295).

## Context
- Source: issue #295 (P2).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/dev-tools/AGENTS.md` before editing. Keep each `SKILL.md` under its size limit by moving sections to `references/`.
- Examples and fixtures are synthetic. Name no real product, person or private project.
- Target: `plugins/dev-tools/skills/port-zombie-sweep/`. The read-only sweep and its approval rule for other processes stay as they are.

## Do
- Add the prevention example: two concurrent fixtures with unique addresses and distinct response markers; success, failure, startup error and cooperative cancellation each awaiting teardown with the listener gone; subprocess ownership kept, with what a supervisor can clean after abrupt termination and a report of survivors when ownership is unclear; a separate long-running listener that neither teardown nor the sweep stops.
- If the example is runnable, put it under `scripts/` with its command.

## Acceptance criteria
- SKILL.md links the prevention example, and the example states the unrelated-listener control.
- Any added script runs from its stated command and leaves no listener behind (`lsof` or equivalent in the result).
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 8733f6226075
- Changed: see commits
- Commits: 4ab3fb1 T-1113: port-zombie-sweep owned lifecycle for disposable servers; 481ccda T-1113: record lane T-1113-t1113
- Check: 1 SKILL.md links the prevention example, and the example states the unrelated-listener control: pass
- Check: 2 Any added script runs from its stated command and leaves no listener behind (lsof or equivalent i...: pass
- Check: 3 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: decide: plugins/dev-tools/skills/port-zombie-sweep/scripts/owned_servers.py... -> notes.md
- Follow-up: decide: The process deviation check redck.py deviations printed no lines... -> notes.md
- Follow-up: note: plan gate issue 304 comment "separate harness owns a long-running... -> notes.md
- Follow-up: note: plan gate "cleanup at acquisition, single teardown path, bounded... -> notes.md
- Follow-up: note: plan gate "subprocess keeps handle, run id, endpoint; abrupt-exit... -> notes.md
- Follow-up: note: plan gate "probe control throughout, including after the read-only... -> notes.md
- Follow-up: note: plan gate "swap expected markers to show open port alone gives a... -> notes.md
- Follow-up: note: plan gate "all four exits leave zero owned listeners, control... -> notes.md
- Follow-up: note: plan gate "report unsupported sweep checks separately; report... -> notes.md
- Follow-up: note: maintainer safety check, bind: met -> notes.md
- Follow-up: note: maintainer safety check, signals: met -> notes.md
- Follow-up: note: maintainer safety check, sweep.py: met -> notes.md
- Follow-up: note: source issue 295 acceptance checks four: met by the same evidence... -> notes.md
