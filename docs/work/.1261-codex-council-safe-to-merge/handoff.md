---
id: T-1261
issue: 615
title: "brand-design: make the Codex council runner safe to merge (#606)"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1261-t1261
worktree: ../nonoun-work.worktrees/T-1261-t1261
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The Codex council runner of pull request #606 can land: a steered or hung model cannot write, forge or outlive what the host controls, and each guard has a test that notices when it is gone.

## Context
Source: #606 (`codex/brand-council`, head `689f21236`), which answers #598 and #604. An independent review left eight findings at `51f8048dd`: https://github.com/kimgranlund/nonoun-work/pull/606#issuecomment-7928681417. Two later heads answer none of them. This lane holds that branch joined with main. Files: `plugins/brand-design/scripts/council_codex.py`, `scripts/_council/`, `skills/check-brand-council/references/codex.md`. `plugins/sdlc/scripts/supervisor.py` shows how this repository starts Codex with the temporary folders excluded.

## Acceptance criteria

1. The Chair's Codex call excludes both temporary folders from its writable set, unless its own work folder needs one named path, and every host write refuses a symlink at the target or in its parent folders. A stub Chair that replaces a host file with a symlink to an outside file makes the run fail, and the outside file is unchanged.
2. An in-scope critic with a valid header, an empty table and a verdict is accepted as a clean pass; an out-of-scope critic with rows is still refused.
3. A multi-line or heading-shaped `unresolved` value cannot add a section to the roll-up, and an out-of-scope reply that holds a heading line is refused.
4. After a critic timeout, SIGTERM or SIGINT, no child of the runner is alive, grandchildren included, and a retry starts only once the timed-out group has ended.
5. The Chair's deadline covers the prompt write: a Chair that never reads its input ends at the deadline.
6. `plugins/brand-design/README.md` has as many cells in each row as its table's header, `references/codex.md` tells the reader to probe the return channel before choosing the route (#604) and says what happens when the runner is unavailable or the prompt is cut (#598), and the text #606 adds holds no em dash.
7. Each guard named in the review (critic tool call, altered reply, thread reuse, symlink check, single-critic focus, host retry match, blind scope, return code of a critic and of the Chair, critic timeout, unmeasured match, `--sandbox` in the command) has a case that fails when that guard is removed; the report lists the guard, the case and the red run.
8. All brand-design script selftests, `python3 scripts/check-packaging.py`, `bash plugins/sdlc/scripts/check.sh --changed` and `git diff --check` pass, and the root `CHANGELOG.md` names the runner under Unreleased (brand-design has no changelog of its own).

## Constraints

- No paid model call: use a stub `codex`, as the present tests do.
- Keep what #606 decided about quorum, voting, scope and the mailbox; fix the findings only.
- Do not change the Claude Code council path.

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 8a81808a591f
- Changed: see commits
- Commits: 5efd1f2 T-1261: name the Chair's return code and the one changelog; d787ab7 T-1261: record lane T-1261-t1261
- Check: 1 Chair excludes both temporary folders and host writes refuse symlinks: pass
- Check: 2 clean pass accepted, out-of-scope rows refused: pass
- Check: 3 `unresolved` cannot add a section, heading line in an out-of-scope reply refused: pass
- Check: 4 no child alive after timeout, SIGTERM or SIGINT, retry only after the group ended: pass
- Check: 5 Chair deadline covers the prompt write: pass
- Check: 6 README cells, probe and unavailable or cut text, no em dash: pass
- Check: 7 each guard named in the review has a case that fails without it: pass
- Check: 8 selftests, packaging, check.sh, diff check, changelog: pass
- Follow-up: note: plugins/brand-design/agents/council-chair-agent.md:52 still titles... -> notes.md
- Follow-up: note: plugins/brand-design/scripts/council_codex.py:591 the... -> notes.md
- Follow-up: note: plugins/brand-design/skills/check-brand-council/references/codex.md... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/check.sh runs no job for this diff under... -> notes.md
- Follow-up: note: a live Chair and critics under the new flags are unverified needs a... -> notes.md
