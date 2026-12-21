---
id: T-1212
issue: 547
title: "context: C2 Require complete read histories and attribute delivery limits per source"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1212-t1212
worktree: ../nonoun-work.worktrees/T-1212-t1212
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Keep generated-read totals, detour findings and required-source delivery verdicts within what the supplied trace establishes.

## Context
Sources: #467, #468

In `plugins/context/skills/context-fog-of-war`, the standalone ledger check and delivery diagnostics both overstate the evidence for complete reads. The ledger accepts inconsistent flags and the delivery checker treats one command match as a limit on every source in the event.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #467 From the skill directory run #467 Steps to reproduce. Repeat after removing `readsComplete` and compare each ledger against an unchanged `typography-edit` run with matching task, revision and check.
- #468 Run the synthetic records in #468 Steps to reproduce. Also pass `head -n 1 docs/other.md && cat docs/api.md` as the command string with the required API body.

## Expected
- #467 Only literal true and a reached source support totals. An incomplete ledger yields a gap, no detour and null `not-measurable` values, including its side of comparisons.
- #468 Only a bound on the required reader limits that source. Ambiguous attribution leaves a coverage gap. Tool clipping remains independent.

## Actual
- #467 False, missing and the string `"false"` all returned 800 observed bytes in assessment and comparison. The string also produced one detour finding, like true.
- #468 Plain `cat` and `tail -n 1` raised no findings. The comment `# head`, the other-file command and actual `head -n 1` all raised both delivery findings. Both byte bounds were recognized.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #467 Run `python3 -B -m unittest discover -s plugins/context/skills/context-fog-of-war/tests -p test_generated_reads.py`. False, missing, `"false"` and 1 must abstain across all four measures and both comparison positions. True retains one finding and 800 observed bytes, a source-first replay gives 0, and truncating e2 yields a lower bound.
- [ ] #468 Run `PYTHONPATH=plugins/context/skills/context-fog-of-war/tests python3 -B -m unittest test_delivery_diagnostics.DeliveryDiagnostics.test_source_bounds test_delivery_oracle`. Require both delivery findings with matching `intentionalBounds` for head and tail using `-n 1` and `-c 1`, without `truncation`. Plain, commented and other-file controls must remain complete. Unresolved paths give a gap and genuine clipping still raises `truncation`.

## Implementation plan

### Step 1: Gate ledger measurements and findings consistently
level: L1

#### Do
For #467, derive completeness with `readsComplete is True` in `scripts/generated_reads.py` assess. Require it for detours and make volume return null `not-measurable` measures before summing even nonempty prefixes when ordering is incomplete. Surface a gap for invalid flags. Keep compare consuming assess. Extend `tests/test_generated_reads.py` using the existing edit fixture and matching replay records.

#### Verification
Run `python3 -B -m unittest discover -s plugins/context/skills/context-fog-of-war/tests -p test_generated_reads.py`. Assert incomplete inputs never produce totals on either side, while complete, truncated and zero-prefix controls retain their statuses.

### Step 2: Match intentional bounds to the returned source
level: L2

#### Do
For #468, replace the event-wide regex in `scripts/delivery.py` self_limits with quote-aware, comment-aware segmentation of literal readers and operands. Match normalized source paths and reader limits in analyze for completeness, reasons and metrics. Preserve cut and bounded sed. When a bound cannot be attributed, report unknown with `coverage.gap` unless other evidence settles delivery. Add `DeliveryDiagnostics.test_source_bounds` to `tests/test_delivery_diagnostics.py` using #468 records without `contentHash`, plus the compound control, `tail -n 1 "$file"` and an explicitly clipped return. Clarify attribution in `references/diagnostics.md` and record both fixes per `updates-log/CONTEXT.md`.

#### Verification
Run `PYTHONPATH=plugins/context/skills/context-fog-of-war/tests python3 -B -m unittest test_delivery_diagnostics.DeliveryDiagnostics.test_source_bounds test_delivery_oracle`. Check matching bounds on each required read, no delivery finding for either complete cat variant or the unrelated head, an uncertainty gap for the variable path, and clipping independent of intentional limits.

## Constraints
Step paths are relative to `plugins/context/skills/context-fog-of-war`. Run test commands from the repository root. Use synthetic records only. Never execute recorded commands or open source paths. Preserve packet validation, observation windows, task identity checks and payload privacy. Keep the standalone ledger check separate from hydration.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 5bde79751337
- Changed: see commits
- Commits: c8b4200 T-1212: context-fog-of-war requires complete read histories and attributes delivery limits per source; bbcf1f8 T-1212: record lane T-1212-t1212
- Check: 1 #467 ledger check: pass
- Check: 2 #468 delivery bounds: pass
- Follow-up: note: the whole skill suite python3 -B -m unittest discover -s... -> notes.md
- Follow-up: note: the solo report says "uncommitted" but the build is commit... -> notes.md
