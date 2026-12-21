---
id: T-1217
issue: 552
title: "dev-tools: D1 Validate Codex invocation policy and Claude agent discovery at the source"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1217-t1217
worktree: ../nonoun-work.worktrees/T-1217-t1217
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Report invocation mismatches in both supported skill layouts and reject Claude agent overrides for the documented CLI 2.1.250 target.

## Context
Sources: #492, #493

The cross-harness validator trusts the first matching YAML key anywhere in the file and checks agent overrides as filesystem paths. Both shortcuts can approve a plugin that contradicts the skill’s own references.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #492 Follow #492 Steps to reproduce from `plugins/dev-tools/skills/author-cross-harness-plugins`. Repeat with both manifests targeting `./skills/` and the invocation flag moved to the shared `SKILL.md`.
- #493 Follow #493 Steps to reproduce in the same skill using `agents/reviewer.md`. Also set the Claude manifest’s `agents` to `./missing/`.

## Expected
- #492 Only the immediate boolean at `policy.allow_implicit_invocation` establishes Codex parity. Ambiguous input must surface a diagnostic.
- #493 The pinned structural check accepts discovery from the root and flags the forbidden field regardless of path existence.

## Actual
- #492 Both layouts returned 0 for interface false plus policy true, 1 after removing the interface key, 0 for plain false and 1 for `false # explicit only`. Interface false alone and duplicate conflicting policy values both passed.
- #493 Omission, `"./agents/"` and `["./agents/"]` each returned CLEAN with no warnings. A missing path failed only on path existence. `references/claude-code.md` disallows both override forms for CLI 2.1.250.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #492 `python3 -B plugins/dev-tools/skills/author-cross-harness-plugins/scripts/validate_cross_harness.py selftest` passes checks in both layouts. With human-only Claude, plain and commented policy false pass. Missing policy, unrelated false alone, policy true masked by unrelated false and conflicting duplicates fail. With implicit Claude, omitted policy passes and policy false fails.
- [ ] #493 `python3 -B plugins/dev-tools/skills/author-cross-harness-plugins/scripts/validate_cross_harness.py selftest` accepts a framed root reviewer without override. String, array and missing-path overrides each produce a Claude `agents` field error identifying the pinned target. A missing supported commands path still produces a path error.

## Implementation plan

### Step 1: Check policy scope and manifest keys in the existing validator
level: L2

#### Do
In `plugins/dev-tools/skills/author-cross-harness-plugins/scripts/validate_cross_harness.py`, replace the global match with a bounded mapping reader for #492. Track top-level policy and direct children, support boolean comments, and distinguish absence from duplicate, nonboolean or unsupported policy syntax. Report invalid input through `check_skills` in both layouts. For #493 reject the Claude `agents` key in `check_manifest_pair` before generic path checks, citing `references/claude-code.md` and root discovery. Extend `selftest` with isolated mutations of its clean and adapter fixtures, restoring inputs between checks.

#### Verification
Run `python3 -B plugins/dev-tools/skills/author-cross-harness-plugins/scripts/validate_cross_harness.py selftest` and require PASS. Assert specific diagnostics for the masked policy, inverse mismatch and disallowed field, alongside passing commented false and unmodified root-agent fixtures.

## Constraints
Keep the checks local and structural. Preserve the Codex manifest rules, supported path checks and existing dead-agent-tree rejection. Make no claims about live host behavior or other Claude versions.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: e2c9bcf5d38e
- Changed: see commits
- Commits: 65a7d42 T-1217: check Codex invocation policy and Claude agent discovery at the source; 636ebe2 T-1217: record lane T-1217-t1217
- Check: 1 #492 selftest passes policy cases in both layouts: pass
- Check: 2 #493 selftest accepts a framed root reviewer and rejects agents overrides with the pinned-target ...: pass
- Follow-up: note: validate_cross_harness.py parse_frontmatter keeps an inline comment... -> notes.md
- Follow-up: note: running the validator on the other plugins still prints errors the... -> notes.md
