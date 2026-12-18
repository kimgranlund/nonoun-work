---
id: T-1079
issue: 230
title: "Resolve the nine open decide follow-ups"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1079-t1079
worktree: ../nonoun-work.worktrees/T-1079-t1079
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Resolve the nine `- decide:` follow-ups in `docs/work/NOTES.md` that `docs/work/ROADMAP.md` lists under Open follow-ups: fix each one that is a small, in-scope correction, and record a one-line decision for each that needs none. The maintainer chose one cleanup ticket on 2026-12-17.

## Context
- The nine lines come from T-1017 (two, ui-geometry wording and the design AGENTS.md row), T-1021 (three, ui-geometry affine preset numbers), T-1048 (red-checkpoint exit 127 recorded as red), T-1052 (two, context review table marks and personal skill text in committed evidence) and T-1057 (policy-gate gesture wording). Read each line and the file:line it cites.
- The T-1052 personal-skill-text line is already settled: the text was redacted in `786f4eceb` and the maintainer was told it remains in history. Record that and do not rewrite history.
- A fix that would grow past a few lines, or change a default, is out of scope: leave its line and add `(kept: <reason>)`.
- `tickets.py roadmap` rebuilds Open follow-ups from `NOTES.md` (`open_followups`): a `- decide:` line with a `-> T-NNNN` marker counts as routed and leaves the roadmap. Append `-> T-1079 (fixed: <file:line>)`, `-> T-1079 (decided: <reason>)` or `-> T-1079 (kept: <reason>)` to each of the nine lines; leave the 20 already-routed lines alone.
- Files: `docs/work/NOTES.md`, `docs/work/ROADMAP.md` (generated), and the files a fix touches (`plugins/design/skills/ui-geometry/`, `plugins/design/AGENTS.md`, `docs/reports/2026-12-17-context-review.md`, `plugins/dev-tools/skills/app-as-cli/references/policy-gate.md`, `plugins/sdlc/scripts/redck.py`).
- outcome metric: Open follow-ups on the roadmap, before: 9.

## Acceptance criteria
- After `python3 plugins/sdlc/scripts/tickets.py --root .sdlc roadmap`, none of the nine lines appears under `## Open follow-ups` in `docs/work/ROADMAP.md`, and `grep -c -- '-> T-1079' docs/work/NOTES.md` prints 9. (Replan 2026-12-17: six newer decide lines from T-1062, T-1069 and T-1073 landed after this ticket was written; they go to T-1081.)
- Each fix names its file and line in the report, and the checks for the touched plugin pass: `python3 scripts/check-packaging.py`, plus `bash scripts/check-design.sh` if a design file changed and `python3 plugins/sdlc/scripts/redck.py selftest` if `redck.py` changed.
- `python3 plugins/sdlc/scripts/tickets.py --root .sdlc roadmap` then `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors.

## Outcome

2026-12-17 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: a668d70be4e1
- Changed: see commits
- Commits: 8d32354 T-1079: resolve the nine open decide follow-ups; f00e00a T-1079: record lane T-1079-t1079
- Check: 1 After `tickets.py --root .sdlc roadmap`, none of the nine lines is under `## Open follow-ups` and...: pass
- Check: 2 Each fix names its file and line, and the touched plugin's checks pass: pass
- Check: 3 `tickets.py roadmap` then `docs_check.py --root .` reports 0 errors: pass
- Follow-up: note: docs/work/NOTES.md:601 the T-1052 context-review B-table line cites... -> notes.md
- Follow-up: note: docs/work/NOTES.md:510 kept line cites derive.mjs:651, the NOTES... -> notes.md
