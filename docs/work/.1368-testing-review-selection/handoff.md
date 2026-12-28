---
id: T-1368
issue: 747
slug: testing-review-selection
title: "dev-tools: testing-review — Check affected suites for missed consumers and smoke coverage"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1368-t1368
worktree: .worktrees/T-1368-t1368
---

## Goal

Detect incomplete test selection even when a recognized file selects a plausible suite.

## Intent

- Do: Extend the existing input-change guidance with exact suite expectations. Compare tracked specs with test discovery, check declared ownership and smoke policy, and separate static listing from runtime skips. Share one listing when possible.
- Non-goals: No production changes, deployments, release actions or automation changes.

### Done when both projects pass in order

- [ ] **First acceptance test: Element Capture.** Use the six historical missed inputs from PR #14 and safeguards from #16. Expect extension plus design for shared inputs and extension alone for geometry. On isolated copies catch orphaned or duplicate specs and missing, skipped or duplicate smoke tests. A matching output inventory cannot prove coverage.
- [ ] **Second project required.** Validate independently on a repository with different suite boundaries. Verify a shared input, a single-consumer neighbor, a moved file and an unknown path. Demonstrate detection of both missed suites and unnecessary full runs.
- [ ] Attach sanitized evidence from both projects with revision or observation date, exact checks, expected and observed results, failures and limitations. Document any project-specific assumptions. Run every check that needs no login on both projects. A fact behind a login counts only from a dated note that the maintainer supplies. Without one it is listed as "unverified", with the exact step that would check it. The ticket closes when the maintainer has accepted that list. A fixture may prove a fault case, but never replaces the second project.

## Context

Part of the Element Capture skill series alongside #737. Build on #714. Derive smoke counts and allowed overlaps from project policy. Leave selection implementation to the project.

## Constraints

- Files: `plugins/dev-tools/skills/testing-review/**`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`
- Keep real project checks read-only. Use disposable copies for fault tests. Keep credentials, private paths and raw receipts out of GitHub.
- Verification: run `bash plugins/sdlc/scripts/check.sh --fast` and the skill-specific checks documented for both trials.

## Acceptance criteria

- [ ] 1. `references/selection.md` of `testing-review` asks for the exact expected suites before the selector is asked, compares missed and extra suites, and has cases for a shared input, a single-consumer neighbor, a moved file and an unknown path.
- [ ] 2. It compares tracked test files with one saved listing (orphaned, duplicate, wrong owner), takes smoke counts and allowed overlaps from the project's own policy, and keeps a static listing apart from runtime skips.
- [ ] 3. Both trials under "Done when both projects pass in order" were really made and passed. First project: the six historical missed inputs give the expected suites, and orphaned or duplicate specs and missing, skipped or duplicate smoke tests are caught on isolated copies. Second project: a shared input, a single-consumer neighbor, a moved file and an unknown path, with a missed suite and an unnecessary full run both detected. The report file holds the evidence with revision, checks, expected and observed results and limitations, and a list of what stays unverified with the exact step that would check it.
- [ ] 4. No name, path or finding of the first trial project is in the changed files of the lane.
- [ ] 5. `bash plugins/sdlc/scripts/check.sh --fast` exits 0.

## Outcome

2026-12-28 · lane: full L2 · verdict: pass · verifier: verifier-L2 (sonnet) · base: d5caf064917b
- Changed: see commits
- Commits: c026d88 T-1368: record of the published ticket text; a3b9017 T-1368: testing-review checks whether the selection picks the right suites; ef5ad0b T-1368: acceptance criteria from the issue's done list; 050efe6 T-1368: record lane T-1368-t1368
- Check: 1 selection reference asks for expected suites first, compares missed and extra, has four cases: pass
- Check: 2 tracked tests against one saved listing, smoke counts from project policy, static listing apart f...: pass
- Check: 3 the two trials and their report: pass
- Check: 4 no name, path or finding of the first trial project in the changed files: pass
- Check: 5 `bash plugins/sdlc/scripts/check.sh --fast` exits 0: pass
- Follow-up: decide: docs/work/1368-testing-review-selection/handoff.md: the Done when... -> notes.md
- Follow-up: decide: docs/work/1368-testing-review-selection/handoff.md: the Done when... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/testing-review/references/selection.md:40... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/testing-review/references/selection.md:40... -> notes.md
