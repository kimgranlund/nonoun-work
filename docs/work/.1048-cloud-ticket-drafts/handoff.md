---
id: T-1048
issue: 175
title: "Cloud threads file ticket drafts that a local session files"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-15
claimed_by: nonoun-author 2026-12-15
branch: lane/T-1048-t1048
worktree: ../nonoun-work.worktrees/T-1048-t1048
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
A Claude Code cloud thread can file work as ticket drafts: where `tickets.py new` would hit the cloud proxy's 403, it writes a draft file under `docs/work/drafts/` that the cloud session commits and pushes on its `claude/...` branch, and a local session turns every draft on main into a real numbered ticket with its issue in one command, removing the draft.

## Context
- Scope: `plugins/sdlc/scripts/tickets.py` (draft write on the cloud refusal path; a local `drafts` command that lists and files drafts), `plugins/sdlc/scripts/ticket_issues.py` (the cloud-mode fake gh from T-1013 for the selftest), `plugins/sdlc/skills/ticket/SKILL.md`, `docs/specs/doc-standards/work-items.md`, `plugins/dev-tools/skills/claude-code-projects/references/gotchas.md` (the cloud ticket entry gains the draft path), and the folder-layout lists that `tickets.py check` and `docs/work/CONTEXT.md` use, so `docs/work/drafts/` is allowed (including `plugins/sdlc/scripts/docs_check.py` record-dir lists, `docs/layout.md` and `docs/references/sdlc-internals.md`, added after the solo found them).
- T-1013 (1.0.45) made `tickets.py` refuse an issue-store write in a cloud thread with `CLOUD_REFUSAL` (`ticket_issues.py:53`) and left cloud threads read-only for tickets; the maintainer decision then was "no cloud write path (branch drafts) in this ticket". This ticket is that write path.
- Evidence a cloud thread can deliver files: PR #171 (2026-12-15) came from a cloud project thread on branch `claude/ui-geometry-affine-045`; its body says "The sdlc tickets could not be created from the cloud session (GitHub ticket writes returned 403)". gotchas.md line 40: cloud sessions push a `claude/...` branch and may open a PR. So drafts ride in that branch and reach main by the PR merge; no push to another branch is needed.
- A draft holds the handoff body (`## Goal`, `## Context`, `## Acceptance criteria`) plus type, slug, title and size; it has no id and no issue. Filing a draft locally uses the normal `new` path (id, issue, roadmap), then deletes the draft in the same commit.
- outcome metric: tickets a cloud thread can file, before: 0 (refused).

## Acceptance criteria
- (red) A `tickets.py selftest` case runs `tickets.py new` against the cloud-mode fake gh and asserts exit 0, a draft file under `docs/work/drafts/` with the goal text, a stderr line saying it is a draft to commit and push, and no id ref, issue or numbered folder; a copy with the draft write removed fails it (it exits 1 with the T-1013 refusal).
- A selftest case runs the local drafts command on a repo holding two drafts with a working fake gh and asserts two numbered tickets with issues, both drafts removed, and the roadmap refreshed; a malformed draft is refused by name and left in place.
- `python3 plugins/sdlc/scripts/tickets.py selftest` and `python3 plugins/sdlc/scripts/ticket_issues.py selftest` exit 0, and `python3 plugins/sdlc/scripts/tickets.py --root .sdlc check` reports no warning for `docs/work/drafts/`.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0 and `python3 scripts/check-packaging.py` passes.

## Outcome

2026-12-15 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: f2ba306cdd2d
- Changed: see commits
- Commits: 9ee8021 T-1048: cloud threads file ticket drafts that a local session files; 54bd862 T-1048: scope names docs_check.py and the layout docs; 15f66ac T-1048: record lane T-1048-t1048
- Check: 1 (red) A `tickets.py selftest` case runs `tickets.py new` against the cloud-mode fake gh and asser...: pass
- Check: 2 A selftest case runs the local drafts command on a repo holding two drafts with a working fake gh...: pass
- Check: 3 `python3 plugins/sdlc/scripts/tickets.py selftest` and `python3 plugins/sdlc/scripts/ticket_issue...: pass
- Check: 4 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0 and `python3 scripts/check-...: pass
- Follow-up: fix-now: plugins/sdlc/scripts/tickets.py:3966 write_draft names the file... -> notes.md
- Follow-up: fix-now: plugins/sdlc/scripts/tickets.py:10453 the expect T-1048 check... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/tickets.py:10464 in my block harness not a... -> notes.md
- Follow-up: decide: .sdlc/runtime/tasks/1048-cloud-ticket-drafts/red-checkpoint.jsonl:1... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/tickets.py:3361 ROUTER_WORK_ALLOWED does not... -> notes.md
- Follow-up: note: docs/work/1048-cloud-ticket-drafts/handoff.md:1 tickets.py check... -> notes.md
