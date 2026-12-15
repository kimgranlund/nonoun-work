---
id: T-1043
issue: 170
title: "Release CI runs the design Playwright checks"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-15
claimed_by: nonoun-author 2026-12-15
branch: lane/T-1043-t1043
worktree: ../nonoun-work.worktrees/T-1043-t1043
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Release CI runs the design skills' Playwright browser checks: `explore-variants/scripts/check.mjs`, `fill-worksheet/scripts/check.mjs` and the `ui-kit-inspector` inspector-panel browser test run on the Linux runner against a scratch Playwright project, so a release no longer ships them unchecked.

## Context
- Scope: a new `scripts/check-design-browser.sh <scratch>` (runs the three checks as `plugins/design/AGENTS.md` › Checks describes, serving the inspector folder itself), `.github/workflows/release-check.yml` (a step or job that makes the scratch project with `npm init -y && npm i playwright && npx playwright install --with-deps chromium webkit` under `$RUNNER_TEMP`, then runs the script, with its own timeout), `plugins/design/AGENTS.md` › Checks, and the `release.md` step that names the CI design gate.
- Today `scripts/check-design.sh` lists them under `SKIPS` and the workflow comment says the runner installs no Playwright (T-1037). Keep them in `SKIPS`: the headless gate stays Playwright-free; the new script is the browser gate.
- The `wireframe-review/scripts/check-*.mjs` glob in `SKIPS` takes per-artifact arguments and stays out of scope.
- No Linux machine is local: prove locally on macOS with a scratch project outside the repo; Linux proof is the dispatched CI run after landing.
- outcome metric: Playwright design checks run by release CI, before: 0 of 3.

## Acceptance criteria
- (red) `bash scripts/check-design-browser.sh <scratch>` with a scratch Playwright project prints one `ok` line per check and exits 0 on macOS; with one check's script made to throw in a scratch copy, it prints `FAIL` for that check and exits 1; with no argument or a scratch dir lacking Playwright it exits 2 with a usage line.
- `.github/workflows/release-check.yml` parses as YAML and its new step runs `scripts/check-design-browser.sh`; `python3 -c "import yaml,sys;yaml.safe_load(open('.github/workflows/release-check.yml'))"` exits 0.
- `bash scripts/check-design.sh` still lists the explore-variants and fill-worksheet `check.mjs` checks as `skip` (the inspector-panel test is `examples/test.mjs`, outside the gate's glob) and exits 0; `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-15 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 2418df4cf8ad
- Changed: see commits
- Commits: 8473d92 T-1043: criterion 3 names the two check.mjs skips; 135a8b6 T-1043: release CI runs the design Playwright checks; fd648c7 T-1043: record lane T-1043-t1043
- Check: 1 (red) check-design-browser.sh ok lines, FAIL on a thrown check, exit 2 on bad usage: pass
- Check: 2 release-check.yml parses and its new step runs the script: pass
- Check: 3 check-design.sh still skips the two check.mjs and exits 0; sdlc check --changed exits 0: pass
- Follow-up: note: .github/workflows/release-check.yml design-browser job uses... -> notes.md
- Follow-up: note: the Linux runner behaviour --with-deps install, WebKit on... -> notes.md
