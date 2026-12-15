---
id: T-1046
issue: 173
title: "wireframe review-pattern families render in Firefox and WebKit"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-15
claimed_by: nonoun-author 2026-12-15
branch: lane/T-1046-t1046
worktree: ../nonoun-work.worktrees/T-1046-t1046
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
The four review-pattern families of `wireframe-review` (`evidence-comparison`, `interval-timeline`, `allocation`, `kbd`) are rendered in Firefox and WebKit as well as Chromium, by the Playwright browser gate `scripts/check-design-browser.sh`, which release CI runs.

## Context
- Scope: `plugins/design/skills/wireframe-review/scripts/check-review-patterns.mjs` (a Playwright mode taking a scratch path and an engine list, sharing the page and asserts with the Chrome mode the design gate runs) or a sibling script, `scripts/check-design-browser.sh` (one more check line), `.github/workflows/release-check.yml` (`npx playwright install --with-deps` adds `firefox`), `plugins/design/AGENTS.md` › Checks, the evidence lines in `references/review-patterns.md` and `references/style/components/contract.json` that say Chromium only.
- T-1042 (1.0.49) added the headless Chrome render the design gate runs; it stays as is. T-1043 added `check-design-browser.sh` and the CI `design-browser` job with a scratch Playwright project under `$RUNNER_TEMP`.
- Local proof on macOS with a scratch Playwright project outside the repo (install firefox and webkit there; network allowed for npm); Linux proof is the dispatched CI run after landing.
- outcome metric: engines that render the review-pattern families in a gate, before: 1 (Chromium).

## Acceptance criteria
- (red) `bash scripts/check-design-browser.sh <scratch>` prints an `ok` line for the review-pattern render in chromium, firefox and webkit and exits 0; a `--skills` scratch copy with the `.interval__fill` rule removed from `wireframe.css` prints `FAIL` for it and exits 1.
- `node scripts/check-review-patterns.mjs` (no argument) still prints its 8 Chrome `ok` lines and exits 0, and `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0.
- `python3 -c "import yaml;yaml.safe_load(open('.github/workflows/release-check.yml'))"` exits 0 and the install step names `firefox`.

## Outcome

2026-12-15 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 3676a0f03e80
- Changed: see commits
- Commits: bb147e5 T-1046: review-pattern families render in Chromium, Firefox and WebKit in the browser gate; cd7df1d T-1046: record lane T-1046-t1046
- Check: 1 (red) check-design-browser.sh prints ok for the review-pattern render in chromium, firefox and we...: pass
- Check: 2 `node scripts/check-review-patterns.mjs` (no argument) still prints its 8 Chrome ok lines and exi...: pass
- Check: 3 release-check.yml parses and the install step names firefox: pass
- Follow-up: note: Linux/CI proof of the new firefox install line is the dispatched CI... -> notes.md
