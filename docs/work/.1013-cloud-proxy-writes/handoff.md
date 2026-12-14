---
id: T-1013
issue: 129
title: "Issue store refuses clearly in a cloud thread; docs stop claiming cloud writes"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1013-t1013
worktree: ../nonoun-work.worktrees/T-1013-t1013
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
The sdlc docs and selftests match what a Claude Code cloud thread's GitHub proxy actually allows, and `tickets.py` refuses an issue-store write in a cloud thread with one clear line instead of a raw gh error.

## Context
- Step 8 probe, 2026-12-14, in a cloud project thread on this repo: `tickets.py --root .sdlc new idea cloud-probe "Cloud thread probe"` exited 1 with, verbatim: `gh: Write access to this GitHub API path is not permitted through this proxy. To change files or add a branch, commit and \`git push\` instead, where your instructions allow it. If the push is refused, go by that refusal. (HTTP 403)`. No file changed, no `refs/sdlc/ids/*` ref and no issue was created.
- So the proxy refuses REST writes (POST, PATCH, DELETE on the API), not only GraphQL. REST reads still answer (the thread read issues).
- False claims today: `docs/specs/doc-standards/work-items.md:43` ("so it works in a cloud thread"), the `daily_report.py` paragraph in `docs/references/sdlc-internals.md` ("so it runs in a Claude Code cloud thread": it posts issues), and any `claim` text that says a cloud session can claim work. Read-only uses (`issue_sweep.py`, the open-PR read in `plugins/sdlc/skills/plan/references/compaction.md`, the lane `pr merged` read) stay correct.
- The fake gh in `plugins/sdlc/scripts/ticket_issues.py` (near line 283, "A cloud-thread gh (T-0998)") answers every REST call; the real proxy refuses REST writes with the message above. The `daily_report.py` and `issue_sweep.py` selftest fakes may model the proxy the same way.
- `plugins/dev-tools/skills/claude-code-projects/references/gotchas.md` is where the cloud-session gotchas live; it should carry this observed proxy behaviour with its date.
- Maintainer decision 2026-12-14: correct the claims and refuse clearly; cloud threads stay read-only for tickets. No cloud write path (branch drafts) in this ticket.

## Acceptance criteria
- No file under `docs/` or `plugins/` claims a cloud thread can create, push, claim, release or close an issue-store ticket or post a daily report; each corrected line says writes need a local session. `grep -rn -e "works in a cloud thread" -e "runs in a Claude Code cloud thread" docs plugins` hits only read-only uses.
- The `ticket_issues.py` fake gh has a cloud mode that refuses REST writes with HTTP 403 and the proxy's message, and answers REST reads; a selftest case runs `tickets.py new` against it and expects exit 1, one stderr line naming the cloud proxy and a local session, and no local file, id ref or issue written. A negative control that lets writes through in a copy makes that case fail.
- `python3 plugins/sdlc/scripts/ticket_issues.py selftest` and `python3 plugins/sdlc/scripts/tickets.py selftest` exit 0.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0, and `python3 scripts/check-packaging.py` passes.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 27b50a4ab0c9
- Changed: see commits
- Commits: c434c34 T-1013: cloud proxy refusal is clear; docs stop claiming cloud writes; 776f12a T-1013: record lane T-1013-t1013
- Check: 1 No doc or plugin file claims a cloud thread can write issue-store tickets or post a daily report;...: pass
- Check: 2 `ticket_issues.py` fake gh has a cloud mode refusing REST writes with 403 and the proxy message, ...: pass
- Check: 3 `ticket_issues.py selftest` and `tickets.py selftest` exit 0: pass
- Check: 4 `check.sh --changed $SDLC_BASE_SHA` exits 0 and `scripts/check-packaging.py` passes: pass
- Follow-up: note: plugins/sdlc/scripts/ticket_issues.py:11 and :296 run past the... -> notes.md
- Follow-up: note: the daily_report fake gh still lets the REST post through; the... -> notes.md
