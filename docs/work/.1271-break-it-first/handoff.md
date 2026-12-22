---
id: T-1271
issue: 635
title: "sdlc: the builder shows each new rule failing without it before the first review"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1271-t1271
worktree: ../nonoun-work.wt/T-1271-t1271
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A change reaches its first review with proof that each rule it adds is held by a test, so the review does not come back for that.

## Context
Maintainer decision 2026-12-21. On that day the first check of T-1263 and of T-1264 failed only because rules in the new code had no test that failed without them; T-1259 went through six checks. Role text: `agents/solo.md`, `agents/builder.md`, `agents/verifier.md`; the skill is `skills/checks-that-bite`. `results.py solo-report` checks a solo's report, `redck.py` records failing-first runs.

## Acceptance criteria
1. The solo and builder text says: before the report, list each rule the change adds to code (a refusal, a limit, a branch, a fallback), remove it alone in a scratch copy, and see a named case fail; a rule with no such case gets one or is removed. It says when this does not apply (text, a rename, generated files, a one-line fix that has its failing-first case) and what to try from the outside: every name or value the change accepts, not a sample.
2. The report carries one line per rule: the rule, the case, the result with the rule removed; or `none:` with the reason. `results.py solo-report` refuses a report without either when the diff touches code, and says how to fix it. An old report without the section is still readable.
3. The verifier repeats a sample of its own choosing (at least two, or all when there are fewer), looks for a rule the list leaves out, and does not repeat the rest. A missing rule is a fail that names it.
4. A fixture report for each case: complete, missing, `none:` with and without a reason, text-only diff.
5. Each new rule has a case that fails when the rule is removed; the report lists the rule, the case and the red run.
6. `python3 plugins/sdlc/scripts/check.py`, `python3 scripts/check-packaging.py` and `git diff --check` pass, and so does the selftest of every script the change touches; generated agent copies are regenerated; `CHANGELOG.md` names the change under Unreleased.

## Constraints
- Standard library only, Python 3.9. Disposable repositories and state folders only; never the live gate queue.
- Changed role text stays as short as it is now: replace a sentence before adding one.
- T-1269 changes `agents/verifier.md` rule 5 at the same time; keep this change to other sentences.
- Files: `plugins/sdlc/**`, `.codex/**` and other generated copies, `CHANGELOG.md`

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 3f6d003cb369
- Changed: see commits
- Commits: 379d8ba T-1271: record lane T-1271-t1271
- Check: 1 solo and builder text: pass
- Check: 2 one line per rule or `none:`, and `solo-report` refuses without them: pass
- Check: 3 verifier sample: pass
- Check: 4 fixture reports: pass
- Check: 5 each new rule has a failing case, listed with its red run: pass
- Check: 6 checks, generated copies, changelog: pass
- Follow-up: decide: plugins/sdlc/agents/solo.md:43 the trim dropped "With the raw... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/results.py:492 generated .toml adapters count... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/results.py:471 only - and lines are judged; a... -> notes.md
- Follow-up: note: the installed 1.12.1 worktree hook refused the brief's .wt/tmp... -> notes.md
