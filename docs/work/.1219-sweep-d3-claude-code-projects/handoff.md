---
id: T-1219
issue: 554
title: "dev-tools: D3 Verify cloud setup dependencies and portable skill links"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1219-t1219
worktree: ../nonoun-work.worktrees/T-1219-t1219
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Report success only when declared dependencies work and both harnesses expose each skill through its own relative link.

## Context
Sources: #488, #489

Both templates in `plugins/dev-tools/skills/claude-code-projects/templates` infer readiness from paths that can exist even with missing packages or misdirected links.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #488 Follow #488 Steps to reproduce with a failing npm stub. Repeat with only `node_modules/other/index.js` present.
- #489 Follow #489 Steps to reproduce and repeat the alpha link mutations in `.agents/skills`.

## Expected
- #488 Detect incomplete installations, verify recovery and launch declared Playwright Chromium before reporting success.
- #489 Only a relative link resolving to the same named canonical skill passes, including after relocation.

## Actual
- #488 Empty and partial trees printed `done` and exited 0. Removing the directory invoked the stub and produced `FAILED (1)` with exit 1.
- #489 All five tests passed with a valid link, alpha pointing to beta or an absolute alpha link in either harness. Missing and dangling links failed.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #488 Run `python3 -B plugins/dev-tools/skills/claude-code-projects/scripts/test_templates.py -k dependencies`. With npm repair failing, absent, empty and partial installs must exit nonzero with a remedy. An unusable browser must fail after a failed retry. A healthy second run must probe successfully without either install.
- [ ] #489 Run `python3 -B plugins/dev-tools/skills/claude-code-projects/scripts/test_templates.py -k links`. Require the copied guard to pass before and after moving the fixture and fail for swapped, absolute, broken and missing links in each harness independently.

## Implementation plan

### Step 1: Probe Node requirements and verify recovery
level: L2

#### Do
In `templates/cloud-setup.sh` under the skill, replace the directory gate with a local check of required direct dependencies and devDependencies. Recheck after one npm repair, report unresolved packages via `fail` and probe Chromium when Playwright is declared or installed. For #488 create `plugins/dev-tools/skills/claude-code-projects/scripts/test_templates.py` with unittest, temporary project copies, a dummy venv and logging npm, node and npx stubs simulating failures, incomplete repair and recovery.

#### Verification
Run `python3 -B plugins/dev-tools/skills/claude-code-projects/scripts/test_templates.py -k dependencies`. Check exit codes, diagnostics and call order, including successful repair followed by a launch and no reinstalls on repeat.

### Step 2: Require portable links to matching skill directories
level: L1

#### Do
In `templates/test_cloud_setup.py` keep name, symlink and SKILL.md checks. Reject absolute `os.readlink` values and compare strict resolution with `(SKILLS_DIR / name).resolve(strict=True)`. Extend the same unittest driver with #489’s two-skill fixture, run the copied test as a subprocess, vary one harness at a time and relocate the valid project.

#### Verification
Run `python3 -B plugins/dev-tools/skills/claude-code-projects/scripts/test_templates.py -k links`. Invalid cases must fail specifically in `test_every_skill_is_exposed`. Both correct layouts must pass all five tests.

## Constraints
Keep the setup hook gate, SKILLS_DIR override and optional sections intact. Use temporary projects only, with no real installs, network, host configuration changes or cloud sessions.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 36ddff996a58
- Changed: see commits
- Commits: 95a3273 T-1219: verify cloud setup dependencies and portable skill links; dc6bff8 T-1219: record lane T-1219-t1219
- Check: 1 (#488) dependencies check: pass
- Check: 2 (#489) links check: pass
- Follow-up: note: redck.py deviations printed no process deviation: line, and no red... -> notes.md
- Follow-up: note: the solo report's stated limits stand: no real npm ci, Chromium... -> notes.md
- Follow-up: note: scripts/test_templates.py is not wired into check.sh; the plan did... -> notes.md
