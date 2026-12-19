---
id: T-1126
issue: 325
title: "app-as-cli: verify recording privacy and safe replay"
type: chore           # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1126-t1126
worktree: ../nonoun-work.worktrees/T-1126-t1126
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
A runnable synthetic recorder demonstrates that the recording policy protects every durable output and that replay cannot silently recover private inputs.

## Context
Follow-up to #292 and #302 (T-1111). `plugins/dev-tools/skills/app-as-cli/references/replay.md` specifies the policy and a diagnostic leak control. The original verification checked the guidance and packaging. It did not run a recorder or inspect saved bytes.

Read `plugins/dev-tools/AGENTS.md` and the implementation plan in this issue’s comments. Keep examples synthetic and project-neutral.

## Constraints
Cover recording and replay through the existing policy. Keep target identity checks in the separate stale-target follow-up. Use only synthetic data in a disposable directory. Do not touch live clipboard contents, personal files or host history.

## Acceptance criteria
- Run a positive fixture for all five policies. Inspect saved scripts, history, undo labels, logs, diagnostics, crash output and exports. A metadata-only export retains only the approved format, dimensions and count.
- Seed distinct values in nested inputs, a reason, a failed command, a URL and binary data. Reject raw and encoded leaks. An undeclared nested field is omitted. Deliberately leaking only into diagnostics fails the same scanner and identifies the sink without printing the value.
- An omitted or redacted required input stops replay and names the required fixture. On a fresh session the synthetic equivalent produces the expected digest or count with zero live input reads.
- Link the runnable example from the relevant skill reference. Record the exact commands, observed results, failing control and any remaining unverified behavior for independent review.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 72fdbfdaaced
- Changed: see commits
- Commits: 1ae9938 T-1126: app-as-cli recording privacy and safe replay proof; acd25b4 T-1126: record lane T-1126-t1126
- Check: 1 Positive fixture for all five policies, seven sinks inspected, metadata-only export: pass
- Check: 2 Distinct seeded values, raw and encoded leaks rejected, undeclared nested field omitted, diagnost...: pass
- Check: 3 Omitted or redacted required input stops replay naming the fixture; fresh session with synthetic ...: pass
- Check: 4 Runnable example linked from the relevant skill reference, with commands, failing control and unv...: pass
- Check: 5 `python3 scripts/check-packaging.py` and `git diff --check`: pass
- Follow-up: decide: .sdlc/runtime/tasks/1126-app-as-cli-recording-proof has no... -> notes.md
- Follow-up: note: scripts/recording_proof.py:393 check_scannertmp, check takes a... -> notes.md
- Follow-up: note: plan gate 1 five policies, leaf paths resolved before any write... -> notes.md
- Follow-up: note: plan gate 2 seven separate sinks, distinct markers, assertions on... -> notes.md
- Follow-up: note: plan gate 3 fresh-session replay with tripwires for clipboard... -> notes.md
- Follow-up: note: plan gate 4 diagnostic-writer-only fault caught as the failed... -> notes.md
- Follow-up: note: plan scope recorder example and reference only, language.md and... -> notes.md
- Follow-up: note: plan command block python3 -B .../recording_proof.py... -> notes.md
- Follow-up: note: issue #292 acceptance checks 1 to 4 sentinels in nested arg... -> notes.md
- Follow-up: note: no live reads: a sys.addaudithook run of the script showed file... -> notes.md
