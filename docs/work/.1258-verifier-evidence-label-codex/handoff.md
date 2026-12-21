---
id: T-1258
issue: 610
title: "sdlc: a native Codex verifier leaves the Evidence label out and its report is refused"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1258-t1258
worktree: ../nonoun-work.worktrees/T-1258-t1258
budget_usd: 20
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal

A native Codex verifier returns criterion lines the parser accepts the first time.

## Context

Source: issue #609. Two fresh native Codex verifiers checked every criterion with evidence and left out the word `Evidence:`, so both reports were refused and the runs exited 3. A third run whose handoff spelled out the line and asked for a check before returning passed. `plugins/sdlc/agents/verifier-L2.md` holds the form. `plugins/sdlc/scripts/codex_exchange.py` builds the request that a native agent reads, and it only points at the handoff. `results.py validate <file> --role verifier --headerless` already checks a report. This differs from #564, which is about indented bullets.

## Repro

1. Build a native verifier request with `codex_exchange.py` from a stub, as `codex-selftest.py` does.
2. Read its `prompt`: nothing in it shows a criterion line.
3. Validate a report whose line reads `- #1 packaging: pass. check-packaging.py returned PASS.`: it is refused.

## Expected

The request for a verifier carries the exact criterion line and asks the agent to check its report against it before it returns.

## Actual

The form lives only in the role profile, and the agent dropped the label twice.

## Acceptance criteria

1. A native verifier request states the exact criterion line, one accepted example included, and asks for a format check before returning. The text comes from one source, so it cannot drift from the parser: a test feeds the example in the request to the same validator `dispatch.py record` uses, and it passes.
2. Requests for other roles do not gain the verifier's text.
3. The parser is as strict as before: a line without `Evidence:` is refused, and so is a pass that a failed or unparsed criterion contradicts.
4. `python3 plugins/sdlc/scripts/codex-selftest.py`, `python3 plugins/sdlc/scripts/check.py`, `python3 scripts/check-packaging.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints

- The failing test lands with the fix. No live Codex run: whether a real model now keeps the label is reported UNVERIFIED.
- Do not loosen the parser and do not edit an agent's report for it.

## Outcome

2026-12-21 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 09166cc0b692
- Changed: see commits
- Commits: 33bd395 T-1258: record lane T-1258-t1258
- Check: 1 verifier request states the line, an accepted example and a format check: pass
- Check: 2 requests for other roles do not gain the text: pass
- Check: 3 the parser is as strict as before: pass
- Check: 4 named checks and CHANGELOG: pass
- Follow-up: note: plugins/sdlc/scripts/results.py:225 whether a live Codex model now... -> notes.md
