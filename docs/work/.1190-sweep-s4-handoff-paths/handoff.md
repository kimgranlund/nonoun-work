---
id: T-1190
issue: 525
title: "sdlc: S4 Validate full handoffs and resolve task paths for ask and dig"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1190-t1190
worktree: ../nonoun-work.worktrees/T-1190-t1190
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Keep the original request, decisions and rules in a full handoff. Find its open questions and isolate each investigation’s records.

## Context
Sources: #505, #507, #517

Clarify validates optional fragments of a required brief. Ask and dig infer task identity from a single path even though handoffs, source files and runtime records can live in different directories.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #505 From `plugins/sdlc`, run #505 Steps to reproduce against fresh copies of `skills/clarify/evals/10-pasted-instruction.expected.md`. Also delete just `Literal ask:` or just the `Deltas:` block.
- #507 Use #507 Steps to reproduce with `work_root: docs/tickets`. Add `.sdlc/runtime/tasks/ready/verifier-L1.md` with `## Verdict` followed by `fail` and search for `^## Verdict` in each directory.
- #517 Follow #517 Steps to reproduce with a `## Question` about `src/view.ts` in the control handoff. Run `python3 "$PLUGIN/scripts/order.py" records-dir DIR` on each absolute parent. Do not dispatch.

## Expected
- #505 A full handoff needs a nonblank original ask, decisions or explicit `None`, and constraints with uppercase `MUST` or `MUST NOT` on each rule or a sole `None`.
- #507 Search relevant handoffs, configured notes and current task results before declaring the sweep empty.
- #517 Reuse a task handoff. Give each ordinary file a separate task and resolve the code and question before launch.

## Actual
- #505 `plan_check.py clarify` returned 0 on the original, `may not`, every deletion and explicit `None` values for Deltas and Constraints. Lowercase `must not` returned 1.
- #507 `blockers` printed `none` for ready and found the same ticket when blocked. The gap search exited 1 under `.sdlc` and 0 under `docs/tickets`. The scoped handoff directory missed the failure in `.sdlc/runtime/tasks/ready`.
- #517 Dig reuses any existing file. Both source parents mapped to `runtime/tasks/src`, README to a path above the checkout and the handoff to `.sdlc/runtime/tasks/inspect-view`.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #505 `python3 plugins/sdlc/scripts/plan_check.py selftest` exits 0. Each missing or empty field and both weakened rules fail validation. The original, allowed `None` forms and all three one-line pass-throughs pass.
- [ ] #507 `python3 plugins/sdlc/scripts/task_paths.py selftest ask` exits 0. Default and custom fixtures expose the ready gap, notes and live failure. A scoped sweep finds that task’s gap and failure and skips siblings, closed tasks, superseded steps and older failures replaced by a pass.
- [ ] #517 `python3 plugins/sdlc/scripts/task_paths.py selftest dig` exits 0. With default and custom roots, two siblings and a root README get three distinct task paths and in-project records. A real handoff is reused and a missing question prevents dispatch.

## Implementation plan

### Step 1: Enforce the full clarify grammar
level: L1

#### Do
For #505 in `plugins/sdlc/scripts/plan_check.py`, keep the early pass-through branch. Use `clarify_block` for Literal ask and Deltas and `clarify_section` for Constraints. Reject absent or blank fields, mixed `None` and rules, and lines lacking a standalone uppercase MUST outside code. Extend `clarify_selftest` with fresh mutations of eval 10. Limit existing Done when replacements to the Intent body so they retain Constraints.

#### Verification
`python3 plugins/sdlc/scripts/plan_check.py selftest` passes including eval 10 and the isolated missing-field and `may not` failures.

### Step 2: Resolve the files to inspect for each open task
level: L2

#### Do
For #507 add a read-only `sweep` command to `plugins/sdlc/scripts/task_paths.py`. Use `roots.resolve` for tickets, tasks and notes. Include plain handoffs and active tickets, then apply scope. Use `order.records_dir` and `order.newest` per role for each task and live numbered step. Update `plugins/sdlc/skills/ask/SKILL.md` and allowed tools to run it alongside `blockers`, inspect each listed file and report lookup errors. Build `selftest ask` with temporary #507 fixtures, scoped siblings, a superseded step and newer pass.

#### Verification
`python3 plugins/sdlc/scripts/task_paths.py selftest ask` returns 0. Verify the skill invokes the command, includes the gap and current failure paths in both layouts and excludes stale or unrelated paths.

### Step 3: Resolve investigation inputs before launch
level: L1

#### Do
For #517 add `dig` to `plugins/sdlc/scripts/task_paths.py` using the same roots. Reuse a recognized task handoff, otherwise propose a fresh task slug under `tasks` avoiding existing tasks and records. Update `plugins/sdlc/skills/dig/SKILL.md` and allowed tools to use the resolver, put the source in Context, resolve Question from the request or ask, and stop if unresolved. Create the brief per handoff-format before dispatch. Build `selftest dig` with temporary #517 files, a slug collision and both roots.

#### Verification
`python3 plugins/sdlc/scripts/task_paths.py selftest dig` exits 0. Assert distinct records inside `.sdlc/runtime/tasks`, handoff reuse, unchanged source files and a stop on missing question. Check the skill calls the resolver before launch.

## Constraints
Reuse existing layout and ordering rules. Keep blockers semantics, legacy in-place records, text questions and one-line clarify modes. Use local disposable fixtures only and never launch a role during verification.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: abaeff4b1be8
- Changed: see commits
- Commits: fd9a51e T-1190: validate full clarify handoffs and resolve task paths for ask and dig; 83490fb T-1190: record lane T-1190-t1190
- Check: 1 #505 `python3 plugins/sdlc/scripts/plan_check.py selftest` exits 0, each missing or empty field a...: pass
- Check: 2 #507 `python3 plugins/sdlc/scripts/task_paths.py selftest ask` exits 0, default and custom fixtur...: pass
- Check: 3 #517 `python3 plugins/sdlc/scripts/task_paths.py selftest dig` exits 0, with default and custom r...: pass
- Check: 4 Factory note: sweep and dig write nothing: pass
- Check: 5 Factory note: check.py, prompt_lint.py and check_select.py selftest exit 0: pass
- Follow-up: note: check.sh --changed was not run, because editing check.sh selects... -> notes.md
- Follow-up: note: /sdlc:open-questions still assumes results sit in the task dir, as... -> notes.md
- Follow-up: note: sweep lists step-2/builder-L1.md with - as its key, since a builder... -> notes.md
