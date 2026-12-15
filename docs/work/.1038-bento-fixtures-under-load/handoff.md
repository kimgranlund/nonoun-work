---
id: T-1038
issue: 165
title: "Bento fixture checks hold under load"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1038-t1038
worktree: ../nonoun-work.worktrees/T-1038-t1038
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`ui-showcase-bento` fixture checks give the same verdict on a loaded host as on an idle one: a sheet that passes idle never fails only because headless Chrome was slow.

## Context
- Scope: `plugins/design/skills/ui-showcase-bento/scripts/check-fixtures.mjs`, `scripts/bento.test.mjs`, the skill's AGENTS.md row.
- Seen in waves 9 and 10 (2026-12-14): the fixture checks went red under concurrent lanes and green alone. `check-fixtures.mjs:73` runs Chrome with `--dump-dom --virtual-time-budget=3000` and a 60 s timeout; under load the dump can come back before layout settles, or time out.
- Fix the cause, not with a blanket retry: for example, wait for a ready marker the sheet sets after measuring, and retry once only on a Chrome timeout or empty dump, naming the retry in the output. A real layout failure must still fail on the first run.
- outcome metric: red runs out of 5 under load, before: [U] (observed, not counted).

## Acceptance criteria
- (red) With 4 parallel copies of `node scripts/check-fixtures.mjs` running at once, 5 rounds in a row all exit 0; the report gives the load average during the runs.
- A broken fixture copy still fails on its first attempt with its own error, under the same load.
- `node --test` in the skill and `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exit 0.

## Outcome

2026-12-14 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: bdb89c41ee3b
- Changed: see commits
- Commits: f775a6d T-1038: bento fixture checks hold under load; 68beee0 T-1038: record lane T-1038-t1038
- Check: 1 (red) With 4 parallel copies of `node scripts/check-fixtures.mjs` running at once, 5 rounds in a ...: pass
- Check: 2 A broken fixture copy still fails on its first attempt with its own error, under the same load: pass
- Check: 3 `node --test` in the skill and `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exit 0: pass
