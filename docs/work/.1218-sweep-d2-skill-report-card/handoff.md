---
id: T-1218
issue: 553
title: "dev-tools: D2 Fix report-card output examples and summarize every semantic review"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1218-t1218
worktree: ../nonoun-work.worktrees/T-1218-t1218
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Make all four documented output destinations usable on first run and keep the dashboard’s eligibility claims consistent when reviews are combined.

## Context
Sources: #490, #491

In `plugins/dev-tools/skills/skill-report-card`, the examples create each destination before invoking a fresh-output guard. The resulting dashboard also treats the first review as representative even though the integration retains every coverage record.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #490 Follow #490 Steps to reproduce from `plugins/dev-tools/skills/skill-report-card`. Repeat the existing and fresh destination comparison for `scan.py` with the same empty root, `verify_split_study.py` with an empty batch and `semantic_results.py` with the fresh trace report and packet B from #491.
- #491 Use #491 Steps to reproduce in a disposable skill copy. Execute the embedded script of each generated `index.html` in Node with a minimal DOM and inspect the `component-variants` review section and KPI text. Repeat with BB and AA.

## Expected
- #490 Create a physical temporary parent outside inputs and installed skills. Pass a distinct nonexistent child to each command while retaining refusal of existing output.
- #491 Use the same supported-case summary in either order. Distinguish per-review coverage when overlaps are unknown and handle absent counts explicitly.

## Actual
- #490 All four documented `--output "$(mktemp -d)"` forms exited 2. With new sibling paths, both scans and semantic integration exited 0. The split verifier created its output and exited 1 for the intentionally incomplete batch.
- #491 AB and BA both showed 1 / 1 (100%). AB reported zero qualifying tasks while BA showed one. Both rendered `undefined` in exclusions and additional searches. BB retained 1 / 1 and AA had no measured result.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #490 `python3 -B plugins/dev-tools/skills/skill-report-card/scripts/test_output_examples.py` confirms four unique fresh children. Both scans and semantic integration produce dashboards. The empty split batch reaches verification and fails there with exit 1. Reusing any destination exits 2 and leaves prior files unchanged.
- [ ] #491 `python3 -B plugins/dev-tools/skills/skill-report-card/scripts/test_semantic_results.py` runs the generated dashboard script. AB and BA must agree on supported evidence, show separate 0 and 1 coverage counts and retain 1 / 1. BB stays 1 / 1 without a combined task count. AA has no supported cases. No review prints `undefined` or treats missing counts as zero.

## Implementation plan

### Step 1: Give each documented command a fresh output path
level: L1

#### Do
In `plugins/dev-tools/skills/skill-report-card/SKILL.md` (#490), set up `base=$(mktemp -d)` and `base=$(cd "$base" && pwd -P)` once with failure handling. Use quoted children `traces`, `audit`, `split` and `semantic`. Keep outputs outside selected inputs and scope scans with `--root`. Add `scripts/test_output_examples.py` beside the skill’s tests to check the documented arguments against temporary inputs, an empty batch and #491 packet B built with `test_semantic_results.case()`.

#### Verification
Run `python3 -B plugins/dev-tools/skills/skill-report-card/scripts/test_output_examples.py` and check the first-run outcomes and existing-output refusals for all four, comparing prior files byte for byte.

### Step 2: Render coverage per review and test the generated dashboard
level: L2

#### Do
For #491 in `plugins/dev-tools/skills/skill-report-card/assets/dashboard.html`, replace `cover[0]` with per-review facts and derive the summary from supported metric results. Keep unknown overlap explicit, preserve controlled-test labels and read-limit warnings, and guard optional exclusion and search counts for both skills. Extend `scripts/test_semantic_results.py` to generate AB, BA, BB and AA from #491 and execute each inline script with Node’s `vm` and a minimal DOM implementing the template’s element, text and selection operations.

#### Verification
Run `python3 -B plugins/dev-tools/skills/skill-report-card/scripts/test_semantic_results.py` and assert the rendered review summary and KPI text for both orders, duplicate and all-ineligible packets, including omitted fields and an explicit zero.

## Constraints
Use synthetic local inputs and the existing output guards. Preserve case deduplication, distinct cohorts and evidence files. Do not scan default roots or require historical batches or browser downloads.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: b58545c18847
- Changed: see commits
- Commits: e12a4d6 T-1218: skill-report-card examples match real output and every semantic review is summarized; d1d311d T-1218: record lane T-1218-t1218
- Check: 1 (#490) `python3 -B plugins/dev-tools/skills/skill-report-card/scripts/test_output_examples.py`: pass
- Check: 2 (#491) `python3 -B plugins/dev-tools/skills/skill-report-card/scripts/test_semantic_results.py`: pass
- Follow-up: note: The builder report says check.sh --changed printed nothing to... -> notes.md
- Follow-up: note: The rendered page was verified with a strict Node DOM stub, not a... -> notes.md
