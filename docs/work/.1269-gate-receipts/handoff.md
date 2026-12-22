---
id: T-1269
issue: 633
title: "sdlc: a green check counts once: receipts bound to the tree and the command"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1269-t1269
worktree: ../nonoun-work.wt/T-1269-t1269
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A full check that passed on exactly the same files with exactly the same command counts for the reviewer and for the merge step, so one change does not pay for it three times.

## Context
Maintainer decision 2026-12-21: the reviewer and the merge step accept a green run for the same commit and command and spend their time trying to break the change; the release still runs everything. Three consumer repositories reported the same full check (8 to 21 minutes) run up to four times per change. `gate_lock.py run --receipt` writes outcome and times but not the tree or the command, so no one can tell what a receipt covers. `check_select.py` already computes the id of a tree with uncommitted files. The merge step is `fanout.py` (`gate_argv`, `run_logged`, `gate_decision`, `cover_at`, `merge_gate_close`) and `lanes.py finish`. Role text: `agents/verifier.md` rule 5, `agents/solo.md`, `agents/builder.md`, `references/local-first.md`, `skills/handoff-format/run-operations.md` (Long gates).

## Acceptance criteria
1. A run through `gate_lock.py run` with a receipt records the repository, the tree id (tracked and untracked files that Git does not ignore) before and after the run, the command, the folder it ran in relative to the top, the host and the finish time. A tree that changed during the run gives a receipt that covers nothing.
2. One command answers whether a green receipt covers a given tree and command, names the receipt and its log, and exits differently for "covered" and "run it". Another tree, another command or folder, another host, a red, stopped or empty run, a missing log or a receipt older than 24 hours is "run it", each with its reason.
3. The merge step looks for a receipt before it runs a gate and prints which receipt it used. A merge whose result differs from the tested tree runs the gate. A repository can turn reuse off in `.sdlc/config`.
4. The solo and builder run a named full check with a receipt. The verifier reuses a covering receipt for a full check and spends the time on trying to break the change; it still runs the narrow checks, every `(red)` check and its own controls itself. The text says a receipt is evidence from the builder's side and not protected against a forged file.
5. A reviewer may read a finished CI result for the exact head commit in place of a local full run; it never starts, reruns or waits for one.
6. `check.sh` for a release never reads a receipt, and the text says so.
7. Each new rule has a case that fails when the rule is removed; the report lists the rule, the case and the red run.
8. `python3 plugins/sdlc/scripts/check.py`, `python3 scripts/check-packaging.py` and `git diff --check` pass, and so does the selftest of every script the change touches; generated agent copies are regenerated; `CHANGELOG.md` names the change under Unreleased.

## Constraints
- Standard library only, Python 3.9. Disposable repositories and state folders only; never the live gate queue.
- Changed role text stays as short as it is now: replace a sentence before adding one.
- Files: `plugins/sdlc/**`, `.codex/**` and other generated copies, `docs/specs/sdlc/gate-lock-admission.md`, `docs/references/**`, `CHANGELOG.md`

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: f92ad252363f
- Changed: see commits
- Commits: 6a47a2a T-1269: record lane T-1269-t1269
- Check: 1 receipt records repo, tree before and after, command, folder, host, finish time; a changed tree c...: pass
- Check: 2 one command answers covered or run it, with receipt, log and reason: pass
- Check: 3 merge step reuses and prints the receipt, a different merge result runs the gate, config turns it...: pass
- Check: 4 solo and builder run a named full check with a receipt; verifier reuses it and attacks the change...: pass
- Check: 5 reviewer may read a finished CI result for the exact head commit, never starting, rerunning or wa...: pass
- Check: 6 a release `check.sh` never reads a receipt and the text says so: pass
- Check: 7 each new rule has a case that fails without it, listed in the report: pass
- Check: 8 checks, selftests, generated copies, changelog: pass
- Follow-up: fix-now: plugins/sdlc/agents/verifier.md:24 and... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/gate_receipt.py reuse protects only install gates -> notes.md
- Follow-up: note: no live role run followed the new role sentences; the builder... -> notes.md
- Follow-up: note: the verifier brief's throwaway prefix nonoun-work.wt/tmp/.. -> notes.md
