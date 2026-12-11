---
id: T-0998
title: "issue_sweep, daily_report and other sdlc gh calls use gh api REST so they run in cloud threads"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-11
claimed_by: nonoun-author 2026-12-11
branch: lane/T-0998-t0998
worktree: ../nonoun-work.worktrees/T-0998-t0998
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Every `gh` call that sdlc scripts make works in a Claude Code Project cloud thread, where the GitHub proxy rejects GraphQL with 403 and so `gh issue ...` and `gh pr ...` fail; the scripts call `gh api repos/{owner}/{repo}/...` (REST) instead.

## Context
- Source: https://code.claude.com/docs/en/cloud-environments, read 2026-12-11: GitHub operations go through a proxy; GraphQL requests get 403, including `gh` subcommands built on GraphQL such as `gh pr` and `gh issue`; `gh api repos/{owner}/{repo}/...` is the REST fallback.
- Callers today: `issue_sweep.py` (`gh issue list`, `gh pr list`), `daily_report.py` (`gh issue list --search`, `gh issue create`), and `gh pr`/`gh issue` uses in `lanes.py`, `fleet_status.py`, `plan_check.py`, `check.py`, plus skill text in `skills/fanout`, `skills/plan`, `skills/handoff-format/run-operations.md` and `agents/factory.md`.
- Dedupe in `daily_report.py` searches by title; a REST form is `gh api -X GET search/issues -f q='repo:OWNER/NAME is:issue is:open in:title "<title>"'`, or a list of open issues filtered locally.

## Acceptance criteria
- A grep over `plugins/sdlc/scripts` for `gh issue`, `gh pr`, `'issue', 'list'`-style argv and `api graphql` finds no live call site; docstrings and fake-gh fixtures are listed in the result.
- The `issue_sweep.py` and `daily_report.py` selftests pass with a fake gh that answers only `gh api` REST paths and exits 1 with a 403 message on `issue`, `pr` or `graphql`; a copy with one old `gh issue` call goes red.
- Skill and agent text that tells a session to run `gh pr` or `gh issue` names the `gh api` form, or states that it runs only outside cloud threads.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0, and `daily_report.py run --dry-run --force` and `issue_sweep.py sweep --dry-run` exit 0 against the real GitHub.

## Constraints
- Output, state files and dedupe behaviour stay as they are.
- Never create or edit a real issue while building.

## Outcome

2026-12-11 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 6bf0bf2ffb61
- Changed: see commits
- Commits: 2152a2e T-0998: record lane T-0998-t0998
- Check: 1 grep over plugins/sdlc/scripts finds no live `gh issue`, `gh pr` or `api graphql` call site: pass
- Check: 2 issue_sweep and daily_report selftests pass with a REST-only fake gh, and a copy with an old `gh ...: pass
- Check: 3 skill and agent text names the `gh api` form or says it runs outside cloud threads: pass
- Check: 4 `check.sh --changed $SDLC_BASE_SHA` exits 0, and the real-GitHub dry runs exit 0: pass
- Follow-up: note: no builder-.md exists in the artifacts dir, so the fixtures list... -> notes.md
