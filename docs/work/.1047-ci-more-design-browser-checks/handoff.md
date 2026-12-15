---
id: T-1047
issue: 174
title: "Release CI runs the jig check and the wireframe-review Playwright checks"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: [T-1046]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-15
claimed_by: nonoun-author 2026-12-15
branch: lane/T-1047-t1047
worktree: ../nonoun-work.worktrees/T-1047-t1047
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Release CI's `design-browser` job also runs the `ui-kit-inspector` jig check on the example that is a jig (`examples/minimal-system-jig/jig.html`; the inspector-panel example has no jig markers) and every `wireframe-review` Playwright check whose only arguments are a Playwright path and an output dir, so the design checks still skipped in CI are only the ones that need a per-artifact input.

## Context
- Scope: `scripts/check-design-browser.sh`, `.github/workflows/release-check.yml` (browsers to install, timeout), `plugins/design/AGENTS.md` › Checks, `plugins/design/skills/wireframe-review/references/workflows/build-checks.md` if it routes these checks, and the `SKIPS` reasons in `scripts/check-design.sh` (they stay skips there; reword a reason only if it becomes false).
- `ui-kit-inspector/scripts/check-jig.mjs <page or URL>` loads Playwright from the folder it runs in (exit 2 `cannot check:` without it). Serve `examples/inspector-panel` as `check-design-browser.sh` already does for `examples/test.mjs`, and point the check at the example page that is a jig.
- `wireframe-review/scripts/check-*.mjs` are skipped by one glob in `check-design.sh`. Some take `<playwright> <out>` only (`check-composition-specimens.mjs` is one: chromium, firefox and webkit); others need an artifact, a manifest or a task. Run the first kind; list each one left out with its reason in `check-design-browser.sh`, so a new check script is either run or named.
- Depends on T-1046 landing first (same script and workflow lines).
- outcome metric: design Playwright check scripts run by release CI, before: 3.

## Acceptance criteria
- (red) `bash scripts/check-design-browser.sh <scratch>` prints `ok` for the jig check and for each wireframe-review check it runs, prints one `left out` line per wireframe-review Playwright check it does not run with the reason, and exits 0 on macOS; a `--skills` scratch copy with a throw added to one newly run check prints `FAIL` for it and exits 1.
- A wireframe-review `check-*.mjs` that loads Playwright and is neither run nor listed makes `check-design-browser.sh` exit 1 (shown with a scratch copy holding a new dummy check).
- The workflow parses as YAML, and `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-15 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: cd312e15d091
- Changed: see commits
- Commits: 7afcbe0 T-1047: goal names the jig example; f9805a9 T-1047: the jig check targets the example that is a jig; ddf85ca T-1047: browser gate runs the jig check and 16 wireframe-review Playwright checks; 70010c2 T-1047: record lane T-1047-t1047
- Check: 1 (red) check-design-browser.sh prints ok for the jig check and each run wireframe-review check, on...: pass
- Check: 2 A wireframe-review check-*.mjs that loads Playwright and is neither run nor listed makes the scri...: pass
- Check: 3 The workflow parses as YAML and `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: note: the design-browser timeout is now 45 minutes for the step and 60... -> notes.md
- Follow-up: note: five WR_LEFT_OUT entries check-declarations... -> notes.md
